import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import main
from fireworks.gpu_timer import GpuTimer
label=sys.argv[1];duration=sys.argv[2] if len(sys.argv)>2 else '15';width=int(sys.argv[3]) if len(sys.argv)>3 else 1920;height=width*9//16;sys.argv=['main.py','--scenario','mixed','--seconds',duration,'--fps','60','--width',str(width),'--height',str(height)]
app=main.App(main.parse());timer=GpuTimer();vao=app.renderer.smokevao
class TimedVolume:
    def render(self,*args,**kwargs):
        timer.begin();vao.render(*args,**kwargs);timer.end()
app.renderer.smokevao=TimedVolume();app.run()
path=root/f'reports/mixed_{width}x{height}_high_60fps_realtime_smoke1.json';report=json.loads(path.read_text('utf8'));report['smoke_full_pass_gpu_ms']=report.get('smoke_gpu_ms');report['smoke_gpu_ms']=sum(timer.samples[20:])/max(1,len(timer.samples[20:]));report['smoke_gpu_p95_ms']=sorted(timer.samples)[int(len(timer.samples)*.95)] if timer.samples else None
(root/'reports'/('night_volume_'+label+'.json')).write_text(json.dumps(report,indent=2),'utf8')
(root/'reports'/('night_volume_'+label+'_events.json')).write_bytes(path.with_name(path.stem+'_events.json').read_bytes())
print('Smoke GPU ms',report['smoke_gpu_ms'],flush=True)
