"""Extract documented real-recording excerpts. No generated sound sources."""
import sys,json,subprocess,wave,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
import numpy as np,imageio_ffmpeg
root=Path(__file__).parent/'assets/audio';src=root/'source/Fireworks.ogg'
assert hashlib.sha1(src.read_bytes()).hexdigest()=='7561ee4d079ea588141e36854e8c586920e8afa0'
raw=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(src),'-f','f32le','-ar','48000','-ac','2','-'])
a=np.frombuffer(raw,'<f4').reshape(-1,2);mono=a.mean(1);block=480
rms=np.sqrt(np.mean(mono[:len(mono)//block*block].reshape(-1,block)**2,axis=1));onsets=np.maximum(0,rms-np.roll(rms,3))
picked=[]
for idx in np.argsort(onsets)[::-1]:
 t=idx*.01
 if 3<t<len(a)/48000-5 and all(abs(t-p)>5 for p in picked):picked.append(t)
 if len(picked)==5:break
manifest=[]
def save(category,name,start,duration,description):
 start=max(0,start);s=a[int(start*48000):int((start+duration)*48000)].copy();fade=min(600,len(s)//3);s[:fade]*=np.linspace(0,1,fade)[:,None];s[-fade:]*=np.linspace(1,0,fade)[:,None]
 peak=np.max(np.abs(s));s*=.85/max(.01,peak);path=root/category/(name+'.wav');path.parent.mkdir(exist_ok=True)
 with wave.open(str(path),'wb') as f:f.setparams((2,2,48000,0,'NONE','PCM'));f.writeframes(np.int16(np.clip(s,-1,1)*32767).tobytes())
 manifest.append({'file':str(path.relative_to(root)),'source':'source/Fireworks.ogg','start_seconds':start,'duration_seconds':duration,'description':description})
for i,t in enumerate(picked):save('explosion',f'field_bang_{i+1}',t-.04,2.4,'Real field transient; may include nearby crackers/crowd. Onset detected by RMS rise.')
for i,t in enumerate(picked[:2]):save('crackle',f'field_crackle_{i+1}',t+.25,2.8,'Real post-bang crackling field excerpt, not an isolated studio stem.');save('echo',f'field_decay_{i+1}',t+1.,1.4,'Recorded decay/ambience, may include other fireworks; not a clean isolated impulse response.')
(root/'manifest.json').write_text(json.dumps(manifest,indent=2),'utf8')
print('Prepared',len(manifest),'real excerpts. Clean launch recording remains missing.')
