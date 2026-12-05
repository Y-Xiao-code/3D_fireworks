"""Capture the pre-change actual opening, not just its cue templates."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
if 'flight_duration_range' in json.loads((root/'config.json').read_text('utf8')):raise SystemExit('Baseline collector is for the pre-change version only; stored before records are preserved.')
import main
sys.argv=['main.py','--scenario','mixed','--seconds','15','--fps','60'];app=main.App(main.parse());records=[];original=app.launch
def launch(cue):
    records.append({'time':app.time,'planned_time':cue.time,'style':cue.style,'start':[cue.center[0]*.85,-13.,cue.center[2]],'center':list(cue.center),'duration':2.})
    return original(cue)
app.launch=launch;app.run()
(root/'work/audio-opening-backup/actual_launches_before.json').write_text(json.dumps(records,indent=2),'utf8')
source=root/'reports/mixed_1920x1080_high_60fps_realtime_smoke1.json'
(root/'work/audio-opening-backup/performance_before.json').write_bytes(source.read_bytes())
print('Before actual launch times:',[round(r['time'],4) for r in records],flush=True)
