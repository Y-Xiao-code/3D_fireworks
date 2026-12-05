"""Compare emitted numeric arrays with the pre-upgrade source for all retained styles."""
import ast,sys,types,json,importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
from fireworks.engine import ParticleEngine
from fireworks.generator import FireworkGenerator
baseline=root/'work/night-volume-before/fireworks'
spec=importlib.util.spec_from_file_location('previous_generator',baseline/'generator.py');previous=importlib.util.module_from_spec(spec);spec.loader.exec_module(previous)
tree=ast.parse((baseline/'engine.py').read_text('utf8'));method=next(m for cls in tree.body if isinstance(cls,ast.ClassDef) and cls.name=='ParticleEngine' for m in cls.body if isinstance(m,ast.FunctionDef) and m.name=='burst');scope={'np':np};exec(compile(ast.Module(body=[method],type_ignores=[]),'baseline_burst','exec'),scope)
def generate(burst,generator,style):
    dummy=types.SimpleNamespace(rng=np.random.default_rng(2027),capacity=24576,cfg={},captures=[])
    dummy.generator=generator(dummy.rng)
    def emit(*args,**kwargs):dummy.captures.append((args,kwargs))
    dummy.emit=emit;burst(dummy,(0,25,0),style,0,1,1,'red_gold_blue_violet');return dummy
styles=('sphere','chrysanthemum','layered','secondary','strobe','multicolor','cascading_burst')
for style in styles:
    a=generate(scope['burst'],previous.FireworkGenerator,style);b=generate(ParticleEngine.burst,FireworkGenerator,style)
    for (aa,ak),(ba,bk) in zip(a.captures,b.captures):
        for x,y in zip(aa,ba):assert np.array_equal(np.asarray(x),np.asarray(y)),style
        assert ak==bk
    assert a.last_burst['counts']==b.last_burst['counts']
assert (root/'fireworks/audio.py').read_bytes()==(baseline/'audio.py').read_bytes()
for name in ('update.comp','bloom.frag'):assert (root/'shaders'/name).read_bytes()==(baseline.parent/'shaders'/name).read_bytes()
print('PASS all seven retained styles: identical emitted positions, velocities, colors, lifetimes, size, drag, ember parameters; audio/compute/bloom unchanged')
(root/'reports/preserved_fireworks.json').write_text(json.dumps({'styles':styles,'numeric_emission_unchanged':True,'audio_module_unchanged':True,'compute_shader_unchanged':True,'bloom_kernel_unchanged':True},indent=2),'utf8')
