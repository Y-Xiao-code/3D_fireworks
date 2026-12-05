"""Seeded, periodic 3D density primitives baked once; no per-frame noise uploads."""
import numpy as np
def make_noise(size=64,seed=411):
    rng=np.random.default_rng(seed);grid=np.moveaxis(np.indices((size,size,size),dtype='f4'),0,-1)
    def value(cells):
        p=grid*(cells/size);i=np.floor(p).astype('i4');f=p-i;f=f*f*(3-2*f);lattice=rng.random((cells,cells,cells),dtype='f4');out=np.zeros((size,)*3,'f4')
        for x in (0,1):
            for y in (0,1):
                for z in (0,1):out+=lattice[(i[...,0]+x)%cells,(i[...,1]+y)%cells,(i[...,2]+z)%cells]*((f[...,0] if x else 1-f[...,0])*(f[...,1] if y else 1-f[...,1])*(f[...,2] if z else 1-f[...,2]))
        return out
    low=value(4);mid=value(8);high=value(16);fine=value(32)
    cells=8;p=grid*cells/size;i=np.floor(p).astype('i4');feature=rng.uniform(.15,.85,(cells,cells,cells,3)).astype('f4');distance=np.full((size,)*3,10.,'f4')
    for x in (-1,0,1):
        for y in (-1,0,1):
            for z in (-1,0,1):
                j=i+(x,y,z);delta=j+feature[j[...,0]%cells,j[...,1]%cells,j[...,2]%cells]-p;distance=np.minimum(distance,np.sum(delta*delta,axis=-1))
    worley=1-np.clip(np.sqrt(distance)/1.15,0,1)
    data=np.stack((low*.45+mid*.3+high*.17+fine*.08,low,worley,high),axis=-1)
    return np.ascontiguousarray(np.clip(data*255,0,255),dtype='u1')
