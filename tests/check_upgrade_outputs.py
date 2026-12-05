import sys,json,wave
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
from PIL import Image
out=Path(sys.argv[1])
for name in ('color','smoke','cascade_primary','cascade_secondary','cascade_tertiary','cascade_rain','mixed','mixed_climax'):
    a=np.asarray(Image.open(out/(name+'.png')));assert a.shape==(1080,1920,3);assert np.mean(np.max(a,axis=2)==0)>.45
print('PASS eight actual render captures, 1080P and predominantly pure black background')
events=json.loads((root/'reports/cascade_1920x1080_high_60fps_export_smoke1_events.json').read_text('utf8'))
assert len(events['secondary'])==6 and len({e['time'] for e in events['secondary']})==6
assert all(sum(x>5 for x in e['counts'])>=4 for e in events['bursts'])
audio=[e for e in events['audio'] if e['category']=='explosion' and e['flavor']=='small'];assert len(audio)==6
assert all(a['recording_index']!=b['recording_index'] for a,b in zip(audio,audio[1:]))
print('PASS cascade has six staggered centers, >=4 substantial color groups in every burst, non-repeating adjacent real explosion takes')
for name in ('Smoke_1080p60','Cascading_1080p60','Mixed_Show_1080p60'):
    with wave.open(str(root/'work/exports'/(name+'.wav')),'rb') as f:
        assert f.getframerate()==48000 and f.getnchannels()==2
        a=np.frombuffer(f.readframes(f.getnframes()),'<i2');peak=np.max(np.abs(a.astype('i4')))/32768
        assert 0<peak<.99;print(name,'PCM peak',round(float(peak),4))
print('PASS real-recording mixes are non-silent and below clipping')
