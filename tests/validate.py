"""Integration checks: actual GPU physics at three presentation rates."""
import subprocess,re,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];hashes=[];micro_hashes=[]
for fps in (60,120,144):
    p=subprocess.run([str(root/'fireworks_gpu.exe'),'--scenario','crackle','--quality','low','--width','960','--height','540','--fixed','--seconds','6','--fps',str(fps),'--state'],cwd=root,text=True,capture_output=True,check=True)
    value=re.search(r'STATE_SHA256 (\w+)',p.stdout).group(1);hashes.append(value);print(fps,value,flush=True)
    micro_hashes.append(re.search(r'MICRO_STATE_SHA256 (\w+)',p.stdout).group(1))
assert len(set(hashes))==1,'GPU states differ by presentation rate'
assert len(set(micro_hashes))==1,'GPU micro states differ by presentation rate'
print('PASS: 60/120/144 Hz presentation yields identical GPU particle/history state.')
(root/'reports/determinism.json').write_text(json.dumps({'fps':[60,120,144],'sha256':hashes,'micro_sha256':micro_hashes,'scenario':'crackle','equal':True},indent=2),'utf8')
