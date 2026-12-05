"""Sequential native high-resolution export and decode checks; never extrapolate realtime FPS."""
import sys,subprocess,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import imageio_ffmpeg
out=Path(r'C:\Users\DELL\Documents\Codex\2026-12-04\e-3d-fireworks\outputs\night_volume')
cases=[('Smoke_Single_1080p60',1920,1080,60,'high','high','smoke',8,0,'h264'),('Cascade_1080p60',1920,1080,60,'high','high','cascade',8,0,'h264'),('Smoke_Relight_1080p60',1920,1080,60,'high','high','relight',10,0,'h264'),('Smoke_2K60',2560,1440,60,'high','high','smoke',.8,2,'h265'),('Smoke_4K60',3840,2160,60,'ultra','ultra','smoke',.8,2,'h265'),('Smoke_4K120',3840,2160,120,'ultra','ultra','smoke',.8,2,'h265')]
results=[];only=set(sys.argv[1:])
for name,w,h,fps,quality,smoke,scene,duration,start,codec in cases:
    if only and name not in only:continue
    file=out/(name+'.mp4');command=[str(root/'fireworks_gpu.exe'),'--scenario',scene,'--width',str(w),'--height',str(h),'--fps',str(fps),'--quality',quality,'--smoke-quality',smoke,'--seconds',str(duration),'--start',str(start),'--codec',codec,'--export',str(file)]
    with (root/'work'/(name+'.log')).open('w',encoding='utf8') as log:subprocess.run(command,cwd=root,stdout=log,stderr=subprocess.STDOUT,check=True)
    decode=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(file),'-f','null','-'],capture_output=True,text=True,check=True)
    assert '48000 Hz, stereo' in decode.stderr and f'{fps} fps' in decode.stderr,decode.stderr
    import re
    frames=int(re.findall(r'frame=\s*(\d+)',decode.stderr)[-1]);assert frames==round(duration*fps),(frames,duration*fps)
    report=json.loads((root/'reports'/f'{scene}_{w}x{h}_{quality}_{fps}fps_export_smoke1.json').read_text('utf8'))
    results.append({'file':file.name,'resolution':[w,h],'fps':fps,'frames':frames,'codec':codec,'audio':'48000 Hz stereo','decode_ok':True,'wall_seconds':report['wall_seconds']});print('PASS',name,frames,'native frames',flush=True)
    (root/'reports'/('volume_exports_'+name+'.json')).write_text(json.dumps(results[-1],indent=2),'utf8')
combined=[json.loads(p.read_text('utf8')) for p in (root/'reports').glob('volume_exports_*.json')]
(root/'reports/volume_exports.json').write_text(json.dumps(combined,indent=2),'utf8')
