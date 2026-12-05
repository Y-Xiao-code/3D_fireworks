"""Final-display glow, real cloud transmission and >=60 s of independent star motion."""
import sys,time,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import main,numpy as np,pygame,moderngl
seconds=float(sys.argv[1]) if len(sys.argv)>1 else 60.
sys.argv=['main.py','--scenario','night','--fixed'];app=main.App(main.parse());r=app.renderer;c=app.ctx;s=r.night_sky
out=root/'captures/detail_sky';out.mkdir(parents=True,exist_ok=True)
def frame(t=0):
    r.render([],t);return np.frombuffer(r.pixels(),'u1').reshape(app.h,app.w,3).copy()
def cache(glow):
    s.fbo.use();c.viewport=(0,0,app.w,app.h);c.disable(moderngl.BLEND);s.moon.use(0);s.bgvao.render(vertices=3)
    if glow:c.enable(moderngl.BLEND);c.blend_func=(moderngl.ONE,moderngl.ONE);s.glow_vao.render(vertices=3)
    c.disable(moderngl.BLEND)
original_hash=hashlib.sha256(s.buffer.read()+s.animation_buffer.read()).hexdigest()
r.cfg['cloud_enabled']=False;cache(False);off=frame();r.capture(out/'moon_glow_off.png');cache(True);on=frame();r.capture(out/'moon_glow_on.png')
y,x=np.ogrid[:app.h,:app.w];mx=app.cfg['moon_position'][0]*app.w;my=(1-app.cfg['moon_position'][1])*app.h;radius=app.cfg['moon_size_ratio']*app.h*.5;rr=np.sqrt((x-mx)**2+(y-my)**2)/radius
delta=on.astype('f4')-off.astype('f4');annulus=(rr>1.15)&(rr<1.7);gain=float(np.median(delta[annulus]));assert gain>=5,gain
assert np.array_equal(on[rr<.95],off[rr<.95]),'moon disk changed'
r.cfg['cloud_enabled']=True;cloud_on=frame();r.capture(out/'night_clouds_0s.png');assert np.max(np.abs(cloud_on[rr<2.8].astype('i2')-on[rr<2.8]))<=1
# Force one test star into the densest real background cloud, then restore its VBO.
alpha=np.frombuffer(r.clouds.texture.read(),'f2').reshape(r.clouds.texture.height,r.clouds.texture.width,4)[:,:,3].copy();cy,cx=np.unravel_index(np.argmax(alpha),alpha.shape);forced=s.stars[0].copy();forced[:2]=((cx+.5)/alpha.shape[1],(cy+.5)/alpha.shape[0]);forced[2]=3.;forced[3:]=1.2;s.buffer.write(forced.tobytes(),offset=0)
r.cfg['cloud_enabled']=False;a=frame();r.cfg['cloud_enabled']=True;b=frame();px,py=(forced[:2]*[app.w,app.h]).astype(int)
patch=(slice(py-4,py+5),slice(px-4,px+5));contrast=lambda image:float(image[patch].max()-np.median(image[patch]));star_ratio=contrast(b)/contrast(a);assert star_ratio<.75,star_ratio
s.buffer.write(s.stars[0].tobytes(),offset=0)
ch,cw=alpha.shape;yy,xx=np.ogrid[:ch,:cw];cr=np.sqrt(((xx+.5)/cw*app.w-mx)**2+((yy+.5)/ch*app.h-my)**2)/radius;guard=cr<2.8
samples=[];cloud_samples=[];start=time.perf_counter();clock=pygame.time.Clock();last_sample=-1.;last_shot=-100.
while True:
    t=min(seconds,time.perf_counter()-start);r.render([],t);pygame.display.flip()
    if t-last_sample>=.095 or t>=seconds:
        last_sample=t;pixels=np.frombuffer(r.pixels(),'u1').reshape(app.h,app.w,3);alpha=np.frombuffer(r.clouds.texture.read(),'f2').reshape(ch,cw,4)[:,:,3]
        assert float(alpha[guard].max())<.001
        values=[];trans=[]
        for star in s.stars:
            sx,sy=star[:2];px,py=int(sx*app.w),int(sy*app.h);p=pixels[py-4:py+5,px-4:px+5];values.append(float(p.max()-np.median(p)));trans.append(float(alpha[min(ch-1,int(sy*ch)),min(cw-1,int(sx*cw))]))
        samples.append([t,values,trans]);cloud_samples.append({'time':t,'guard_alpha_max':float(alpha[guard].max()),'outside_alpha_max':float(alpha[~guard].max()),'coverage':float((alpha>.01).mean())})
    if t-last_shot>=15-1e-3 or t>=seconds:last_shot=t;r.capture(out/f'night_{int(round(t)):02d}s.png')
    if t>=seconds:break
    pygame.event.pump();clock.tick(60)
assert hashlib.sha256(s.buffer.read()+s.animation_buffer.read()).hexdigest()==original_hash,'static star data moved'
brightness=np.array([v[1] for v in samples]);obscured=np.array([v[2] for v in samples]);eligible=(obscured.max(axis=0)<.01)&(np.linalg.norm(s.stars[:,:2]*[app.w,app.h]-[mx,my],axis=1)>radius*4)
spans=(brightness.max(axis=0)-brightness.min(axis=0))/np.maximum(1,brightness.mean(axis=0));ordinary=(s.animation[:,0]<.75)&(s.animation[:,5]<.5)&eligible;assert ordinary.sum()>5 and np.median(spans[ordinary])>.25
correlation=np.corrcoef(brightness[:,eligible].T);np.fill_diagonal(correlation,0);mean_correlation=float(np.abs(correlation).mean());assert mean_correlation<.4
result={'resolution':[app.w,app.h],'wall_seconds':time.perf_counter()-start,'sampled_seconds':samples[-1][0],'star_samples':len(samples),'static_star_buffer_sha256':original_hash,'moon_disk_exactly_preserved':True,'glow_annulus_median_display_gain_255':gain,'background_cloud_star_contrast_ratio':star_ratio,'ordinary_star_median_relative_span':float(np.median(spans[ordinary])),'mean_abs_star_correlation':mean_correlation,'cloud_samples':cloud_samples,'independent_stars_without_cloud_occlusion':int(eligible.sum()),'no_cloud_attenuation_in_moon_and_main_glow':True}
(root/'reports/detail_sky_checks.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps({k:v for k,v in result.items() if k!='cloud_samples'}),flush=True)
r.release();app.engine.release();c.extra.pop('fireworks_noise_texture').release();c.release();pygame.quit()
