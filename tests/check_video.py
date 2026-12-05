import sys,subprocess,json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import imageio_ffmpeg
path=Path(sys.argv[1]);p=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-i',str(path),'-t','0','-f','null','-'],capture_output=True,text=True)
assert p.returncode==0,p.stderr
assert '48000 Hz, stereo' in p.stderr,p.stderr
assert re.search(r'(60|120) fps',p.stderr),p.stderr
print(p.stderr.split('Stream mapping:')[0]);print('PASS: video opened, native high-fps video and 48k stereo audio streams present')
