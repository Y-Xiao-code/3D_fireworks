"""Check actual rendered/exported timeline, true-recording provenance and PCM mix."""
import sys,json,wave,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
library=json.loads((root/'assets/audio/library.json').read_text('utf8'));approved={e['file']:e for e in library['entries']}
for name,entry in approved.items():
    assert hashlib.sha256((root/'assets/audio'/name).read_bytes()).hexdigest()==entry['sha256']
width=int(sys.argv[1]) if len(sys.argv)>1 else 1920;height=width*9//16;tag='1080p60' if width==1920 else '540p60'
result={'resolution':[width,height],'library_recordings_verified':len(approved),'scenes':{}}
for scene in ('crackle','mixed'):
    stem=f'{scene}_{width}x{height}_high_60fps_export_smoke1';data=json.loads((root/'reports'/(stem+'_events.json')).read_text('utf8'));report=json.loads((root/'reports'/(stem+'.json')).read_text('utf8'))
    assert not data['secondary'] and all(not b['small'] for b in data['bursts'])
    assert all(b['style']!='cascading_burst' for b in data['bursts'])
    cracks=data['crackling'];sounds=[a for a in data['audio'] if a['category']=='crackle_micro'];assert len(cracks)==len(sounds)>10
    assert sum(e['events'] for e in cracks)==report['crackle_events']
    assert sum(e['debris'] for e in cracks)==report['micro_fragments_emitted']
    for visual,sound in zip(cracks,sounds):
        assert visual['first_time']<=visual['time']<=visual['last_time']<=visual['collected_time']+1e-7
        assert visual['collected_time']-visual['first_time']<.12
        assert abs(sound['visual_time']-visual['time'])<1e-7
        assert np.allclose(sound['center'],visual['center'])
        distance=np.linalg.norm(np.array(sound['center'])-(0,12,65));assert abs(sound['audible_time']-sound['visual_time']-distance/343)<1e-7
        assert sound['asset']==sound['excerpt']['asset'] and approved[sound['asset']]['category']=='crackle'
        assert sound['excerpt']['frames']==8640 and sound['excerpt']['start_sample']>=0
    assert len({(s['asset'],s['excerpt']['start_sample']) for s in sounds})>=8
    assert all(a['asset'] in approved and a['library_version']==2 for a in data['audio'])
    assert not any(a['flavor']=='small' and a['category']=='explosion' for a in data['audio'])
    if scene=='crackle':assert len(data['bursts'])==1
    else:
        times=np.array([e['time'] for e in data['launches']]);assert .1<=times[0]<=.3 and np.min(np.diff(times))>=.15-1e-7 and np.std(np.diff(times[times<10]))>.08
    wav=root/'work/exports'/((('Crackling_Single_' if scene=='crackle' else 'Crackling_Show_')+tag)+'.wav')
    with wave.open(str(wav),'rb') as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(48000,2,2)
        duration=f.getnframes()/48000;assert abs(duration-report['frames']/60)<1e-6
        pcm=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('i4');peak=float(np.abs(pcm).max())/32768;assert 0<peak<.99
    result['scenes'][scene]={'bursts':len(data['bursts']),'secondary_spheres':0,'micro_events':report['crackle_events'],'debris_emitted':report['micro_fragments_emitted'],'audio_windows':len(sounds),'distinct_real_transient_excerpts':len({(s['asset'],s['excerpt']['start_sample']) for s in sounds}),'pcm_peak':peak,'duration_seconds':duration,'micro_mothers_denied':report['crackle_mothers_budget_denied']}
(root/'reports'/f'crackle_output_checks_{width}.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result,indent=2),flush=True)
