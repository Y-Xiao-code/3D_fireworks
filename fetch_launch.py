import sys,urllib.request,re,subprocess,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'vendor'))
import imageio_ffmpeg
url='https://freesound.org/people/craigsmith/sounds/675773/'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
html=urllib.request.urlopen(req,timeout=25).read().decode()
matches=re.findall(r'https[^\s"<>]+675773[^\s"<>]+(?:mp3|ogg)',html)
print(matches)
if not matches:raise RuntimeError('No publicly accessible preview in source page; launch remains missing')
src=next(m for m in matches if m.startswith('https://cdn.') and '-hq.mp3' in m).replace('&amp;','&');root=Path(__file__).parent/'assets/audio';local=root/'source/launch_preview.mp3';local.write_bytes(urllib.request.urlopen(src,timeout=30).read())
subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-v','error','-i',str(local),'-ar','48000','-ac','2','-c:a','pcm_s16le',str(root/'launch/craigsmith_675773.wav')],check=True)
(root/'launch/source.json').write_text(json.dumps({'page':url,'download':src,'author':'craigsmith / USC Cinema vintage archive','license':'CC0','note':'Public preview transcoded to PCM16 48k stereo; archival recording, not synthesized.'},indent=2),'utf8')
