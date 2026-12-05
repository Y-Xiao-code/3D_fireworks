"""Actual new export PCM and timelines, including original recording provenance."""
import sys,json,wave,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')];import numpy as np
library=json.loads((root/'assets/audio/library.json').read_text('utf8'));approved={v['file']:v for v in library['entries']}
for path,item in approved.items():assert hashlib.sha256((root/'assets/audio'/path).read_bytes()).hexdigest()==item['sha256']
result={}
for scene,name,seconds in (('crackle','After_Crackle_1080p60',8),('night','After_Night_1080p60',15),('mixed','After_Show_1080p60',35)):
    stem=f'{scene}_1920x1080_high_60fps_export_smoke1';events=json.loads((root/'reports'/(stem+'_events.json')).read_text('utf8'));report=json.loads((root/'reports'/(stem+'.json')).read_text('utf8'));assert report['frames']==seconds*60 and not events['secondary']
    sounds=[v for v in events['audio'] if v['category']=='crackle_micro'];assert len(sounds)==len(events['crackling'])
    assert sum(v['events'] for v in events['crackling'])==report['crackle_events'] and sum(v['debris'] for v in events['crackling'])==report['micro_fragments_emitted']
    for visual,sound in zip(events['crackling'],sounds):
        assert abs(visual['time']-sound['visual_time'])<1e-7 and np.allclose(visual['center'],sound['center'])
        distance=np.linalg.norm(np.array(sound['center'])-(0,12,65));assert abs(sound['audible_time']-sound['visual_time']-distance/343)<1e-7
        assert approved[sound['asset']]['category']=='crackle' and sound['excerpt']['asset']==sound['asset'] and sound['excerpt']['frames']==8640
    assert all(v['asset'] in approved and v['library_version']==2 for v in events['audio'])
    assert all(not v['small'] for v in events['bursts'])
    with wave.open(str(root/'work/exports'/(name+'.wav')),'rb') as f:
        assert (f.getframerate(),f.getnchannels(),f.getsampwidth(),f.getnframes())==(48000,2,2,seconds*48000)
        pcm=np.frombuffer(f.readframes(f.getnframes()),'<i2').astype('i4');peak=float(np.abs(pcm).max())/32768
        assert peak<.99 and (peak==0 if scene=='night' else peak>0)
    result[scene]={'frames':report['frames'],'duration_seconds':seconds,'root_bursts':len(events['bursts']),'micro_events':report['crackle_events'],'fragments':report['micro_fragments_emitted'],'audio_windows':len(sounds),'pcm_peak':peak,'old_child_spheres':0,'mother_budget_denied':report['crackle_mothers_budget_denied']}
(root/'reports/detail_output_checks.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result,indent=2),flush=True)
