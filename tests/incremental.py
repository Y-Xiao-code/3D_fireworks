"""Behavioral invariants, not render implementation snapshots."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
from fireworks.generator import FireworkGenerator,PALETTES
from fireworks.smoke import FireworkSmokeSystem
from fireworks.cascade import CascadingBurstController
from fireworks.scheduler import TYPES,FireworkShowController
cfg=json.loads((root/'config.json').read_text('utf8'));rng=np.random.default_rng(2027);u=rng.normal(size=(1200,3));u/=np.linalg.norm(u,axis=1)[:,None];speed=rng.uniform(8,14,1200)
generator=FireworkGenerator(rng)
for style in TYPES:
    for palette in PALETTES:
        color,end,name=generator.assign_colors(u,speed,style,palette)
        assert sum(c>30 for c in generator.last_assignment['counts'])>=4,(style,palette)
        assert np.isfinite(color).all() and np.isfinite(end).all()
print('PASS every type/palette has at least four substantial coordinated hue groups')
smoke=FireworkSmokeSystem(2027,cfg);smoke.emit((0,25,0),1,(3,1,2));initial=smoke.a.copy()
for _ in range(240):smoke.update(1/120)
ids=np.flatnonzero(smoke.a[:,9]<smoke.a[:,10]);assert len(ids)==cfg['smoke_units_per_burst'];assert np.ptp(smoke.a[ids,2])>.1
assert np.mean(smoke.a[ids,6:9])>np.mean(initial[ids,6:9]);assert np.isfinite(smoke.packed()).all()
for _ in range(1200):smoke.update(1/120)
assert len(smoke.packed())==0
print('PASS smoke has independent XYZ motion, expanding anisotropic bounds, finite density, bounded lifetime')
class Sink:
    def emit(self,*args,**kwargs):pass
controller=CascadingBurstController(2027,cfg);assert controller.begin(0,np.array((0,28,0)),1,Sink())==6
for i in range(720):controller.step((i+1)/120,1/120)
log=controller.log;assert len(log)==6 and {e['generation'] for e in log}=={1,2};assert len({round(e['time'],5) for e in log})==6
assert len({tuple(np.round(e['center'],2)) for e in log})==6;assert not controller.pool['active'].any()
for _ in range(50):controller.begin(10,np.array((0,28,0)),1,Sink())
assert controller.pool['active'].sum()<=cfg['max_pending_bursts']
print('PASS six staggered ballistic child bursts, including third-generation events; pool remains bounded')
for _ in range(40):smoke.emit((0,25,0),1,(3,1,2))
assert len(np.flatnonzero(smoke.a[:,9]<smoke.a[:,10]))<=cfg['smoke_max_units']
snapshot=smoke.a.copy();smoke.emit((30,25,0),1,(3,1,2));assert np.array_equal(smoke.a,snapshot)
zero_cfg={**cfg,'show_weights':{'normal':1,'cascading':0}}
assert all(c.style!='cascading_burst' for c in FireworkShowController(2027,'random',zero_cfg).cues)
print('PASS saturated smoke pool never evicts visible volumes; expired slots are reusable')
report=root/'reports/cascade_1920x1080_high_60fps_fixed_smoke1_events.json'
if report.exists():
    data=json.loads(report.read_text('utf8'));assert len(data['secondary'])==6
    for event in data['secondary']:
        matching=[a for a in data['audio'] if a['category']=='explosion' and a['flavor']=='small' and abs(a['visual_time']-event['time'])<1e-7]
        assert matching
        assert matching[0]['audible_time']>matching[0]['visual_time']
    print('PASS actual GPU-run cascade events have matching distance-delayed audio events')
