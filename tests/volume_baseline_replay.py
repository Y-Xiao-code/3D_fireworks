"""Replay the unmodified saved source, with read-only timing wrappers for a fair recheck."""
import sys,json,time,importlib.util
from pathlib import Path
root=Path(__file__).resolve().parents[1];label=sys.argv[1];baseline=root/('work/sky-detail-before' if label=='detail_before' else 'work/crackle-before' if label=='crackle_before_replay' else 'work/night-volume-before')
sys.path[:0]=[str(baseline),str(root/'vendor')]
import main
import fireworks.audio
import fireworks.night_sky
fireworks.audio.ROOT=root  # Same unchanged, curated audio assets as the initial baseline.
fireworks.night_sky.ROOT=root
spec=importlib.util.spec_from_file_location('timestamp_helper',root/'fireworks/gpu_timer.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
duration=sys.argv[2] if len(sys.argv)>2 else '15';width=int(sys.argv[3]) if len(sys.argv)>3 else 1920;height=width*9//16
sys.argv=['main.py','--scenario','mixed','--seconds',duration,'--fps','60','--width',str(width),'--height',str(height)];app=main.App(main.parse());timer=helper.GpuTimer();vao=app.renderer.smokevao
class TimedVolume:
    def render(self,*args,**kwargs):timer.begin();vao.render(*args,**kwargs);timer.end()
app.renderer.smokevao=TimedVolume();render=app.renderer.render;render_cpu=[]
def timed_render(*args,**kwargs):
    begin=time.perf_counter();render(*args,**kwargs);render_cpu.append((time.perf_counter()-begin)*1000)
app.renderer.render=timed_render;app.run()
path=baseline/f'reports/mixed_{width}x{height}_high_60fps_realtime_smoke1.json';report=json.loads(path.read_text('utf8'))
import numpy as np
report['cpu_frame_submit_ms']=float(np.mean([row[1]+render_cpu[i] for i,row in enumerate(app.metrics) if i>=20]));report['smoke_gpu_ms']=float(np.mean(timer.samples[20:]));report['source']='unmodified saved pre-upgrade source with timing wrappers'
(root/'reports'/('night_volume_'+label+'.json')).write_text(json.dumps(report,indent=2),'utf8');(root/'reports'/('night_volume_'+label+'_events.json')).write_bytes(path.with_name(path.stem+'_events.json').read_bytes())
