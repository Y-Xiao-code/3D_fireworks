"""Integration checks: actual GPU physics at three presentation rates."""
import subprocess,re,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];hashes=[]
for fps in (60,120,144):
    p=subprocess.run([str(root/'fireworks_gpu.exe'),'--scenario','single','--quality','low','--width','960','--height','540','--fixed','--seconds','4','--fps',str(fps),'--state'],cwd=root,text=True,capture_output=True,check=True)
    value=re.search(r'STATE_SHA256 (\w+)',p.stdout).group(1);hashes.append(value);print(fps,value,flush=True)
assert len(set(hashes))==1,'GPU states differ by presentation rate'
print('PASS: 60/120/144 Hz presentation yields identical GPU particle/history state.')
(root/'reports/determinism.json').write_text(json.dumps({'fps':[60,120,144],'sha256':hashes,'equal':True},indent=2),'utf8')
