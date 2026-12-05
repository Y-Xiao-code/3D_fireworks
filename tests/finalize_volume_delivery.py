"""Collect actual render evidence and package current source; no generated/fake screenshots."""
import sys,json,csv,hashlib,zipfile,shutil,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import imageio_ffmpeg
out=Path(r'C:\Users\DELL\Documents\Codex\2026-12-04\e-3d-fireworks\outputs\night_volume');out.mkdir(parents=True,exist_ok=True);baseline=root/'work/night-volume-before'
def read(name):return json.loads((root/'reports'/name).read_text('utf8'))
check=read('volume_delivery_checks.json');assert len(check['exports'])==8 and all(e['decode_ok'] for e in check['exports'])
for path in (root/'captures/night_volume').glob('*.png'):shutil.copy2(path,out/path.name)
for source,target in ((baseline/'captures/night.png','Before_Night.png'),(baseline/'captures/mixed.png','Before_15s.png')):
    if source.exists():shutil.copy2(source,out/target)
for source,target in ((root/'NIGHT_VOLUME.md','NIGHT_VOLUME_REPORT.md'),(root/'README.md','README.md')):shutil.copy2(source,out/target)
for name,time,file in (('Cascade_1080p60',3.7,'cascade_secondary.png'),('Cascade_1080p60',4.6,'cascade_tertiary.png')):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-ss',str(time),'-i',str(out/(name+'.mp4')),'-frames:v','1',str(out/file)],check=True)
after=read('mixed_1920x1080_high_60fps_export_smoke1_events.json');before=read('night_volume_before_events.json')
fields=['id','time','interval','style','scale','palette','duration','expected_burst_time','actual_burst_time','audio_launch_visual','audio_launch_audible']+[f'{key}_{axis}' for key in ('start','center','velocity') for axis in 'xyz']
def launches(data,label):
    selected=[e for e in data['launches'] if e['time']<15];records=[];previous=None
    for e in selected:
        row={k:e[k] for k in ('id','time','style','scale','palette','duration','expected_burst_time')};row['interval']=None if previous is None else e['time']-previous;previous=e['time']
        bursts=[b for b in data['bursts'] if not b['small'] and sum((a-bb)**2 for a,bb in zip(b['center'],e['center']))<1e-5];row['actual_burst_time']=bursts[0]['time'] if bursts else None
        audio=[a for a in data['audio'] if a['category']=='launch' and abs(a['visual_time']-e['time'])<1e-7];row['audio_launch_visual']=audio[0]['visual_time'] if audio else None;row['audio_launch_audible']=audio[0]['audible_time'] if audio else None
        for key in ('start','center','velocity'):
            for axis,v in zip('xyz',e[key]):row[key+'_'+axis]=v
        records.append(row)
    with (out/f'Launches_{label}_15s.csv').open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,fields);w.writeheader();w.writerows(records)
    (out/f'Launches_{label}_15s.json').write_text(json.dumps(records,indent=2),'utf8')
    times=[e['time'] for e in selected];assert len(times)==len(set(times));assert min(b-a for a,b in zip(times,times[1:]))>=.15-1e-8
    return {'first_launch':times[0],'first10':sum(t<10 for t in times),'first15':len(times),'minimum_gap':min(b-a for a,b in zip(times,times[1:])),'maximum_gap':max(b-a for a,b in zip(times,times[1:]))}
launch_summary={'before':launches(before,'Before'),'after':launches(after,'After')};assert launch_summary['after']['first10']==23
(out/'Launch_Comparison.json').write_text(json.dumps(launch_summary,indent=2),'utf8')
metric_fields=['label','average_fps','one_percent_low_fps','cpu_simulation_ms','cpu_frame_submit_ms','gpu_render_ms','smoke_gpu_ms','device_memory_peak_MiB','peak_sampled_particles','peak_smoke_units','launches_first10','launches_first15']
rows=[]
for label,file in (('before_initial','night_volume_before.json'),('before_recheck','night_volume_before_recheck.json'),('after_final15','night_volume_final.json'),('after_full35','night_volume_full35.json'),('after_intermediate','night_volume_after_first.json')):
    values=read(file);rows.append({'label':label,**{k:values.get(k) for k in metric_fields[1:]}})
