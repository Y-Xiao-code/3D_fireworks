import ast,json,sys,types,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')];import numpy as np
from fireworks.engine import ParticleEngine
from fireworks.generator import FireworkGenerator
from fireworks.scheduler import FireworkShowController,Cue
cfg=json.loads((root/'config.json').read_text());oldcfg=json.loads((root/'work/cloud-before/config.json').read_text());tree=ast.parse((root/'work/cloud-before/fireworks/engine.py').read_text());method=next(m for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=='ParticleEngine' for m in cls.body if isinstance(m,ast.FunctionDef) and m.name=='burst');ns={'np':np};exec(compile(ast.Module(body=[method],type_ignores=[]),'previous_burst','exec'),ns)
def emit(fn,config):
    q=types.SimpleNamespace(rng=np.random.default_rng(2027),capacity=24576,cfg=config,emissions=[]);q.generator=FireworkGenerator(q.rng);q.emit=lambda *args:q.emissions.append(args);fn(q,(0,25,0),'sphere',0,1,1,'red_gold_blue_violet');return q.emissions[0]
a=emit(ns['burst'],oldcfg);b=emit(ParticleEngine.burst,cfg);assert np.allclose(b[1],a[1]*.85) and np.allclose(b[3],a[3]*1.25) and np.allclose(b[5],a[5]*.8)
old=FireworkShowController(cfg={**oldcfg,'launch_speed_multiplier':1.,'gravity_multiplier':1.});new=FireworkShowController(cfg=cfg);ca=old.prepare(Cue(0,'sphere',(0,25,0)));cb=new.prepare(Cue(0,'sphere',(0,25,0)));assert abs(cb.flight_duration/ca.flight_duration-1.25)<1e-9
t=cb.flight_duration;end=np.array(cb.start)+np.array(cb.velocity)*t+np.array((0,-2.35*cfg['gravity_multiplier']*t*t,0));assert np.max(np.abs(end-cb.center))<1e-6
result={'initial_velocity_ratio':.85,'lifetime_ratio':1.25,'drag_ratio':.8,'flight_duration_ratio':1.25,'launch_endpoint_max_error':float(np.max(np.abs(end-cb.center))),'crackling_audio_checked_separately':True}
(root/'reports/cloud_motion_checks.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result))
