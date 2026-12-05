"""Concatenate the exact approved recordings, separated only by silence, for audition."""
import sys,json,wave
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import numpy as np
destination=Path(sys.argv[1]);destination.mkdir(parents=True,exist_ok=True);entries=json.loads((root/'assets/audio/library.json').read_text('utf8'))['entries'];parts=[];timeline=[];cursor=0
for item in entries:
    with wave.open(str(root/'assets/audio'/item['file']),'rb') as f:samples=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2).copy()
    timeline.append({'file':item['file'],'start_seconds':cursor/48000,'end_seconds':(cursor+len(samples))/48000});parts+=[samples,np.zeros((12000,2),'<i2')];cursor+=len(samples)+12000
with wave.open(str(destination/'Audio_Review_11Clips.wav'),'wb') as f:f.setparams((2,2,48000,0,'NONE','PCM'));f.writeframes(np.concatenate(parts).tobytes())
(destination/'Audio_Review_Timeline.json').write_text(json.dumps(timeline,indent=2),'utf8');print('review seconds',cursor/48000)
