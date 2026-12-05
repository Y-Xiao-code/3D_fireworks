from pathlib import Path
import numpy as np
import moderngl
from .scheduler import COLORS
from .generator import FireworkGenerator
from .gpu_timer import GpuTimer
ROOT=Path(__file__).resolve().parents[1]
def shader(s):
    source=(ROOT/'shaders'/s).read_text('utf8')
    for include in ('volume_field.glsl','smoke_transmission.glsl','crackle_spawn.glsl'):
        source=source.replace('#include "'+include+'"',(ROOT/'shaders'/include).read_text('utf8'))
    return source
PRESETS={'low':(8192,16),'medium':(16384,24),'high':(24576,32),'ultra':(40960,48)}
class ParticleEngine:
    def __init__(self,ctx,quality,seed,cfg=None):
        self.cfg=cfg or {}
        self.ctx=ctx;self.capacity,self.samples=PRESETS[quality];self.rng=np.random.default_rng(seed);self.cursor=0;self.tick=0;self.head=0;self.total=0
        self.state=ctx.buffer(reserve=self.capacity*64);self.history=ctx.buffer(reserve=self.capacity*self.samples*16)
        dead=np.zeros((self.capacity,16),'f4');dead[:,3]=100;self.state.write(dead.tobytes());self.history.clear();self.embers=ctx.buffer(dead.tobytes());self.embers.bind_to_storage_buffer(2)
        self.state.bind_to_storage_buffer(0);self.history.bind_to_storage_buffer(1);self.compute=ctx.compute_shader(shader('update.comp'))
        self.compute['capacity']=self.capacity;self.compute['dt']=1/120
        self.compute['gravity_multiplier']=self.cfg.get('gravity_multiplier',.65)
        self.targets=ctx.buffer(reserve=self.capacity*16);self.targets.clear();self.targets.bind_to_storage_buffer(3);self.generator=FireworkGenerator(self.rng);self.last_burst=None
        self.expiry=np.zeros(self.capacity,'f8')
        self.crack_rng=np.random.default_rng(seed+4811);self.crack_groups=int(np.clip(self.cfg.get('crackle_group_budget',2048),32,8192));self.micro_stride=129;self.micro_capacity=self.crack_groups*self.micro_stride
        self.crack_meta=ctx.buffer(reserve=self.capacity*16);self.crack_meta.clear();self.crack_meta.bind_to_storage_buffer(5)
        self.micro=ctx.buffer(reserve=self.micro_capacity*64);self.micro.clear();self.micro.bind_to_storage_buffer(6)
        self.crack_events=ctx.buffer(reserve=8*32);self.clear_crack_events();self.crack_events.bind_to_storage_buffer(7)
        self.micro_previous=ctx.buffer(reserve=self.micro_capacity*16);self.micro_previous.clear();self.micro_previous.bind_to_storage_buffer(8)
        self.micro_lights=ctx.buffer(reserve=8*32);self.micro_lights.clear();self.micro_lights.bind_to_storage_buffer(9)
        self.micro_stats=ctx.buffer(reserve=16);self.micro_stats.clear();self.micro_stats.bind_to_storage_buffer(10)
        self.micro_compute=ctx.compute_shader(shader('micro_update.comp'));self.micro_compute['capacity']=self.micro_capacity;self.micro_compute['dt']=1/120;self.micro_compute['gravity_multiplier']=self.cfg.get('gravity_multiplier',.65)
        self.micro_light_compute=ctx.compute_shader(shader('micro_lights.comp'));self.micro_light_compute['groups']=self.crack_groups;self.micro_light_compute['group_stride']=self.micro_stride
        self.compute['crack_fragments']=int(np.clip(self.cfg.get('crackle_fragments',24),8,64));self.compute['crack_strength']=self.cfg.get('crackle_strength',1.)
        for key,value in {'micro_stride':self.micro_stride,'crack_range':self.cfg.get('crackle_range_multiplier',2.7),'velocity_inheritance':self.cfg.get('crackle_velocity_inheritance',.25),'flash_gain':self.cfg.get('crackle_flash_gain',3.),'crack_detail':1.}.items():self.compute[key]=value
        self.crack_expiry=np.zeros(self.crack_groups,'f8');self.armed_total=0;self.crack_denied=0;self.micro_peak=0;self.micro_detail=1.;self.micro_live_groups=0
        self.micro_update_timer=GpuTimer()
    def clear_crack_events(self):
        events=np.zeros((8,8),'i4');events[:,5]=2147483647;self.crack_events.write(events.tobytes())
    def emit(self,pos,vel,color,life,size=.075,drag=.22,kind=0,end_color=None):
        n=min(len(vel),self.capacity);q=np.zeros((n,16),'f4');q[:,:3]=pos;q[:,4:7]=vel[:n];q[:,7]=life;q[:,8:11]=color;q[:,11]=drag;q[:,12]=size;q[:,13]=self.rng.uniform(0,1000,n);q[:,14]=kind
        first=min(n,self.capacity-self.cursor);self.state.write(q[:first].tobytes(),offset=self.cursor*64)
        if first<n:self.state.write(q[first:].tobytes(),offset=0)
        expires=self.tick/120+q[:,7];self.expiry[self.cursor:self.cursor+first]=expires[:first]
        if first<n:self.expiry[:n-first]=expires[first:]
        target=np.zeros((n,4),'f4');target[:,:3]=q[:,8:11] if end_color is None else end_color
        self.targets.write(target[:first].tobytes(),offset=self.cursor*16)
        if first<n:self.targets.write(target[first:].tobytes(),offset=0)
        metadata=np.zeros((n,4),'f4');metadata[:,0]=-1
        if kind==10:
            chosen=np.flatnonzero(self.crack_rng.random(n)<self.cfg.get('crackle_parent_fraction',.55));free=np.flatnonzero(self.crack_expiry<=self.tick/120);self.crack_denied+=max(0,len(chosen)-len(free));chosen=chosen[:len(free)];slots=free[:len(chosen)]
            metadata[chosen,0]=q[chosen,7]*self.crack_rng.uniform(.40,.70,len(chosen));metadata[chosen,1]=self.crack_rng.integers(1,4,len(chosen));metadata[chosen,2]=slots;self.crack_expiry[slots]=self.tick/120+q[chosen,7]+.65;self.armed_total+=len(chosen)
        self.crack_meta.write(metadata[:first].tobytes(),offset=self.cursor*16)
        if first<n:self.crack_meta.write(metadata[first:].tobytes(),offset=0)
        # Ribbon shader rejects samples older than the new particle's age.
        # No per-shell clearing/upload of every history slice is necessary.
        self.cursor=(self.cursor+n)%self.capacity;self.total+=n
    def burst(self,center,style,color_index=0,scale=1.,density=1.,palette=None):
        rng=self.rng;n=max(96,min(self.capacity//2,int((1350 if style=='waterfall' else 1000)*density)));u=rng.normal(size=(n,3));u/=np.linalg.norm(u,axis=1)[:,None]
        speed=rng.lognormal(np.log(10.5*scale),.11,n);life=rng.uniform(2.3,3.7,n);drag=rng.uniform(.19,.32,n);size=rng.uniform(.045,.085,n)
        if style=='chrysanthemum':speed=np.round(speed/1.3)*1.3;life+=.4
        if style=='waterfall':u[:,1]=np.abs(u[:,1])*.35;u[:,0]*=.8;speed*=.7;life+=2.;drag*=.55
        if style=='layered':speed*=rng.choice((.5,.78,1.12),n);life+=.4
        if style in ('crackling','cascading_burst'):speed*=1.06;life+=.5
        speed*=self.cfg.get('burst_speed_multiplier',1.);life*=self.cfg.get('particle_lifetime_multiplier',1.);drag*=self.cfg.get('particle_drag_multiplier',1.)
        colors,end,palette=self.generator.assign_colors(u,speed,style,palette)
        self.last_burst={'palette':palette,'counts':self.generator.last_assignment['counts'],'color':colors.mean(axis=0),'center':np.asarray(center).tolist(),'particles':n}
        group=self.generator.last_assignment['groups'];self.last_burst['lights']=[{'velocity':(u[group==g]*speed[group==g,None]).mean(axis=0).tolist(),'color':colors[group==g].mean(axis=0).tolist()} for g in range(1,5) if np.any(group==g)]
        self.emit(center,(u*speed[:,None]).astype('f4'),colors,life,size,drag,10 if style in ('crackling','cascading_burst') else 6 if style=='strobe' else 0,end)
        self.emit(center,rng.normal(0,2,(40,3)),np.full((40,3),8),rng.uniform(.035,.08,40),.1,.5)
    def step(self):
        self.tick+=1;record=self.tick%2==0
        self.compute['crack_detail']=self.micro_detail
        if record:self.head=(self.head+1)%self.samples
        self.compute['head']=self.head;self.compute['record']=int(record);self.compute['tick']=self.tick;self.compute.run((self.capacity+255)//256);self.ctx.memory_barrier()
        # Group leases cover the mother's full life plus the longest fragment life.
        # Skip unleased pool pages; keep all live flash/debris trajectories intact.
        live=np.flatnonzero(self.crack_expiry>self.tick/120);self.micro_live_groups=int(live[-1])+1 if len(live) else 0
        self.micro_update_timer.begin();self.micro_stats.clear()
        if self.micro_live_groups:
            self.micro_compute['tick']=self.tick;self.micro_compute.run((self.micro_live_groups*self.micro_stride+255)//256);self.ctx.memory_barrier()
        self.micro_update_timer.end()
    def collect_crack_events(self):
        data=np.frombuffer(self.crack_events.read(),dtype='i4').reshape(8,8).copy();self.clear_crack_events()
        stats=np.frombuffer(self.micro_stats.read(),dtype='u4');self.micro_peak=max(self.micro_peak,int(stats[0]+stats[1]));return data
    def active(self):
        # Statistics must not synchronously download the live GPU simulation every second.
        # Birth/lifetime bookkeeping differs at most near a float32 death boundary.
        return int(np.count_nonzero(self.expiry>self.tick/120))
    def release(self):
        for name in ('state','history','embers','targets','compute','crack_meta','micro','crack_events','micro_previous','micro_lights','micro_stats','micro_compute','micro_light_compute','micro_update_timer'):getattr(self,name).release()
