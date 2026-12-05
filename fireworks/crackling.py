"""Audio windows consume small GPU event summaries, never entire particle state."""
import numpy as np
class CracklingController:
    def __init__(self,cfg):self.cfg=cfg;self.log=[];self.total=0;self.debris=0;self.last_collect=0.;self.last_audio=[-100.,-100.]
    def reset(self):self.log=[];self.total=0;self.debris=0;self.last_collect=0.;self.last_audio=[-100.,-100.]
    def update(self,time,engine,audio,force=False):
        interval=max(.08,self.cfg.get('crackle_audio_window',.1))
        if not force and time-self.last_collect<interval-1e-8:return
        self.last_collect=time;buckets=engine.collect_crack_events()
        for side,indices in enumerate(((0,1,4,5),(2,3,6,7))):
            q=buckets[list(indices)];count=int(q[:,0].sum())
            if not count:continue
            position=q[:,1:4].sum(axis=0)/(1024.*count);first=int(q[q[:,0]>0,5].min());last=int(q[:,6].max());strength=float(q[:,4].sum()/(1000*count));self.total+=count;self.debris+=int(q[:,7].sum())
            visual=(first+last)/240.;gain=float(np.clip(.10+np.sqrt(count)*.025,.10,.32))*strength
            audio.event(visual,'crackle_micro',position,gain,flavor='micro')
            if len(self.log)<4096:self.log.append({'time':visual,'collected_time':time,'first_time':first/120.,'last_time':last/120.,'events':count,'center':position.tolist(),'strength':strength,'debris':int(q[:,7].sum()),'audio_category':'crackle_micro'})
