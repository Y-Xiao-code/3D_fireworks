"""Sequential on/off test; NVIDIA VRAM is sampled separately from GL-owned bytes."""
import subprocess,time,json,sys
from pathlib import Path
root=Path(__file__).resolve().parents[1];summary=[]
if '--only-on' in sys.argv:summary=[x for x in json.loads((root/'reports/smoke_comparison.json').read_text('utf8')) if not x['smoke']]
for enabled in ((True,) if '--only-on' in sys.argv else (False,True)):
    cmd=[str(root/'fireworks_gpu.exe'),'--scenario','mixed','--seconds','35','--fps','60']+([] if enabled else ['--no-smoke'])
    samples=[];log=root/'reports'/('benchmark_smoke_'+str(int(enabled))+'.log')
    with log.open('w',encoding='utf8') as f:
        p=subprocess.Popen(cmd,cwd=root,stdout=f,stderr=subprocess.STDOUT)
        while p.poll() is None:
            r=subprocess.run(['nvidia-smi','--query-gpu=memory.used,utilization.gpu','--format=csv,noheader,nounits'],capture_output=True,text=True)
            try:samples.append([float(x.strip()) for x in r.stdout.strip().split(',')])
            except ValueError:pass
            time.sleep(.75)
    if p.returncode:raise RuntimeError(log.read_text('utf8'))
    result=json.loads((root/'reports'/f'mixed_1920x1080_high_60fps_realtime_smoke{int(enabled)}.json').read_text('utf8'))
    summary.append({'smoke':enabled,'vram_device_peak_MiB':max((x[0] for x in samples),default=None),'vram_device_samples':samples,'report':result})
    print('finished smoke',enabled,'GPU ms',result['gpu_render_ms'],'VRAM device peak',summary[-1]['vram_device_peak_MiB'],flush=True)
(root/'reports/smoke_comparison.json').write_text(json.dumps(summary,indent=2),'utf8')
