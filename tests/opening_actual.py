"""Inspect actual program logs, clean allowlist and exported 15 second soundtrack."""
import sys,json,wave,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
events=json.loads((root/'reports/mixed_1920x1080_high_60fps_export_smoke1_events.json').read_text('utf8'));launch=events['launches'];t=np.array([e['time'] for e in launch])
assert .1<=t[0]<=.3;assert len(t[t<10])>=16;assert np.min(np.diff(t))>=.15-1e-7
cfg=json.loads((root/'config.json').read_text('utf8'));speed=cfg['launch_speed_multiplier']
assert np.std(np.diff(t[t<10]))>.08;assert all(.8/speed<=e['duration']<=1.8/speed for e in launch)
assert len(set(t))==len(t);assert 'crackling' in set(e['style'] for e in launch if e['time']<10)
assert all(e['style'] in ('sphere','chrysanthemum','layered','multicolor','strobe','crackling') for e in launch)
library=json.loads((root/'assets/audio/library.json').read_text('utf8'));approved={e['file'] for e in library['entries']}
assert all('field_' not in e['file'] for e in library['entries'])
for e in library['entries']:
    p=root/'assets/audio'/e['file'];assert hashlib.sha256(p.read_bytes()).hexdigest()==e['sha256']
    with wave.open(str(p),'rb') as f:assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(48000,2,2)
for event in events['audio']:assert event['asset'] in approved and event['library_version']==2
for cue in launch:
    audio=[e for e in events['audio'] if e['category']=='launch' and abs(e['visual_time']-cue['time'])<1e-7];assert len(audio)==1
    delay=np.linalg.norm(np.array(cue['start'])-np.array((0,12,65)))/343
    assert abs(audio[0]['audible_time']-audio[0]['visual_time']-delay)<1e-6
    if cue['expected_burst_time']<14.98:
        assert any(np.linalg.norm(np.array(b['center'])-cue['center'])<1e-3 and abs(b['time']-cue['expected_burst_time'])<=1/120+1e-6 for b in events['bursts'])
with wave.open(str(root/'work/exports/Crackling_Show_1080p60.wav'),'rb') as f:
    a=np.frombuffer(f.readframes(f.getnframes()),'<i2');peak=float(np.max(np.abs(a.astype('i4'))))/32768;assert 0<peak<.99
print('PASS actual launches:',len(t[t<10]),'in first 10 seconds;',len(t[t<15]),'in 15;',len(t),'total; gaps',round(float(np.diff(t).min()),4),round(float(np.diff(t).max()),4),'PCM peak',peak)
print('PASS actual audio/visual event times, propagation delays, non-silent/no-clipping export; only hashed curated resources used')
