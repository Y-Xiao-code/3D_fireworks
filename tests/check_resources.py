import sys,wave,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'))
import imageio_ffmpeg,subprocess
for category in ('launch','explosion','crackle','echo'):
    files=list((root/'assets/audio'/category).glob('*.wav'));assert files,category
    for file in files:
        with wave.open(str(file),'rb') as f:assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(48000,2,2)
print('PASS: four real-recording categories, all PCM16 48k stereo')
for name in ('text.py','palettes.py','particles.py'):assert not (root/'fireworks'/name).exists()
for name in ('background.frag','particle.vert','trail.vert'):assert not (root/'shaders'/name).exists()
print('PASS: obsolete decorative modules removed')
