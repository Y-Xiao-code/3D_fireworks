"""Bounded delayed-burst pool. No object is created per firework star."""
from enum import Enum
import numpy as np

class FireworkType(str,Enum):
    SPHERE='sphere'
    CASCADING_BURST='cascading_burst'
    MULTI_BURST='cascading_burst'

DelayedBurstParticle=np.dtype([('position','f4',3),('velocity','f4',3),('drag','f4'),('fuse','f8')])
SecondaryBurstEvent=np.dtype([('active','?'),('due','f8'),('position','f4',3),('velocity','f4',3),('drag','f4'),('generation','i4'),('root','i4'),('child','?'),('scale','f4')])

class CascadingBurstController:
    def __init__(self,seed,cfg):
        self.rng=np.random.default_rng(seed+710);self.cfg=cfg;self.pool=np.zeros(int(cfg.get('max_pending_bursts',64)),dtype=SecondaryBurstEvent);self.root=0;self.log=[]
    def reset(self):self.pool['active']=False;self.root=0;self.log=[]
    def _put(self,time,center,velocity,delay,root,generation,child,scale):
        free=np.flatnonzero(~self.pool['active'])
        if not len(free):return False
        i=free[0];self.pool[i]=(True,time+delay,center,velocity,.19,generation,root,child,scale);return True
    def begin(self,time,center,scale,engine):
        if len(np.unique(self.pool['root'][self.pool['active']]))>=self.cfg.get('max_cascades',2):return 0
        total=int(np.clip(self.cfg.get('secondary_bursts',6),3,8));third=min(2,total//3);first=total-third;self.root+=1
        angles=np.arange(first)*2*np.pi/first+self.rng.uniform(0,2*np.pi)
        direction=np.column_stack((np.cos(angles),np.sin(angles)*.7+self.rng.uniform(.2,.6,first),self.rng.uniform(-.8,.8,first)))
        direction/=np.linalg.norm(direction,axis=1)[:,None];velocity=direction*self.rng.uniform(6,8,(first,1))*scale
        delays=np.linspace(.65,1.95,first)+self.rng.uniform(-.06,.06,first)
        for i in range(first):self._put(time,center,velocity[i],float(delays[i]),self.root,1,i<third,float(self.rng.uniform(.24,.36))*scale)
        # Visible low-speed carriers share the exact integrator/drag of their event records.
        engine.emit(center,velocity,np.tile((4.3,3.4,1.4),(first,1)),delays+.15,.065,.19,8)
        n=int(260*self.cfg.get('particle_density',1.));v=self.rng.normal(0,(1.6,.6,1.5),(n,3));v[:,1]-=1.2
        engine.emit(center,v,np.tile((4.3,2.5,.5),(n,1))*self.rng.uniform(.6,1.,(n,1)),self.rng.uniform(3.8,5.8,n),self.rng.uniform(.027,.048,n),.12,9)
        return total
    def step(self,time,dt):
        ids=np.flatnonzero(self.pool['active']);self.pool['velocity'][ids,1]-=4.7*dt
        self.pool['velocity'][ids]*=np.exp(-self.pool['drag'][ids,None]*dt);self.pool['position'][ids]+=self.pool['velocity'][ids]*dt
        due=ids[self.pool['due'][ids]<=time+1e-9];events=self.pool[due].copy();self.pool['active'][due]=False
        for e in events:
            if e['child']:
                velocity=self.rng.normal(0,1.6,3)+np.array((0,1.5,0));self._put(time,e['position'],velocity,float(self.rng.uniform(.6,.95)),int(e['root']),2,False,float(e['scale'])*.65)
            if len(self.log)<2048:self.log.append({'time':time,'center':e['position'].tolist(),'generation':int(e['generation']),'root':int(e['root'])})
        return events
