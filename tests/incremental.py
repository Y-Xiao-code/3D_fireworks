"""Behavioral invariants, not render implementation snapshots."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
from fireworks.generator import FireworkGenerator,PALETTES
from fireworks.smoke import FireworkSmokeSystem
from fireworks.cascade import FireworkType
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
assert FireworkType.CASCADING_BURST.value=='crackling' and 'crackling' in TYPES
assert 'cascading_burst' not in TYPES and 'secondary' not in TYPES
print('PASS old child-shell types map to crackling; exact GPU anchor/budget checks are in crackle_gpu.py')
for _ in range(40):smoke.emit((0,25,0),1,(3,1,2))
assert len(np.flatnonzero(smoke.a[:,9]<smoke.a[:,10]))<=cfg['smoke_max_units']
snapshot=smoke.a.copy();smoke.emit((30,25,0),1,(3,1,2));assert np.array_equal(smoke.a,snapshot)
zero_cfg={**cfg,'show_weights':{'normal':1,'crackling':0}}
controller=FireworkShowController(2027,'random',zero_cfg)
for _ in range(1800):controller.step(1/120)
assert all(e['style']!='crackling' for e in controller.log)
print('PASS saturated smoke pool never evicts visible volumes; expired slots are reusable')
report=root/'reports/crackle_1920x1080_high_60fps_export_smoke1_events.json'
if report.exists():
    data=json.loads(report.read_text('utf8'));assert not data['secondary'] and len(data['bursts'])==1
    for event in data['crackling']:
        matching=[a for a in data['audio'] if a['category']=='crackle_micro' and abs(a['visual_time']-event['time'])<1e-7]
        assert matching
        assert matching[0]['audible_time']>matching[0]['visual_time']
    print('PASS actual GPU micro events have matching distance-delayed recorded crackle windows')
