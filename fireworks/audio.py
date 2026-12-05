"""Sample based 48 kHz stereo mixer. Same event timeline drives realtime/export."""
from pathlib import Path
import subprocess,wave,json,hashlib
import numpy as np
import pygame
import imageio_ffmpeg
ROOT=Path(__file__).resolve().parents[1]
class AudioSystem:
    rate=48000
    def __init__(self,seed=2027,enabled=True):
        self.rng=np.random.default_rng(seed);self.enabled=enabled;self.events=[];self.samples={};self.cursor=0
        manifest=json.loads((ROOT/'assets/audio/library.json').read_text('utf8'));self.library_version=manifest['version'];self.source_files={}
        for category in ('launch','explosion','crackle','echo'):
            self.samples[category]=[];self.source_files[category]=[]
            for entry in manifest['entries']:
                if entry['category']!=category:continue
                path=(ROOT/'assets/audio'/entry['file']).resolve();path.relative_to((ROOT/'assets/audio').resolve())
                if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha256']:raise ValueError('Audio asset differs from curated library: '+str(path))
                if path.name.startswith('field_'):raise ValueError('Retired crowd-contaminated recording is not allowed')
                with wave.open(str(path),'rb') as f:
                    if f.getframerate()!=48000 or f.getsampwidth()!=2 or f.getnchannels()!=2:raise ValueError('Audio must be PCM16 48k stereo: '+str(path))
                    self.samples[category].append(np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,2).astype('f4')/32768)
                    self.source_files[category].append(entry['file'])
        # Derive transient windows only from already audited real crackle recordings.
        # No explosion recording or synthesized signal is used for micro crackles.
        self.samples['crackle_micro']=[];self.source_files['crackle_micro']=[];self.micro_excerpts=[]
        for source_index,s in enumerate(self.samples['crackle']):
            block=240;n=len(s)//block;power=np.mean(s[:n*block].reshape(n,block,2)**2,axis=(1,2));rise=np.maximum(0,power-np.roll(power,2));picked=[]
            for candidate in np.argsort(rise)[::-1]:
                onset=int(candidate)*block
                if onset<480 or onset>len(s)-9600 or any(abs(onset-p)<7200 for p in picked):continue
                picked.append(onset);clip=s[onset-480:onset+8160].copy();clip[:96]*=np.linspace(0,1,96,dtype='f4')[:,None];clip[-480:]*=np.linspace(1,0,480,dtype='f4')[:,None]
                self.samples['crackle_micro'].append(clip);self.source_files['crackle_micro'].append(self.source_files['crackle'][source_index])
                self.micro_excerpts.append({'asset':self.source_files['crackle'][source_index],'start_sample':onset-480,'frames':len(clip)})
                if len(picked)>=8:break
        # Prepare pitch variants before playback, keeping resampling out of explosion frames.
        for category,pool in self.samples.items():
            variants=[]
            for s in pool:
                for pitch in (.98,1.,1.02):
                    index=np.arange(0,len(s),pitch)
                    variants.append(np.stack([np.interp(index,np.arange(len(s)),s[:,i]) for i in range(2)],1).astype('f4'))
            self.samples[category]=variants
        self.missing=[k for k,v in self.samples.items() if not v]
        if self.missing:print('MISSING REAL RECORDINGS:',', '.join(self.missing),flush=True)
        self.live=pygame.mixer.get_init() is not None
        if self.live:
            # Output format can differ from the request on multichannel devices.
            # Playback voices (set_num_channels) do not define output speaker channels.
            actual=pygame.mixer.get_init()
            if actual[:2]!=(self.rate,-16):
                pygame.mixer.quit()
                try:pygame.mixer.init(frequency=self.rate,size=-16,channels=2,buffer=512,allowedchanges=0)
                except pygame.error as exc:print('Live audio unavailable; rendering continues:',exc,flush=True)
            self.live=pygame.mixer.get_init() is not None
            if self.live:
                pygame.mixer.set_num_channels(32);print('Audio mixer:',pygame.mixer.get_init(),flush=True)
        self.playhead=0
        self.last_sample={};self.log=[]
    def event(self,time,category,position,gain=1,flavor=None):
        pool=self.samples[category]
        if not pool:return
        xyz=np.asarray(position);distance=float(np.linalg.norm(xyz-np.array((0,12,65))))
        delay=distance/343.;pan=float(np.clip(xyz[0]/45,-.85,.85));volume=gain*.23/(1+(distance/110)**1.5)*self.rng.uniform(.9,1.05)
        originals=max(1,len(pool)//3);choices=[i for i in range(originals) if i!=self.last_sample.get(category,-1)] or [0];original=int(self.rng.choice(choices));self.last_sample[category]=original;variant=int(self.rng.integers(3));sample=pool[original*3+variant].copy()
        if flavor=='small':
            sample=sample[:int(self.rate*self.rng.uniform(.65,.95))].copy();fade=min(720,len(sample));sample[-fade:]*=np.linspace(1,0,fade)[:,None]
        sample*=np.array((np.sqrt((1-pan)/2),np.sqrt((1+pan)/2)))*volume
        self.events.append((time+delay,sample));self.events.sort(key=lambda e:e[0])
        if len(self.log)<2048:
            entry={'visual_time':time,'audible_time':time+delay,'category':category,'flavor':flavor,'recording_index':original,'asset':self.source_files[category][original],'library_version':self.library_version,'pitch_variant':variant,'center':xyz.tolist(),'gain':volume}
            if category=='crackle_micro':entry['excerpt']=self.micro_excerpts[original]
            self.log.append(entry)
    @staticmethod
    def device_channels(stereo,channels):
        """Map the stereo master to SDL's actual speaker layout, not voice count."""
        if channels==1:return np.ascontiguousarray(stereo.mean(axis=1),dtype='f4')
        if channels==2:return np.ascontiguousarray(stereo,dtype='f4')
        if channels<1:raise ValueError('Invalid output channel count')
        output=np.zeros((len(stereo),channels),'f4')
        output[:,:2]=stereo  # SDL front L/R; do not invent center/LFE/rear content.
        return output
    def update(self,time):
        if not self.live or not self.enabled:return
        actual=pygame.mixer.get_init()
        if actual is None or actual[:2]!=(self.rate,-16):
            self.live=False;print('Live audio format changed; rendering continues without playback:',actual,flush=True);return
        channel=pygame.mixer.Channel(0)
        if channel.get_queue() is not None:return
        if not channel.get_busy():self.playhead=max(self.playhead,int(time*self.rate))
        start=self.playhead;end=start+1024;mix=np.zeros((1024,2),'f4')
        for t,s in self.events:
            offset=int(t*self.rate);left=max(start,offset);right=min(end,offset+len(s))
            if right>left:mix[left-start:right-start]+=s[left-offset:right-offset]
        # Soft-knee limiter only affects peaks above 0.85; no clipping from polyphony.
        magnitude=np.abs(mix);mix=np.sign(mix)*np.where(magnitude>.85,.85+.14*np.tanh((magnitude-.85)/.14),magnitude)
        device_mix=self.device_channels(mix,actual[2])
        sound=pygame.sndarray.make_sound(np.ascontiguousarray(np.int16(device_mix*32767)))
        if channel.get_busy():channel.queue(sound)
        else:channel.play(sound)
        self.playhead=end
    def reset(self):
        self.events=[];self.cursor=0;self.playhead=0
        self.log=[];self.last_sample={}
        if self.live:pygame.mixer.stop()
    def export(self,path,seconds,offset=0.):
        mix=np.zeros((int(seconds*self.rate),2),'f4')
        for t,s in self.events:
            start=int((t-offset)*self.rate);left=max(0,start);source=max(0,-start);length=min(len(s)-source,len(mix)-left)
            if length>0:mix[left:left+length]+=s[source:source+length]
        # Peak limiting is global, retaining relative dynamics and preventing clipping.
        peak=float(np.max(np.abs(mix)));mix*=min(1.,.94/max(peak,1e-6))
        with wave.open(str(path),'wb') as f:f.setparams((2,2,self.rate,0,'NONE','not compressed'));f.writeframes(np.int16(mix*32767).tobytes())

class VideoExporter:
    def __init__(self,path,w,h,fps,codec):
        self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);scratch=ROOT/'work/exports';scratch.mkdir(parents=True,exist_ok=True);self.temp=scratch/(self.path.stem+'.video.mp4');self.wav=scratch/(self.path.stem+'.wav');self.ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        self.proc=subprocess.Popen([self.ffmpeg,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-vf','vflip','-an','-c:v','libx265' if codec=='h265' else 'libx264','-threads','4','-preset','medium','-crf','17','-pix_fmt','yuv420p']+(['-x265-params','pools=4:frame-threads=2:log-level=error'] if codec=='h265' else [])+[str(self.temp)],stdin=subprocess.PIPE)
    def frame(self,data):
        for i in range(0,len(data),1048576):self.proc.stdin.write(data[i:i+1048576])
    def finish(self,audio,seconds,offset=0.):
        self.proc.stdin.close()
        if self.proc.wait():raise RuntimeError('FFmpeg encoding failed')
        audio.export(self.wav,seconds,offset)
        subprocess.run([self.ffmpeg,'-y','-loglevel','error','-i',str(self.temp),'-i',str(self.wav),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart','-shortest',str(self.path)],check=True)