with (out/'Performance_Comparison.csv').open('w',newline='',encoding='utf-8-sig') as f:w=csv.DictWriter(f,metric_fields);w.writeheader();w.writerows(rows)
source=[root/p for p in ('main.py','config.json','requirements.txt','README.md','NIGHT_VOLUME.md','AUDIO_OPENING.md','run_high.bat','gpu_launcher.c','fireworks_gpu.exe')]
source+=list((root/'fireworks').glob('*.py'))+list((root/'shaders').glob('*'))+list((root/'assets/sky').glob('*'))
test_names=('validate','controls','opening_schedule','opening_actual','incremental','audio_channels','check_resources','check_video','volume_depth','volume_benchmark','volume_benchmark_child','volume_baseline_replay','preserved_fireworks','volume_export_regression','verify_volume_delivery','finalize_volume_delivery')
source += [root/'tests'/(name+'.py') for name in test_names]
library=json.loads((root/'assets/audio/library.json').read_text('utf8'));source+=[root/'assets/audio'/entry['file'] for entry in library['entries']]+[root/'assets/audio/library.json',root/'assets/audio/LICENSES.md']
changes=[]
for file in sorted(set(source)):
    if not file.is_file():continue
    rel=file.relative_to(root).as_posix();old=baseline/rel;raw=file.read_bytes();sha=hashlib.sha256(raw).hexdigest()
    if not old.exists() or old.read_bytes()!=raw:changes.append({'path':rel,'operation':'modified' if old.exists() else 'added','bytes':len(raw),'sha256':sha})
for rel in ('fireworks/heart.py','tests/heart_sky.py','tests/heart_sky_benchmark.py','HEART_SKY.md'):
    assert not (root/rel).exists();changes.append({'path':rel,'operation':'removed_from_active_project'})
(out/'Modified_Files.json').write_text(json.dumps(changes,indent=2),'utf8')
with zipfile.ZipFile(out/'Night_Volume_Source.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for file in sorted(set(source)):
        if file.is_file():z.write(file,file.relative_to(root).as_posix())
with zipfile.ZipFile(out/'Night_Volume_Source.zip') as z:
    assert z.testzip() is None
    for name in z.namelist():
        if name.endswith('.py'):compile(z.read(name),name,'exec')
    assert 'fireworks/heart.py' not in z.namelist()
    for entry in library['entries']:assert hashlib.sha256(z.read('assets/audio/'+entry['file'])).hexdigest()==entry['sha256']
evidence=[]
for pattern in ('night_volume_*.json','volume_*.json','preserved_fireworks.json','determinism.json','opening_schedule_checks.json','*3840x2160*export*.json','*2560x1440*export*.json','mixed_1920x1080_high_60fps_export*.json','cascade_1920x1080_high_60fps_export*.json','relight_1920x1080_high_60fps_export*.json','smoke_1920x1080_high_60fps_export*.json','color_1920x1080_high_60fps_export*.json'):
    evidence+=list((root/'reports').glob(pattern))
with zipfile.ZipFile(out/'Test_Evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in sorted(set(evidence)):z.write(p,'reports/'+p.name)
    for p in out.glob('Launch*.json'):z.write(p,p.name)
    for p in out.glob('*.csv'):z.write(p,p.name)
    z.write(out/'Modified_Files.json','Modified_Files.json')
with zipfile.ZipFile(out/'Test_Evidence.zip') as z:assert z.testzip() is None
manifest={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in out.iterdir() if p.is_file() and p.name!='Delivery_Manifest.json'}
(out/'Delivery_Manifest.json').write_text(json.dumps(manifest,indent=2),'utf8');print('PASS packaged',len(source),'source/resource paths;',len(manifest),'deliverables; source syntax, ZIP CRC and 11 audio hashes checked',flush=True)
