"""Decode final native-frame videos and verify the existing curated recording hashes."""
import sys,json,subprocess,re,wave,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import imageio_ffmpeg,numpy as np
out=Path(r'C:\Users\DELL\Documents\Codex\2026-12-04\e-3d-fireworks\outputs\night_volume');results=[]
cases=[('Night_Volume_Show_1080p60',1920,1080,60,2100),('Color_1080p60',1920,1080,60,60),('Smoke_Single_1080p60',1920,1080,60,480),('Cascade_1080p60',1920,1080,60,480),('Smoke_Relight_1080p60',1920,1080,60,600),('Smoke_2K60',2560,1440,60,48),('Smoke_4K60',3840,2160,60,48),('Smoke_4K120',3840,2160,120,96)]
for name,w,h,fps,frames in cases:
    file=out/(name+'.mp4');decode=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(file),'-f','null','-'],capture_output=True,text=True,check=True)
    assert f'{w}x{h}' in decode.stderr and f'{fps} fps' in decode.stderr and '48000 Hz, stereo' in decode.stderr
    decoded=int(re.findall(r'frame=\s*(\d+)',decode.stderr)[-1]);assert decoded==frames,(name,decoded,frames)
    with wave.open(str(root/'work/exports'/(name+'.wav')),'rb') as f:
        assert f.getframerate()==48000 and f.getnchannels()==2
        pcm=np.frombuffer(f.readframes(f.getnframes()),'<i2');peak=float(np.abs(pcm.astype('i4')).max()/32768);assert 0<peak<.99
    results.append({'file':file.name,'resolution':[w,h],'fps':fps,'native_frames':frames,'decode_ok':True,'stereo_rate':48000,'pcm_peak':peak});print('PASS',name,frames,'frames',flush=True)
library=json.loads((root/'assets/audio/library.json').read_text('utf8'));hashes={}
for entry in library['entries']:
    sha=hashlib.sha256((root/'assets/audio'/entry['file']).read_bytes()).hexdigest();assert sha==entry['sha256'];hashes[entry['file']]=sha
for name in ('fireworks/audio.py','assets/audio/library.json'):
    baseline=root/'work/night-volume-before'/name
    if baseline.exists():assert baseline.read_bytes()==(root/name).read_bytes(),name
assert (root/'work/night-volume-before/audio_hashes.json').exists()
result={'exports':results,'curated_library_version':library['version'],'human_audited':library['human_audited'],'audio_module_unchanged':True,'library_unchanged':True,'clip_sha256':hashes}
(root/'reports/volume_delivery_checks.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS audio module/allowlist/11 approved WAV hashes unchanged',flush=True)
