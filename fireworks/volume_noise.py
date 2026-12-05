"""Original periodic noise, computed in small slabs and cached as final RGBA8.

Interpolation preserves the old arithmetic/seed, including its small float64
intermediates, without allocating any full-volume coordinate or float64 arrays.
"""
from pathlib import Path
import uuid
import numpy as np

def make_noise(size=64,seed=411,*,use_cache=True,cache_dir=None):
    size=int(size)
    if not 1<=size<=128:raise ValueError('Noise size must be between 1 and 128')
    directory=Path(cache_dir) if cache_dir is not None else Path(__file__).resolve().parents[1]/'assets/generated'
    cache=directory/f'volume_noise_v1_{size}_{int(seed)}.npy'
    shape=(size,size,size,4)
    if use_cache and cache.is_file():
        mapped=None
        try:
            # Validate without trusting a potentially huge shape in a cache header.
            if cache.stat().st_size!=size**3*4+128:raise ValueError('Unexpected noise cache size')
            mapped=np.load(cache,mmap_mode='r',allow_pickle=False)
            if mapped.shape!=shape or mapped.dtype!=np.uint8:raise ValueError('Invalid noise cache format')
            # Read-only mapping is passed directly to GL's buffer interface: no
            # additional 1 MiB heap copy and no tobytes() copy during startup.
            return mapped
        except (OSError,ValueError,EOFError):
            if mapped is not None:mapped._mmap.close()
    rng=np.random.default_rng(seed)
    lattices=[rng.random((cells,)*3,dtype='f4') for cells in (4,8,16,32)]
    feature=rng.uniform(.15,.85,(8,8,8,3)).astype('f4')
    result=np.empty(shape,dtype='u1')
    for start in range(size):
        grid=np.moveaxis(np.indices((1,size,size),dtype='f4'),0,-1);grid[...,0]+=start
        def value(cells,lattice):
            p=grid*(cells/size);i=np.floor(p).astype('i4');f=p-i;f=f*f*(3-2*f);out=np.zeros((1,size,size),'f4')
            for x in (0,1):
                for y in (0,1):
                    for z in (0,1):out+=lattice[(i[...,0]+x)%cells,(i[...,1]+y)%cells,(i[...,2]+z)%cells]*((f[...,0] if x else 1-f[...,0])*(f[...,1] if y else 1-f[...,1])*(f[...,2] if z else 1-f[...,2]))
            return out
        low,mid,high,fine=[value(cells,lattice) for cells,lattice in zip((4,8,16,32),lattices)]
        p=grid*8/size;i=np.floor(p).astype('i4');distance=np.full((1,size,size),10.,'f4')
        for x in (-1,0,1):
            for y in (-1,0,1):
                for z in (-1,0,1):
                    j=i+(x,y,z);delta=j+feature[j[...,0]%8,j[...,1]%8,j[...,2]%8]-p
                    distance=np.minimum(distance,np.sum(delta*delta,axis=-1))
        worley=1-np.clip(np.sqrt(distance)/1.15,0,1)
        data=np.stack((low*.45+mid*.3+high*.17+fine*.08,low,worley,high),axis=-1)
        result[start:start+1]=np.clip(data*255,0,255).astype('u1')
    if use_cache:
        temporary=None
        try:
            directory.mkdir(parents=True,exist_ok=True)
            temporary=directory/(cache.name+'.'+uuid.uuid4().hex+'.tmp')
            with temporary.open('wb') as stream:np.save(stream,result,allow_pickle=False)
            temporary.replace(cache)
        except OSError:
            # A read-only project must still start using the already computed data.
            pass
        finally:
            if temporary is not None:
                try:temporary.unlink(missing_ok=True)
                except OSError:pass
    return result
