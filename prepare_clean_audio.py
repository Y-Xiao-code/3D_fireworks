"""Build a curated replacement library from CC0 real recording previews.

Only crops, conservative gain and edge fades are applied. No synthesis, voice
separation or destructive frequency filtering. Offline classification is QA,
not a perceptual guarantee of complete absence of voices.
"""
import sys,json,hashlib,wave,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT/'vendor'))
import numpy as np,imageio_ffmpeg
out=ROOT/'assets/audio';source=out/'source_clean';cache={};entries=[]
sources=json.loads((source/'sources.json').read_text('utf8'))
def decode(number):
    if number not in cache:
        file=source/f'{number}.mp3'
        if number==675773:file=source/'675773.mp3'
        raw=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-i',str(file),'-f','f32le','-ar','48000','-ac','2','-'])
        cache[number]=np.frombuffer(raw,'<f4').reshape(-1,2)
    return cache[number]
def save(category,name,number,start,end,align=False):
    a=decode(number);s=a[int(start*48000):int(end*48000)].copy();actual_start=start
    if align:
        # Find strongest low-frequency attack within the selected real take.
        mono=s.mean(1);spectrum=np.fft.rfft(mono);frequency=np.fft.rfftfreq(len(mono),1/48000);spectrum[(frequency<35)|(frequency>700)]=0
        low=np.fft.irfft(spectrum,n=len(mono));block=240;count=len(low)//block
        rms=np.sqrt(np.mean(low[:count*block].reshape(-1,block)**2,axis=1));attack=np.maximum(0,rms-np.roll(rms,2));index=max(0,int(np.argmax(attack))*block-480)
        s=s[index:];actual_start+=index/48000
    fade_in=min(96,len(s)//4);fade_out=min(1440,len(s)//4)
    s[:fade_in]*=np.linspace(0,1,fade_in)[:,None];s[-fade_out:]*=np.linspace(1,0,fade_out)[:,None]
    peak=float(np.max(np.abs(s)));s*=min(4.,.88/max(.001,peak));s=np.clip(s,-.98,.98)
    path=out/category/(name+'.wav');path.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(path),'wb') as f:f.setparams((2,2,48000,0,'NONE','PCM'));f.writeframes(np.int16(s*32767).tobytes())
    author='soundmary' if number==117616 else 'Rudmer_Rotteveel' if number==336008 else 'craigsmith'
    row={'file':path.relative_to(out).as_posix(),'source_id':number,'source_page':f'https://freesound.org/people/{author}/sounds/{number}/','author':author,'license':'CC0-1.0','start_seconds':actual_start,'end_seconds':end,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'category':category,'processing':'real excerpt, PCM16 48k stereo, gain and 2ms/30ms edge fades only','review':'source replacement and automated audio-event screening; not a human-audited no-voice certification'}
    entries.append(row);print(row['file'],'seconds',len(s)/48000,'source',number,flush=True)
save('launch','isolated_launch_a',675773,.12,1.65)
save('launch','isolated_launch_b',675780,.06,1.35)
save('explosion','isolated_close',117616,0.,2.8,True)
save('explosion','isolated_rocket',336008,.65,2.39,True)
save('explosion','archive_shell_a',675774,4.9,7.6,True)
save('explosion','archive_shell_b',675774,9.1,12.2,True)
save('explosion','archive_small',675778,2.6,4.7,True)
save('crackle','recorded_fizz_a',117616,1.1,3.6)
save('crackle','recorded_fizz_b',675774,6.6,8.8)
save('echo','recorded_decay_a',117616,2.5,4.45)
save('echo','recorded_decay_b',675774,11.1,13.15)
manifest={'version':2,'selection':'explicit allowlist; legacy field_* files must never be loaded','human_audited':False,'entries':entries}
previous=out/'library.json'
if previous.exists():
    old=json.loads(previous.read_text('utf8'))
    if old.get('human_audited') and {e['file']:e['sha256'] for e in old['entries']}=={e['file']:e['sha256'] for e in entries}:
        manifest['human_audited']=True;manifest['human_review']=old['human_review']
        for entry in manifest['entries']:entry['review']='User auditioned all 11 exact hashed source clips: 未听到人声'
(out/'library.json').write_text(json.dumps(manifest,indent=2),'utf8')
