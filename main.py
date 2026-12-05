from __future__ import annotations
import sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'vendor'))
os.environ['PYGAME_HIDE_SUPPORT_PROMPT']='1'
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import argparse,json,time
import numpy as np
import pygame,moderngl
from fireworks.engine import ParticleEngine,PRESETS
from fireworks.renderer import Renderer
from fireworks.scheduler import FireworkShowController,Cue,COLORS
from fireworks.audio import AudioSystem
from fireworks.video import VideoExporter
from fireworks.smoke import FireworkSmokeSystem
from fireworks.crackling import CracklingController

class App:
    def __init__(self,args):
        self.args=args;self.cfg=json.loads((ROOT/'config.json').read_text('utf8'));self.quality=args.quality or self.cfg['quality'];self.w=args.width or self.cfg['width'];self.h=args.height or self.cfg['height'];self.fps=args.fps if args.fps is not None else self.cfg['fps'];self.seed=args.seed
        if args.no_smoke:self.cfg['smoke']=False
        if args.smoke_quality:self.cfg['smoke_quality']=args.smoke_quality
        if args.no_sky:self.cfg['sky_enabled']=False
        pygame.mixer.pre_init(48000,-16,2,512,allowedchanges=0);pygame.init()
        pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,4);pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3);pygame.display.gl_set_attribute(pygame.GL_CONTEXT_PROFILE_MASK,pygame.GL_CONTEXT_PROFILE_CORE)
        try:pygame.display.set_mode((self.w,self.h),pygame.OPENGL|pygame.DOUBLEBUF,vsync=0);self.ctx=moderngl.create_context(require=430)
        except Exception as exc:raise RuntimeError('OpenGL 4.3 required: update GPU driver and use the discrete GPU. No software/2D fallback is used.') from exc
        pygame.display.set_caption('Fireworks — Black Sky');print('GPU:',self.ctx.info['GL_RENDERER'],'OpenGL',self.ctx.version_code,flush=True)
        self.engine=ParticleEngine(self.ctx,self.quality,self.seed,self.cfg);self.renderer=Renderer(self.ctx,self.w,self.h,self.engine,self.cfg);self.audio=AudioSystem(self.seed,self.cfg['audio']);self.show=FireworkShowController(self.seed,args.mode,self.cfg)
        self.smoke_system=FireworkSmokeSystem(self.seed,self.cfg);self.crackle=CracklingController(self.cfg);self.burst_log=[]
        self.time=0.;self.acc=0.;self.running=True;self.paused=False;self.hud=False;self.clock=pygame.time.Clock();self.rockets=[];self.secondary=[];self.clouds=[];self.metrics=[];self.frames=0;self.active=0;self.exporter=VideoExporter(args.export,self.w,self.h,self.fps or 60,args.codec) if args.export else None
        self.frame_launch_available=True;self.last_wall_launch=-100.;self.last_gpu_ms=0.;self.warming=True;self.offline_timeline=bool(args.fixed or args.export)
        if args.fixed or self.exporter:self.audio.live=False
        self.adaptive_level=0;self.density=1.;self.captured=set();self.out=Path(args.capture_dir or ROOT/'captures');self.out.mkdir(parents=True,exist_ok=True)
        if args.scenario not in ('show','mixed'):
            self.show.cues=[];self.show.automatic=False
            cues={'single':[Cue(0,'sphere',(0,25,0),0)],'multiple':[Cue(0,'sphere',(-19,25,0),3),Cue(0,'layered',(18,28,-8),5)],'night':[],'relight':[Cue(0,'layered',(0,25,0),0),Cue(5.5,'sphere',(4,27,2),0,.85)],'climax':self.show.climax(),'color':[Cue(0,'sphere',(0,25,0),0)],'smoke':[Cue(0,'layered',(0,25,0),0)],'cascade':[Cue(0,'crackling',(0,28,0),0)],'crackle':[Cue(0,'crackling',(0,28,0),0)]}[args.scenario]
            self.show.enqueue(cues)
        while self.time<args.start-1e-8:self.frame_launch_available=True;self.step()
        self.warming=False
    def admission_budget(self):
        if len(self.rockets)>=self.cfg.get('max_inflight_launches',6):return {'allowed':False,'reason':'inflight_limit'}
        active=self.engine.active();reserved=0  # Micro debris has a separate fixed GPU budget.
        limit=min(self.cfg.get('launch_particle_budget',17000),int(self.engine.capacity*self.cfg.get('launch_particle_fraction',.75)))
        if active+reserved+1400>limit:return {'allowed':False,'reason':'particle_budget'}
        a=self.smoke_system.a;dense=int(np.count_nonzero((a[:,9]<a[:,10])&(a[:,9]<2.5)))
        if self.cfg['smoke'] and dense>self.cfg.get('launch_smoke_budget',60):return {'allowed':False,'reason':'dense_smoke_budget'}
        threshold=self.cfg.get('launch_gpu_budget_ms',1000/(self.fps or 60)*.85)
        if not self.offline_timeline and not self.warming and self.last_gpu_ms>threshold:return {'allowed':False,'reason':'gpu_budget'}
        return {'allowed':True}
    def launch(self,cue):
        cue=self.show.prepare(cue);begin=self.time;center=np.array(cue.center,dtype='f4');start=np.array(cue.start,'f4');self.rockets.append([begin,start,center,cue]);self.audio.event(begin,cue.audio_event,start,.7);self.last_wall_launch=time.perf_counter();self.frame_launch_available=False
    def burst(self,center,style,color=0,scale=1.,density=1.,small=False,palette=None):
        if self.args.scenario=='color':palette='red_gold_blue_violet'
        self.engine.burst(center,style,color,scale,density*self.cfg.get('particle_density',1.),palette)
        info=self.engine.last_burst.copy();info['color']=info['color'].tolist();info.update(time=self.time,style=style,small=small)
        if len(self.burst_log)<2048:self.burst_log.append(info)
        self.smoke_system.emit(center,scale,self.engine.last_burst['color'],small,style,self.engine.last_burst['lights'])
    def step(self):
        dt=1/120;self.time+=dt;self.cloud_time=getattr(self,'cloud_time',0.)+dt
        wall_ready=self.offline_timeline or self.warming or time.perf_counter()-self.last_wall_launch>=self.cfg.get('minimum_launch_gap',.15)
        for cue in self.show.step(dt,can_emit=self.frame_launch_available and wall_ready,budget=self.admission_budget):self.launch(cue)
        for rocket in self.rockets[:]:
            begin,start,target,cue=rocket;t=self.time-begin;duration=cue.flight_duration;v=np.asarray(cue.velocity);drift=np.asarray(cue.drift);pos=start+v*t+np.array((0,-2.35*self.cfg.get('gravity_multiplier',.65)*t*t,0))+drift*np.sin(np.pi*t/duration)
            if t<0:continue
            if t>=duration:
                self.burst(target,cue.style,cue.color,cue.scale,self.density*(.65 if self.quality=='low' else 1.),palette=cue.palette);self.audio.event(self.time,'explosion',target,1.5);self.audio.event(self.time+.45,'echo',target,.4)
                if cue.style=='strobe':self.audio.event(self.time+.55,'crackle',target,.4)
                self.rockets=[r for r in self.rockets if r is not rocket]
            elif self.engine.tick%2==0:
                rng=self.engine.rng;n=5;velocity=rng.normal(0,.25,(n,3));velocity[:,1]-=1.5
                sample_t=np.linspace(max(0,t-1/60),t,n);positions=start+sample_t[:,None]*v+sample_t[:,None]**2*np.array((0,-2.35*self.cfg.get('gravity_multiplier',.65),0))+np.sin(np.pi*sample_t[:,None]/duration)*drift
                self.engine.emit(positions,velocity,np.tile((5.,2.2,.35),(n,1)),rng.uniform(.32,.65,n),rng.uniform(.04,.07,n),.2)
        self.engine.step();self.smoke_system.update(dt)
        self.crackle.update(self.time,self.engine,self.audio)
        self.audio.update(self.time)
    def smoke(self):
        return self.smoke_system.packed(self.adaptive_level)
    def rebuild(self,quality):
        self.ctx.finish()
        self.renderer.release();self.engine.release();self.quality=quality;self.engine=ParticleEngine(self.ctx,quality,self.seed,self.cfg);self.renderer=Renderer(self.ctx,self.w,self.h,self.engine,self.cfg)
    def reset(self):
        self.rebuild(self.quality);self.show.reset();self.time=0.;self.acc=0.;self.rockets=[];self.secondary=[];self.clouds=[];self.audio.reset()
        self.smoke_system.reset();self.crackle.reset();self.burst_log=[]
        self.frame_launch_available=True;self.last_wall_launch=-100.
    def input(self):
        for e in pygame.event.get():
            if e.type==pygame.QUIT:self.running=False
            if e.type!=pygame.KEYDOWN:continue
            k=e.key
            if k==pygame.K_ESCAPE:self.running=False
            elif k==pygame.K_SPACE:
                self.show.enqueue(self.show.climax())
            elif k==pygame.K_r:self.reset()
            elif k==pygame.K_m:self.audio.enabled=not self.audio.enabled;pygame.mixer.stop() if pygame.mixer.get_init() else None
            elif k==pygame.K_p:
                self.paused=not self.paused
                if pygame.mixer.get_init():pygame.mixer.pause() if self.paused else pygame.mixer.unpause()
            elif k==pygame.K_F11:pygame.display.toggle_fullscreen()
            elif k==pygame.K_F1:
                self.hud=not self.hud
                if not self.hud:pygame.display.set_caption('Fireworks — Black Sky')
            elif pygame.K_1<=k<=pygame.K_4:self.rebuild(tuple(PRESETS)[k-pygame.K_1])
    def run(self):
        last=time.perf_counter();start=last;report={};queries=[self.ctx.query(time=True) for _ in range(4)]
        while self.running:
            begin=time.perf_counter();self.input();delta=begin-last;last=begin
            fixed=self.args.fixed or self.exporter is not None
            self.frame_launch_available=True
            self.engine.micro_detail=.5 if not fixed and self.last_gpu_ms>1000/(self.fps or 60)*.75 else 1.
            if not self.paused:
                self.acc+=1/(self.fps or 60) if fixed else min(delta,.25)
                while self.acc>=1/120-1e-10:self.step();self.acc-=1/120
            cpu=(time.perf_counter()-begin)*1000
            self.renderer.clouds.time_override=getattr(self,'cloud_time',self.time)
            with queries[self.frames%4]:self.renderer.render(self.smoke(),self.time,self.smoke_system.packed_lights())
            cpu_submit=(time.perf_counter()-begin)*1000
            gpu=queries[(self.frames+1)%4].elapsed/1e6 if self.frames>=4 else 0.
            self.last_gpu_ms=float(np.mean([m[2] for m in self.metrics[-30:]])) if self.metrics else gpu
            if self.exporter:self.exporter.frame(self.renderer.export_pixels())
            if self.args.screenshots:
                shots={'single':3.1,'multiple':3.1,'climax':3.2} if self.args.scenario!='show' else {'single':3.2,'multiple':8.,'late_show':21.,'climax':28.8}
                if self.args.scenario=='night':shots={'night':.1}
                elif self.args.scenario=='relight':shots={'smoke_residual':6.0,'smoke_relit':7.2,'smoke_relight_late':8.2}
                if self.args.scenario=='color':shots={'color':2.6}
                elif self.args.scenario=='smoke':shots={'smoke_flash':1.7,'smoke_developing':2.4,'smoke':3.1,'smoke_drifting':5.0,'smoke_residual':7.0}
                elif self.args.scenario in ('cascade','crackle'):shots={'crackle_primary':2.6,'crackle_early':3.7,'crackle_dense':4.5,'crackle_falling':5.3,'crackle_faded':7.0}
                elif self.args.scenario=='mixed':shots={'opening_04s':4.,'opening_08s':8.,'mixed':15.,'mixed_climax':28.8}
                for name,t in shots.items():
                    if (self.args.scenario in ('show','mixed','cascade','crackle','relight','night','smoke') or name==self.args.scenario) and self.time>=t-1e-8 and name not in self.captured:self.renderer.capture(self.out/(name+'.png'));self.captured.add(name)
            pygame.display.flip();self.frames+=1
            if self.frames%60==0:self.active=self.engine.active()
            elapsed=(time.perf_counter()-begin)*1000;self.metrics.append((elapsed,cpu,gpu,self.active,delta*1000,cpu_submit,self.time))
            if self.hud and self.frames%30==0:pygame.display.set_caption(f'Fireworks | {1000/max(elapsed,.001):.1f} FPS | GPU {gpu:.2f}ms CPU {cpu:.2f}ms | {self.active} particles')
            if self.cfg['adaptive'] and not self.cfg.get('admission_first',True) and not fixed and self.frames%120==0:
                recent=np.mean([x[2] for x in self.metrics[-120:]]);budget=1000/(self.fps or 60)
                level=min(2,self.adaptive_level+1) if recent>budget*.85 else max(0,self.adaptive_level-1) if recent<budget*.40 else self.adaptive_level
                if level!=self.adaptive_level:
                    self.adaptive_level=level;self.density=1-level*.2;self.cfg['render_scale']=(1.,.85,.70)[level];self.cfg['bloom_levels']=4 if level==0 else 3;self.renderer.release();self.renderer=Renderer(self.ctx,self.w,self.h,self.engine,self.cfg);self.renderer.stride=1 if level==0 else 2
            if self.args.seconds and ((fixed and self.frames>=round(self.args.seconds*(self.fps or 60))) or (not fixed and self.time>=self.args.start+self.args.seconds)):break
            if self.time>=35 and not self.exporter and not self.args.seconds:
                if self.cfg['loop']:self.reset()
                else:break
            if not fixed:self.clock.tick(self.fps)
        self.crackle.update(self.time,self.engine,self.audio,force=True)
        if self.args.state:
            import hashlib
            print('STATE_SHA256',hashlib.sha256(self.engine.state.read()+self.engine.history.read()+self.engine.embers.read()+self.engine.targets.read()).hexdigest(),flush=True)
            print('MICRO_STATE_SHA256',hashlib.sha256(self.engine.micro.read()+self.engine.crack_meta.read()+self.engine.micro_previous.read()).hexdigest(),flush=True)
        a=np.array(self.metrics[20:] or self.metrics);times=a[:,0];report={'gpu':self.ctx.info['GL_RENDERER'],'resolution':[self.w,self.h],'quality':self.quality,'frames':self.frames,'simulation_seconds':self.time,'wall_seconds':time.perf_counter()-start,'average_render_fps':float(1000/times.mean()),'one_percent_low_render_fps':float(1000/np.sort(times)[-max(1,len(times)//100):].mean()),'cpu_simulation_ms':float(a[:,1].mean()),'gpu_render_ms':float(a[:,2].mean()),'peak_sampled_particles':int(a[:,3].max()),'fixed_offline':bool(fixed),'audio_missing':self.audio.missing,'note':'render FPS excludes frame-cap sleep; includes GPU-query synchronization, capture/encoding if enabled'}
        delivered=a[:,4];report['average_fps']=float(1000/delivered.mean());report['one_percent_low_fps']=float(1000/np.sort(delivered)[-max(1,len(delivered)//100):].mean());report['note']='render metrics exclude frame-cap sleep; delivered metrics include pacing. Fixed/export runs are throughput tests, not real-time playback FPS.'
        report.update(cpu_frame_submit_ms=float(a[:,5].mean()),frame_time_p95_ms=float(np.percentile(delivered,95)),frame_time_p99_ms=float(np.percentile(delivered,99)),smoke_units_denied=self.smoke_system.dropped_units)
        report['slowest_frame_intervals']=[{'simulation_time':float(a[i,6]),'interval_ms':float(a[i,4]),'previous_cpu_simulation_ms':float(a[max(0,i-1),1]),'previous_cpu_submit_ms':float(a[max(0,i-1),5]),'previous_render_elapsed_ms':float(a[max(0,i-1),0]),'previous_gpu_ms':float(a[max(0,i-1),2])} for i in np.argsort(delivered)[-10:][::-1]]
        mode='export' if self.exporter else 'fixed' if self.args.fixed else 'realtime'
        report.update(smoke_enabled=self.cfg['smoke'],smoke_quality=self.cfg.get('smoke_quality'),peak_smoke_units=self.smoke_system.last_peak,smoke_target_size=list(self.renderer.smoke_texture.size),secondary_bursts_fired=0,secondary_pending=0,gpu_owned_buffer_bytes=self.engine.state.size+self.engine.history.size+self.engine.embers.size+self.engine.targets.size)
        micro_times=self.renderer.micro_timer.samples[20:];report.update(crackle_events=self.crackle.total,micro_fragments_emitted=self.crackle.debris,crackle_mothers_armed=self.engine.armed_total,crackle_mothers_budget_denied=self.engine.crack_denied,micro_peak_sampled=self.engine.micro_peak,micro_gpu_ms=float(np.mean(micro_times)) if micro_times else None,micro_pool_bytes=self.engine.micro.size+self.engine.micro_previous.size,crackle_group_budget=self.engine.crack_groups)
        update_times=self.engine.micro_update_timer.samples[20:];light_times=self.renderer.micro_light_timer.samples[20:];report.update(micro_update_gpu_ms=float(np.mean(update_times)) if update_times else None,micro_light_gpu_ms=float(np.mean(light_times)) if light_times else None)
        smoke_times=self.renderer.smoke_timer.samples[20:];report.update(smoke_gpu_ms=float(np.mean(smoke_times)) if smoke_times else None,smoke_gpu_p95_ms=float(np.percentile(smoke_times,95)) if smoke_times else None)
        cloud_times=self.renderer.clouds.timer.samples[20:];report['cloud_gpu_ms']=float(np.mean(cloud_times)) if cloud_times else None
        star_times=self.renderer.star_timer.samples[20:];report['star_draw_gpu_ms']=float(np.mean(star_times)) if star_times else None;report['star_animation_buffer_bytes']=self.renderer.night_sky.animation_buffer.size
        report.update(sky_enabled=self.cfg.get('sky_enabled',True),star_count=self.renderer.night_sky.count,star_buffer_bytes=self.renderer.night_sky.buffer.size,sky_texture_bytes=self.renderer.w*self.renderer.h*8,moon_enabled=self.cfg.get('moon_enabled',True),smoke_optical_bins=24)
        report.update(launches_first10=sum(e['time']<10 for e in self.show.log),launches_first15=sum(e['time']<15 for e in self.show.log),launch_deferrals=len(self.show.delays),admission_first=self.cfg.get('admission_first',True))
        (ROOT/'reports').mkdir(exist_ok=True);stem=f'{self.args.scenario}_{self.w}x{self.h}_{self.quality}_{self.fps}fps_{mode}_smoke{int(self.cfg["smoke"])}';path=ROOT/'reports'/(stem+'.json')
        (ROOT/'reports'/(stem+'_events.json')).write_text(json.dumps({'launches':self.show.log,'launch_deferrals':self.show.delays,'bursts':self.burst_log,'secondary':[],'crackling':self.crackle.log,'audio':self.audio.log},indent=2),'utf8')
        # Release the GPU/driver allocation peak before the offline HEVC encoder starts.
        self.renderer.release();self.engine.release()
        self.ctx.extra.pop('fireworks_noise_texture').release();self.ctx.release();pygame.quit()
        if self.exporter:
            encode_begin=time.perf_counter();self.exporter.finish(self.audio,self.frames/(self.fps or 60),self.args.start);report['final_encode_mux_seconds']=time.perf_counter()-encode_begin;report['lossless_frame_spool']=self.exporter.spooling
        report['wall_seconds']=time.perf_counter()-start;path.write_text(json.dumps(report,indent=2),'utf8');print(json.dumps(report,indent=2),flush=True)

def parse():
    p=argparse.ArgumentParser()
    p.add_argument('--quality',choices=tuple(PRESETS));p.add_argument('--width',type=int);p.add_argument('--height',type=int)
    p.add_argument('--fps',type=int,choices=(0,60,120,144));p.add_argument('--seed',type=int,default=2027)
    p.add_argument('--seconds',type=float);p.add_argument('--start',type=float,default=0.)
    p.add_argument('--fixed',action='store_true');p.add_argument('--state',action='store_true');p.add_argument('--screenshots',action='store_true');p.add_argument('--capture-dir')
    p.add_argument('--scenario',choices=('show','single','multiple','night','relight','climax','color','smoke','cascade','crackle','mixed'),default='show')
    p.add_argument('--mode',choices=('show','random'),default='show');p.add_argument('--export');p.add_argument('--codec',choices=('h264','h265'),default='h264')
    p.add_argument('--no-smoke',action='store_true');p.add_argument('--smoke-quality',choices=('low','medium','high','ultra'))
    p.add_argument('--no-sky',action='store_true')
    return p.parse_args()
if __name__=='__main__':
    options=parse()
    if options.seconds is not None and options.seconds<=0:raise SystemExit('--seconds must be positive')
    if options.start<0:raise SystemExit('--start must be nonnegative')
    if options.export and options.fps==0:raise SystemExit('Choose --fps 60 or 120 for deterministic video export')
    app=App(options)
    try:app.run()
    finally:
        if app.exporter and app.exporter.proc is not None and app.exporter.proc.poll() is None:app.exporter.proc.terminate();app.exporter.proc.wait()
        pygame.quit()
