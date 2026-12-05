import sys,subprocess,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import imageio_ffmpeg
path=Path(sys.argv[1]);p=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(path),'-t','0','-f','null','-'],capture_output=True,text=True)
assert p.returncode==0,p.stderr
assert '48000 Hz, stereo' in p.stderr,p.stderr
assert re.search(r'(60|120) fps',p.stderr),p.stderr
print(p.stderr.split('Stream mapping:')[0]);print('PASS: video opened, native high-fps video and 48k stereo audio streams present')
if len(sys.argv)>2:
    seconds=float(sys.argv[2]);rate=int(sys.argv[3]) if len(sys.argv)>3 else 60
    duration=re.search(r'Duration: (\d+):(\d+):(\d+\.\d+)',p.stderr);h,m,s=map(float,duration.groups());assert abs(h*3600+m*60+s-seconds)<.05,p.stderr
    decode=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-threads','1','-i',str(path),'-map','0:v:0','-an','-progress','pipe:1','-nostats','-f','null','-'],capture_output=True,text=True,check=True)
    count=int(re.findall(r'frame=(\d+)',decode.stdout)[-1]);assert count==round(seconds*rate),(count,seconds*rate)
    result={'file':path.name,'duration_seconds':seconds,'fps':rate,'decoded_frames':count,'audio':'AAC 48000 Hz stereo','all_frames_decoded':True}
    (root/'reports'/('media_'+path.stem+'.json')).write_text(json.dumps(result,indent=2),'utf8');print('PASS actual decoded frame count:',count)
