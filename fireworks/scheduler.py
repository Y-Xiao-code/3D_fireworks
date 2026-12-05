"""Renewal-event launch scheduling, independent from presentation frame rate."""
from dataclasses import dataclass,replace
import numpy as np

TYPES=('sphere','chrysanthemum','layered','strobe','multicolor','crackling')
COLORS=((5.,2.8,.65),(4.,3.8,3.4),(4.,.15,.06),(3.2,.45,.8),(1.2,.2,3.),(.18,.8,3.5),(.25,2.8,.35))

@dataclass
class Cue:
    time:float
    style:str
    center:tuple
    color:int=0
    scale:float=1.
    start:tuple|None=None
    velocity:tuple|None=None
    flight_duration:float|None=None
    palette:str|None=None
    drift:tuple|None=None
    audio_event:str='launch'
    identifier:int=0

class FireworkShowController:
    duration=35.
    def __init__(self,seed=2027,mode='show',cfg=None):
        self.seed=seed;self.mode=mode;self.cfg=cfg or {};self.reset()
    def _range(self,key,default):
        low,high=self.cfg.get(key,default)
        if low<=0 or high<low:raise ValueError('Invalid launch interval '+key)
        return float(low),float(high)
    def reset(self):
        self.rng=np.random.default_rng(self.seed);self.timing_rng=np.random.default_rng(self.seed);self.time=0.;self.cues=[];self.pending=None;self.automatic=True
        self.next_time=float(self.timing_rng.uniform(*self._range('first_launch_delay',(.1,.3))))
        self.last_time=-100.;self.last_cascade=-100.;self.last_lane=-1
        self.serial=0;self.log=[];self.delays=[];self.recent=[];self.seen=set();self.last_delay_log=-100.
    def _interval(self,time):
        opening=self.cfg.get('opening_seconds',10.);blend=np.clip((time-opening)/self.cfg.get('opening_transition_seconds',2.),0,1)
        a=np.array(self._range('opening_launch_interval',(.15,.65)));b=np.array(self._range('normal_launch_interval',(.4,1.2)))
        low,high=a*(1-blend)+b*blend
        if self.mode!='random' and 24<time<28:high=min(high,.78)
        # Both short runs and longer breathing gaps, never a repeating fixed pattern.
        v=self.timing_rng.beta(1.1,1.25) if self.timing_rng.random()<.65 else self.timing_rng.beta(2.4,1.0)
        return float(low+(high-low)*v)
    def prepare(self,cue):
        if cue.start is not None and cue.velocity is not None and cue.flight_duration is not None:return cue
        from .generator import PALETTES
        duration=cue.flight_duration or float(self.rng.uniform(*self._range('flight_duration_range',(.8,1.8))))
        target=np.asarray(cue.center,dtype=float)
        duration/=self.cfg.get('launch_speed_multiplier',.8)
        start=np.asarray(cue.start if cue.start is not None else (np.clip(target[0]+self.rng.uniform(-8,8),-34,34),self.rng.uniform(-15,-12),target[2]+self.rng.uniform(-4,6)))
        acceleration=np.array((0,-4.7*self.cfg.get('gravity_multiplier',.65),0));velocity=(target-start-.5*acceleration*duration*duration)/duration
        palettes=tuple(PALETTES)
        return replace(cue,start=tuple(start),velocity=tuple(velocity),flight_duration=duration,palette=cue.palette or str(self.rng.choice(palettes)),drift=cue.drift or (float(self.rng.uniform(-.25,.25)),0.,float(self.rng.uniform(-.2,.2))))
    def enqueue(self,cues):
        if isinstance(cues,Cue):cues=[cues]
        for cue in cues[:max(0,32-len(self.cues))]:self.cues.append(self.prepare(cue))
        self.cues.sort(key=lambda c:c.time)
    def _candidate(self):
        weights=self.cfg.get('show_weights',{'normal':.7,'crackling':.3});p=np.array([weights.get('normal',.7),weights.get('crackling',weights.get('cascading',.3))],float);p=np.maximum(p,0);p=p/p.sum() if p.sum() else np.array((1.,0.))
        category=str(self.rng.choice(('normal','crackling'),p=p))
        if self.time<self.cfg.get('opening_seconds',10.) and self.time>3:
            absent=[k for k in ('crackling',) if k not in self.seen and p[1]>0]
            if absent:category=absent[0]
        if category=='crackling' and self.time-self.last_cascade>=self.cfg.get('crackle_shell_spacing',self.cfg.get('cascade_spacing',3.)):style='crackling'
        else:
            normal=('sphere','chrysanthemum','layered','multicolor','strobe','sphere')
            style=str(self.rng.choice(normal))
        lane=int(self.rng.choice([i for i in range(5) if i!=self.last_lane]));self.last_lane=lane
        duration=float(self.rng.uniform(*self._range('flight_duration_range',(.8,1.8))))
        recent=[c for c in self.recent if abs(c.time+c.flight_duration-self.time-duration)<1.4]
        best=None;score=-1
        for _ in range(12):
            x=(-29,-15,0,15,29)[lane]+self.rng.uniform(-3,3)
            center=np.array((x,self.rng.uniform(21,34),self.rng.uniform(-16,1)))
            distance=min((np.linalg.norm((center-np.asarray(c.center))*np.array((1,1,.65))) for c in recent),default=100.)
            if distance>score:score=distance;best=center
            if distance>=self.cfg.get('burst_center_spacing',17.):break
            lane=int(self.rng.integers(5))
        scale=float(self.rng.uniform(.72,1.0 if self.time<10 else 1.05))
        return self.prepare(Cue(self.time,style,tuple(best),int(self.rng.integers(7)),scale,flight_duration=duration))
    def step(self,dt,can_emit=True,budget=None):
        self.time+=dt
        if not can_emit:return []
        queued=bool(self.cues and self.cues[0].time<=self.time+1e-9)
        if queued:candidate=self.cues[0]
        elif self.automatic and self.time>=self.next_time and self.time<self.cfg.get('last_auto_launch',28.):
            if self.pending is None:self.pending=self._candidate()
            candidate=self.pending
        else:return []
        if self.time-self.last_time<self.cfg.get('minimum_launch_gap',.15)-1e-9:return []
        budget=budget() if callable(budget) else budget
        if budget and not budget.get('allowed',True):
            if self.time-self.last_delay_log>=.2 and len(self.delays)<2048:self.delays.append({'time':self.time,'reason':budget.get('reason'),'planned_time':candidate.time});self.last_delay_log=self.time
            return []
        self.serial+=1;cue=replace(candidate,time=self.time,identifier=self.serial)
        if queued:self.cues.pop(0)
        else:self.pending=None
        self.last_time=self.time;self.next_time=self.time+self._interval(self.time);self.recent=(self.recent+[cue])[-64:]
        if cue.style=='crackling':self.last_cascade=self.time;self.seen.add('crackling')
        else:self.seen.add('normal')
        if len(self.log)<2048:self.log.append({'id':cue.identifier,'time':cue.time,'start':list(cue.start),'center':list(cue.center),'velocity':list(cue.velocity),'duration':cue.flight_duration,'expected_burst_time':cue.time+cue.flight_duration,'style':cue.style,'scale':cue.scale,'palette':cue.palette,'audio_event':cue.audio_event})
        return [cue]
    def climax(self):
        cues=[];time=self.time
        for i,x in enumerate((-27,-14,0,14,27)):
            if i:time+=float(self.rng.uniform(*self._range('opening_launch_interval',(.15,.65))))
            style='crackling' if i==2 and self.rng.random()<self.cfg.get('climax_crackle_probability',.45) else 'layered'
            cues.append(Cue(time,style,(x,28+(i%2)*4,-i*2),i%7,.85))
        return cues
