"""Pooled 3D advecting smoke ellipsoids, rendered through procedural volume integration."""
import numpy as np

class FireworkSmokeSystem:
    def __init__(self,seed,cfg):
        self.cfg=cfg;self.rng=np.random.default_rng(seed+411);self.maximum=int(np.clip(cfg.get('smoke_max_units',192),8,256));self.a=np.zeros((self.maximum,20),'f4');self.a[:,9]=100
        self.lights=np.zeros((64,8),'f4');self.light_velocity=np.zeros((64,3),'f4');self.light_cursor=0;self.last_peak=0;self.dropped_units=0
    def reset(self):self.a[:]=0;self.a[:,9]=100;self.lights[:]=0;self.light_velocity[:]=0;self.light_cursor=0;self.last_peak=0;self.dropped_units=0
    def emit(self,center,scale,color,small=False,style='sphere',clusters=None):
        if not self.cfg.get('smoke',True):return
        free=np.flatnonzero(self.a[:,9]>=self.a[:,10]);n=min(self.maximum,int(self.cfg.get('smoke_units_per_burst',7) if not small else 2))
        # Never evict a visible dense cloud to make space. Admission normally reserves room.
        self.dropped_units+=max(0,n-len(free));n=min(n,len(free))
        ids=free[:n];rng=self.rng;self.a[ids]=0
        direction=rng.normal(size=(n,3));direction/=np.maximum(1e-6,np.linalg.norm(direction,axis=1)[:,None]);factor=np.resize(np.array((1.5,1.05,.85,.7,.65,.48,.42)),n)
        radius=self.cfg.get('smoke_initial_radius',1.6)*max(.22,scale)*(self.cfg.get('secondary_burst_smoke_scale',.8) if small else 1.)
        self.a[ids,:3]=np.asarray(center)+direction*rng.uniform(.2,.8,(n,1))*radius;self.a[ids,3:6]=direction*rng.uniform(.25,.95,(n,1))*max(.3,scale);self.a[ids,4]+=.35
        self.a[ids,6:9]=rng.uniform(.8,1.2,(n,3))*factor[:,None]*radius;self.a[ids,9]=0;self.a[ids,10]=rng.uniform(self.cfg.get('smoke_lifetime_min',6.),self.cfg.get('smoke_lifetime_max',10.),n)*( .65 if small else 1.)
        self.a[ids,11]=rng.uniform(.75,1.1,n)*self.cfg.get('smoke_density',.8);self.a[ids[:1],11]*=self.cfg.get('smoke_core_density',1.6)
        self.a[ids,12]=rng.uniform(.4,.9,n);self.a[ids,13]=rng.uniform(0,1000,n)
        self.a[ids,14:17]=rng.uniform(.85,.96,(n,1));self.a[ids,17:20]=rng.uniform(.65,1.,(n,3))*max(.25,scale)*self.cfg.get('smoke_expansion_speed',.8)
        for cluster in clusters or [{'velocity':[0,0,0],'color':color}]:
            k=self.light_cursor%len(self.lights);light=self.lights[k];light[:3]=center;light[3:6]=cluster['color'];light[6]=0;light[7]=min(1.4,scale)*(.2 if small else .32);self.light_velocity[k]=cluster['velocity'];self.light_cursor+=1
    def update(self,dt):
        ids=np.flatnonzero(self.a[:,9]<self.a[:,10]);q=self.a[ids].copy();q[:,9]+=dt;t=q[:,9];s=q[:,13]
        # Continuous divergence-free curl of A=(sin(z+t),sin(x+t),sin(y+t)).
        p=q[:,:3]*.21;s=s*.1;turbulence=np.column_stack((np.cos(p[:,1]+t*.31+s)-np.cos(p[:,2]+t*.27+s),np.cos(p[:,2]+t*.27+s)-np.cos(p[:,0]+t*.23+s),np.cos(p[:,0]+t*.23+s)-np.cos(p[:,1]+t*.31+s)))*self.cfg.get('smoke_turbulence_strength',.18)
        q[:,3:6]+=turbulence*dt;q[:,4]+=q[:,12]*np.exp(-t*.18)*dt*self.cfg.get('smoke_buoyancy',.32);q[:,3:6]*=np.exp(-.18*dt)
        q[:,:3]+=q[:,3:6]*dt+np.asarray(self.cfg.get('smoke_wind',(.16,0,.035)))*dt;q[:,6:9]+=q[:,17:20]*dt/(1+t[:,None]*.4);self.a[ids]=q;self.lights[:,6]+=dt;self.last_peak=max(self.last_peak,len(ids))
        self.light_velocity[:,1]-=4.7*self.cfg.get('gravity_multiplier',.65)*dt;self.light_velocity*=np.exp(-.23*self.cfg.get('particle_drag_multiplier',.8)*dt);self.lights[:,:3]+=self.light_velocity*dt
    def packed(self,lod=0):
        ids=np.flatnonzero(self.a[:,9]<self.a[:,10])
        if not len(ids):return np.empty((0,12),'f4')
        # Keep all live volumes, including residual smoke. LOD changes ray samples, not existence.
        q=self.a[ids];distance=np.linalg.norm(q[:,:3]-np.array((0,12,65)),axis=1);q=q[np.argsort(-distance)]
        age=q[:,9]/q[:,10];density=q[:,11]*np.exp(-q[:,9]*.10)*(1-age)**1.25
        return np.column_stack((q[:,:3],q[:,6:9],q[:,14:17],density,q[:,9],q[:,13])).astype('f4')
    def packed_lights(self):
        energy=np.exp(-self.lights[:,6]*.7)*self.lights[:,7];ids=np.flatnonzero(energy>.003)
        ids=ids[np.argsort(-energy[ids])[:int(np.clip(self.cfg.get('smoke_max_lights',8),1,12))]];q=self.lights[ids];out=np.zeros((len(ids),8),'f4');out[:,:3]=q[:,:3];out[:,3]=energy[ids];out[:,4:7]=q[:,3:6];return out
