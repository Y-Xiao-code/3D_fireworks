from pathlib import Path
import numpy as np
import moderngl
from .scheduler import COLORS
from .generator import FireworkGenerator
ROOT=Path(__file__).resolve().parents[1]
def shader(s):
    source=(ROOT/'shaders'/s).read_text('utf8')
    for include in ('volume_field.glsl','smoke_transmission.glsl'):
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
        self.targets=ctx.buffer(reserve=self.capacity*16);self.targets.clear();self.targets.bind_to_storage_buffer(3);self.generator=FireworkGenerator(self.rng);self.last_burst=None
        self.expiry=np.zeros(self.capacity,'f8')
    def emit(self,pos,vel,color,life,size=.075,drag=.22,kind=0,end_color=None):
        n=min(len(vel),self.capacity);q=np.zeros((n,16),'f4');q[:,:3]=pos;q[:,4:7]=vel[:n];q[:,7]=life;q[:,8:11]=color;q[:,11]=drag;q[:,12]=size;q[:,13]=self.rng.uniform(0,1000,n);q[:,14]=kind
        first=min(n,self.capacity-self.cursor);self.state.write(q[:first].tobytes(),offset=self.cursor*64)
        if first<n:self.state.write(q[first:].tobytes(),offset=0)
        expires=self.tick/120+q[:,7];self.expiry[self.cursor:self.cursor+first]=expires[:first]
        if first<n:self.expiry[:n-first]=expires[first:]
        target=np.zeros((n,4),'f4');target[:,:3]=q[:,8:11] if end_color is None else end_color
        self.targets.write(target[:first].tobytes(),offset=self.cursor*16)
        if first<n:self.targets.write(target[first:].tobytes(),offset=0)
        # Ribbon shader rejects samples older than the new particle's age.
        # No per-shell clearing/upload of every history slice is necessary.
        self.cursor=(self.cursor+n)%self.capacity;self.total+=n
    def burst(self,center,style,color_index=0,scale=1.,density=1.,palette=None):
        rng=self.rng;n=max(96,min(self.capacity//2,int((1350 if style=='waterfall' else 1000)*density)));u=rng.normal(size=(n,3));u/=np.linalg.norm(u,axis=1)[:,None]
        speed=rng.lognormal(np.log(10.5*scale),.11,n);life=rng.uniform(2.3,3.7,n);drag=rng.uniform(.19,.32,n);size=rng.uniform(.045,.085,n)
        if style=='chrysanthemum':speed=np.round(speed/1.3)*1.3;life+=.4
        if style=='waterfall':u[:,1]=np.abs(u[:,1])*.35;u[:,0]*=.8;speed*=.7;life+=2.;drag*=.55
        if style=='layered':speed*=rng.choice((.5,.78,1.12),n);life+=.4
        if style=='cascading_burst':speed*=1.06;life+=.5
        colors,end,palette=self.generator.assign_colors(u,speed,style,palette)
        self.last_burst={'palette':palette,'counts':self.generator.last_assignment['counts'],'color':colors.mean(axis=0),'center':np.asarray(center).tolist(),'particles':n}
        group=self.generator.last_assignment['groups'];self.last_burst['lights']=[{'velocity':(u[group==g]*speed[group==g,None]).mean(axis=0).tolist(),'color':colors[group==g].mean(axis=0).tolist()} for g in range(1,5) if np.any(group==g)]
        self.emit(center,(u*speed[:,None]).astype('f4'),colors,life,size,drag,6 if style=='strobe' else 0,end)
        self.emit(center,rng.normal(0,2,(40,3)),np.full((40,3),8),rng.uniform(.035,.08,40),.1,.5)
    def step(self):
        self.tick+=1;record=self.tick%2==0
        if record:self.head=(self.head+1)%self.samples
        self.compute['head']=self.head;self.compute['record']=int(record);self.compute['tick']=self.tick;self.compute.run((self.capacity+255)//256);self.ctx.memory_barrier()
    def active(self):
        # Statistics must not synchronously download the live GPU simulation every second.
        # Birth/lifetime bookkeeping differs at most near a float32 death boundary.
        return int(np.count_nonzero(self.expiry>self.tick/120))
    def release(self):self.state.release();self.history.release();self.embers.release();self.targets.release();self.compute.release()
