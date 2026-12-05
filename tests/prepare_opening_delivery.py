import sys,json,csv,subprocess
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'vendor'));import imageio_ffmpeg,numpy as np
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
before=json.loads((root/'work/audio-opening-backup/actual_launches_before.json').read_text('utf8'))
after=json.loads((root/'reports/opening_events_after_realtime.json').read_text('utf8'))
for label,items in (('Before',before),('After',after['launches'])):
    (out/('Launches_'+label+'.json')).write_text(json.dumps(items,indent=2),'utf8')
    with (out/('Launches_'+label+'.csv')).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['id','launch_seconds','gap_seconds','type','flight_seconds','expected_burst_seconds','start_xyz','target_xyz','initial_velocity_xyz','palette'])
        previous=None
        for i,item in enumerate(items):
            writer.writerow([item.get('id',i+1),round(item['time'],6),'' if previous is None else round(item['time']-previous,6),item['style'],item.get('duration'),item.get('expected_burst_time'),item.get('start'),item['center'],item.get('velocity'),item.get('palette')]);previous=item['time']
for name,time in (('Opening_Frame_04s.png',4.5),('Opening_Frame_08s.png',8.)):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-y','-ss',str(time),'-i',str(out/'Opening_15s_1080p60.mp4'),'-frames:v','1',str(out/name)],check=True)
opening=np.array([e['time'] for e in after['launches'] if e['time']<10])
print('ACTUAL opening times',np.round(opening,4).tolist());print('opening gaps min/max/std',np.diff(opening).min(),np.diff(opening).max(),np.diff(opening).std());print('deferrals',after['launch_deferrals'])
