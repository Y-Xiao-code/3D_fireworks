import sys,subprocess,time,json,ctypes
from pathlib import Path
from nvml_monitor import GpuMonitor
try:monitor=GpuMonitor()
except (OSError,RuntimeError):monitor=None
root=Path(__file__).resolve().parents[1];label=sys.argv[1];samples=[];memory=[]
class MemoryStatus(ctypes.Structure):
    _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(key,ctypes.c_ulonglong) for key in ('physical_total','physical_available','commit_limit','commit_available','virtual_total','virtual_available','extended')]
with (root/'work'/('night_volume_'+label+'.log')).open('w',encoding='utf8') as log:
    script='tests/volume_baseline_replay.py' if label in ('before_recheck','crackle_before_replay','detail_before') else 'tests/volume_benchmark_child.py'
    p=subprocess.Popen([str(root/'fireworks_gpu.exe'),'--script',script,label]+sys.argv[2:],cwd=root,stdout=log,stderr=subprocess.STDOUT)
    while p.poll() is None:
        status=MemoryStatus();status.length=ctypes.sizeof(status);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status));memory.append([status.physical_available/1048576,status.commit_available/1048576])
        try:
            if monitor is not None:samples.append(monitor.sample())
        except (OSError,RuntimeError):pass
        time.sleep(.75)
if p.returncode:raise RuntimeError('Check work/night_volume_'+label+'.log')
path=root/'reports'/('night_volume_'+label+'.json');report=json.loads(path.read_text('utf8'));report['device_memory_peak_MiB']=max(s[0] for s in samples) if samples else None;report['device_memory_samples']=samples;report['system_physical_available_min_MiB']=min(s[0] for s in memory);report['system_commit_available_min_MiB']=min(s[1] for s in memory);path.write_text(json.dumps(report,indent=2),'utf8');print(json.dumps({k:v for k,v in report.items() if k not in ('device_memory_samples','slowest_frame_intervals')},indent=2),flush=True)
