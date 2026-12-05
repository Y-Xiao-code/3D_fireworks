"""Measure actual GPU cohorts before/after, including overlapping debris banks."""
import os,sys,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];label=sys.argv[1] if len(sys.argv)>1 else 'after';source=root/'work/sky-detail-before' if label=='before' else root
sys.path[:0]=[str(source),str(root/'vendor')];os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pygame,moderngl
from pyrr import Matrix44
from fireworks.engine import ParticleEngine
pygame.init();pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,4);pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.set_mode((320,180),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN);ctx=moderngl.create_context(require=430)
cfg=json.loads((source/'config.json').read_text('utf8'));cfg.update(crackle_group_budget=128,crackle_parent_fraction=.55)
vp=np.asarray(Matrix44.perspective_projection(48,1920/1080,.1,250,dtype='f4')*Matrix44.look_at((0,12,65),(0,22,0),(0,1,0),dtype='f4'))
def project(p):
    c=np.column_stack((p,np.ones(len(p))))@vp;return c[:,:2]/c[:,3,None]*np.array((960,540))
def run(detail):
    engine=ParticleEngine(ctx,'low',2027,cfg);engine.micro_detail=detail;stride=getattr(engine,'micro_stride',25);inherit=cfg.get('crackle_velocity_inheritance',.18)
    rng=np.random.default_rng(44);n=96;direction=rng.normal(size=(n,3));direction/=np.linalg.norm(direction,axis=1)[:,None];life=rng.uniform(2.8,4.2,n).astype('f4')
    engine.emit((0,28,0),(direction*6).astype('f4'),np.tile((4.,1.,2.),(n,1)),life,.07,.22,10)
    meta=np.frombuffer(engine.crack_meta.read(size=n*16),'f4').reshape(n,4);parents={int(m[2]):i for i,m in enumerate(meta) if m[1]>0}
    assert .35*n<=len(parents)<=.65*n
    reference=np.zeros((engine.micro_capacity,3),'f8');vel=np.zeros_like(reference);drag=np.zeros(engine.micro_capacity);previous=None
    bursts=[];max_world=0.;max_pixels=0.;peak=0
    for tick in range(1,661):
        engine.step();q=np.frombuffer(engine.micro.read(),'f4').reshape(-1,16).copy();mother=np.frombuffer(engine.state.read(size=n*64),'f4').reshape(n,16)
        born=(q[:,15]==tick)&(q[:,7]>0);alive=(q[:,3]<q[:,7])&(q[:,7]>0);peak=max(peak,int(alive.sum()))
        if previous is not None:
            assert not np.any(born&(previous[:,3]+1/120<previous[:,7]-1e-5)&(previous[:,7]>0)),'live cohort overwritten'
        continuing=alive&~born;vel[continuing,1]-=4.7*cfg['gravity_multiplier']/120;vel[continuing]*=np.exp(-drag[continuing,None]/120);reference[continuing]+=vel[continuing]/120
        for index in np.flatnonzero(born&(q[:,14]==11)):
            group=int(index//stride);m=mother[parents[group]];assert np.array_equal(q[index,:3],m[:3])
            ids=np.arange(index+1,index+stride);ids=ids[born[ids]&(q[ids,14]==12)];children=q[ids];assert np.array_equal(children[:,:3],np.tile(m[:3],(len(ids),1)))
            local=children[:,4:7]-m[4:7]*inherit;radius=np.linalg.norm(local,axis=1)*(1-np.exp(-children[:,11]*children[:,7]))/children[:,11]
            reference[ids]=children[:,:3];vel[ids]=m[4:7]*inherit;drag[ids]=children[:,11]
            bursts.append({'tick':tick,'group':group,'position':m[:3].tolist(),'fragments':len(ids),'radius':radius.tolist(),'flash_life':float(q[index,7]),'flash_peak_ratio':float(q[index,8:11].max()/m[8:11].max()),'debris_min_life':float(children[:,7].min()),'debris_max_life':float(children[:,7].max())})
        debris=alive&(q[:,14]==12);assert np.all(np.isin(q[alive,14],(11,12)))
        if debris.any():
            max_world=max(max_world,float(np.linalg.norm(q[debris,:3]-reference[debris],axis=1).max()));max_pixels=max(max_pixels,float(np.linalg.norm(project(q[debris,:3])-project(reference[debris]),axis=1).max()))
        previous=q
    assert not alive.any();events=engine.collect_crack_events();assert int(events[:,0].sum())==len(bursts)
    counts={}
    for b in bursts:counts[b['group']]=counts.get(b['group'],0)+1
    assert max(counts.values())<=3 and len({b['tick'] for b in bursts})>40
    result={'bursts':bursts,'events':len(bursts),'fragments':sum(b['fragments'] for b in bursts),'peak_alive':peak,'max_gpu_local_radius_world':max_world,'max_gpu_projected_radius_1080p':max_pixels,'mother_sha256':hashlib.sha256(mother.tobytes()).hexdigest(),'stride':stride,'armed':len(parents)};engine.release();return result
normal=run(1.)
result={'gpu':ctx.info['GL_RENDERER'],'normal':normal}
if label!='before':
    reduced=run(.5);assert [(b['tick'],b['group'],b['position']) for b in normal['bursts']]==[(b['tick'],b['group'],b['position']) for b in reduced['bursts']]
    assert normal['mother_sha256']==reduced['mother_sha256'] and normal['fragments']>reduced['fragments']
    for a,b in zip(normal['bursts'],reduced['bursts']):assert np.allclose(a['radius'][:b['fragments']],b['radius'])
    assert all(16<=b['fragments']<=64 and .04<=b['flash_life']<=.1201 and .1799<=b['debris_min_life']<=b['debris_max_life']<=.5501 and 1.9<=b['flash_peak_ratio']<=4.01 for b in normal['bursts'])
    result['reduced']={k:v for k,v in reduced.items() if k!='bursts'}
    limited=ParticleEngine(ctx,'low',2027,{**cfg,'crackle_group_budget':32,'crackle_parent_fraction':1.});limited.emit((0,28,0),np.zeros((128,3),'f4'),np.ones((128,3),'f4'),np.ones(128,'f4'),.07,.2,10)
    assert limited.armed_total==32 and limited.crack_denied==96 and limited.micro_capacity==32*129
    for _ in range(220):limited.step()
    assert not (limited.crack_expiry>limited.tick/120).any();limited.emit((0,28,0),np.zeros((32,3),'f4'),np.ones((32,3),'f4'),np.ones(32,'f4'),.07,.2,10);assert limited.armed_total==64;limited.release()
    old=json.loads((root/'reports/detail_micro_before.json').read_text())['normal'];ratios=[]
    assert old['mother_sha256']==normal['mother_sha256']
    for a,b in zip(old['bursts'],normal['bursts']):
        assert (a['tick'],a['group'],a['position'])==(b['tick'],b['group'],b['position']);n=min(len(a['radius']),len(b['radius']));ratios.extend((np.array(b['radius'][:n])/a['radius'][:n]).tolist())
    result['paired_radius_multiplier_percentiles']=np.percentile(ratios,[0,50,90,100]).tolist()
    result['no_overwritten_live_cohorts']=True;result['reduced_detail_preserves_radii_and_all_flashes']=True
(root/'reports'/f'detail_micro_{label}.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps({k:v for k,v in normal.items() if k!='bursts'}),flush=True);pygame.quit()
