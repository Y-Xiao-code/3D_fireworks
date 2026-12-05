import sys,json,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import numpy as np
from fireworks.scheduler import FireworkShowController
cfg=json.loads((root/'config.json').read_text('utf8'))
def simulate(fps):
    controller=FireworkShowController(2027,cfg=cfg);acc=0
    for frame in range(fps*15):
        acc+=1/fps;slot=True
        while acc>=1/120-1e-10:
            events=controller.step(1/120,can_emit=slot)
            if events:slot=False
            acc-=1/120
    return controller
controllers=[simulate(f) for f in (60,120,144)];first=controllers[0].log
assert all(c.log==first for c in controllers)
t=np.array([x['time'] for x in first]);opening=t[t<10];assert .1<=t[0]<=.3 and len(opening)>=16
assert np.min(np.diff(t))>=.15-1e-8;assert np.std(np.diff(opening))>.08
assert all(.8/cfg.get('launch_speed_multiplier',1.)<=e['duration']<=1.8/cfg.get('launch_speed_multiplier',1.) for e in first)
assert len({tuple(np.round(e['start'],2)) for e in first})==len(first)
assert len({tuple(np.round(e['center'],2)) for e in first})==len(first)
assert 'crackling' in set(e['style'] for e in first if e['time']<10)
assert all(e['style'] in ('sphere','chrysanthemum','layered','multicolor','strobe','crackling') for e in first)
c=FireworkShowController(2027,cfg=cfg);assert len(c.step(4))==1;assert not c.step(.01);assert len(c.step(2))==1
d=FireworkShowController(2027,cfg=cfg)
for _ in range(480):assert not d.step(1/120,budget={'allowed':False,'reason':'test_budget'})
assert len(d.step(1/120,budget={'allowed':True}))==1;assert d.next_time>d.time+.15-1e-8
print('PASS fixed-step 60/120/144 identical launches; minimum gaps, variable durations/positions, no catch-up burst and budget deferral')
print('Opening launch times:',np.round(opening,4).tolist(),flush=True)
previous=root/'reports/night_volume_before_events.json'
before_data=json.loads(previous.read_text('utf8'));before=before_data['launches'];result={'before':before,'after_unconstrained':first,'count_before10':sum(x['time']<10 for x in before),'count_after10':len(opening),'identical_at_fps':[60,120,144]}
(root/'reports/opening_schedule_checks.json').write_text(json.dumps(result,indent=2),'utf8')
baseline=root/'work/night-volume-before'
for name in ('shaders/bloom.frag',):
    assert (baseline/name).read_bytes()==(root/name).read_bytes(),name
print('PASS bloom kernel unchanged; launch duration respects configured speed; audio assets checked separately')
