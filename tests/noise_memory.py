"""Compare old/new bytes and NumPy allocation peaks; exercise real cache failures."""
import sys,tracemalloc,json,hashlib,importlib.util,time
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')]
import numpy as np
from fireworks.volume_noise import make_noise
spec=importlib.util.spec_from_file_location('old_volume_noise',root/'work/noise-memory-before/volume_noise.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
def measure(function):
    tracemalloc.start();begin=time.perf_counter();result=function();peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop();return result,peak,time.perf_counter()-begin
reference,old_peak,old_time=measure(lambda:old.make_noise())
result,new_peak,new_time=measure(lambda:make_noise(use_cache=False));assert np.array_equal(reference,result)
assert result.shape==(64,64,64,4) and result.dtype==np.uint8 and result.flags.c_contiguous
assert new_peak<8*1024*1024 and new_peak<old_peak/4,(new_peak,old_peak)
for size,seed in ((16,19),(32,2027)):
    assert np.array_equal(old.make_noise(size,seed),make_noise(size,seed,use_cache=False))
cache=root/'work/noise-cache-test';cache.mkdir(exist_ok=True)
generated=make_noise(cache_dir=cache);cached,cache_peak,cache_time=measure(lambda:make_noise(cache_dir=cache));assert np.array_equal(result,generated) and np.array_equal(result,cached);del generated,cached
path=cache/'volume_noise_v1_64_411.npy';path.write_bytes(b'broken cache')
assert np.array_equal(make_noise(cache_dir=cache),result)
np.save(path,np.zeros((64,64,64,2),dtype='u2'),allow_pickle=False)
assert np.array_equal(make_noise(cache_dir=cache),result)
# A path that is a file exercises the unwritable-cache fallback without changing ACLs.
blocked=cache/'not_a_directory';blocked.write_bytes(b'x');assert np.array_equal(make_noise(cache_dir=blocked),result)
production=make_noise();assert np.array_equal(production,result)
report={'original_peak_MiB':old_peak/1048576,'slab_peak_MiB':new_peak/1048576,'cache_peak_MiB':cache_peak/1048576,'original_seconds':old_time,'slab_seconds':new_time,'cache_seconds':cache_time,'texture_sha256':hashlib.sha256(result.tobytes()).hexdigest(),'byte_identical_to_original':True,'alternate_seeds_and_sizes':True,'corrupt_cache_regenerated':True,'unwritable_cache_no_crash':True,'production_cache_written':True}
(root/'reports/noise_memory_checks.json').write_text(json.dumps(report,indent=2),'utf8');print('PASS',json.dumps(report,indent=2),flush=True)
