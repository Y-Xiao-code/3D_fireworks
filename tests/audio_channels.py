"""Real SDL sound construction and playback with forced speaker layouts."""
import os,sys,wave
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
os.environ['SDL_AUDIODRIVER']='dummy'
import numpy as np,pygame
from fireworks.audio import AudioSystem
audio=None
for channels in (1,2,4,6):
    pygame.mixer.quit();pygame.mixer.init(frequency=48000,size=-16,channels=channels,buffer=512,allowedchanges=0)
    actual=pygame.mixer.get_init();assert actual==(48000,-16,channels),actual
    if audio is None:audio=AudioSystem()
    audio.live=True;audio.enabled=True;audio.reset()
    # Asymmetric content verifies front L/R preservation and mono averaging.
    stereo=np.tile(np.array((.2,-.1),'f4'),(1024,1));mapped=audio.device_channels(stereo,channels)
    if channels==6:
        try:pygame.sndarray.make_sound(np.int16(stereo*32767))
        except ValueError as exc:assert 'depth' in str(exc);print('REPRODUCED original surround-depth error:',exc,flush=True)
        else:raise AssertionError('Expected old stereo-array/surround mismatch')
    if channels==1:assert mapped.shape==(1024,) and np.allclose(mapped,.05)
    else:
        assert mapped.shape==(1024,channels) and np.array_equal(mapped[:,:2],stereo)
        assert not np.any(mapped[:,2:])
    sound=pygame.sndarray.make_sound(np.ascontiguousarray(np.int16(mapped*32767)))
    assert sound.get_length()>0
    audio.events=[(0.,stereo)]
    for t in (0.,.01,.03):audio.update(t);pygame.time.wait(2)
    assert pygame.mixer.Channel(0).get_busy()
    print('PASS actual SDL mono/stereo/surround layout:',actual,flush=True)
# Initialization repairs a changed rate/sample format before playing any sounds.
pygame.mixer.quit();pygame.mixer.init(frequency=44100,size=-16,channels=2,allowedchanges=0)
audio=AudioSystem();assert pygame.mixer.get_init()==(48000,-16,2)
print('PASS 44100 Hz mismatch reinitialized to PCM16/48000/stereo')
scratch=root/'work/audio-regression';scratch.mkdir(parents=True,exist_ok=True)
audio.events=[(0.,np.tile(np.array((.2,-.1),'f4'),(480,1)))];path=scratch/'stereo.wav';audio.export(path,.02)
with wave.open(str(path),'rb') as f:assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(48000,2,2)
print('PASS offline export remains 48kHz PCM16 stereo')
pygame.quit()
