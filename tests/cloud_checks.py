import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root));import main,numpy as np,moderngl,pygame
width=sys.argv[1] if len(sys.argv)>1 else '1920';sys.argv=['main.py','--scenario','night','--fixed','--width',width,'--height',str(int(width)*9//16)];app=main.App(main.parse());r=app.renderer;s=r.night_sky;c=app.ctx
before=s.texture.read();star=s.stars[0].copy();star[:2]=(.85,.82);star[2]=3.;star[3:]=1.;s.buffer.write(star.astype('f4').tobytes(),offset=0);s.fbo.use();c.viewport=(0,0,r.w,r.h);c.enable(moderngl.BLEND);c.blend_func=(moderngl.ONE,moderngl.ONE);s.vao.render(moderngl.TRIANGLE_STRIP,vertices=4,instances=1);c.finish();assert s.texture.read()==before
r.clouds.render(0);a=np.frombuffer(r.clouds.texture.read(),dtype='f2').reshape(r.clouds.texture.height,r.clouds.texture.width,4).copy();r.clouds.render(30);b=np.frombuffer(r.clouds.texture.read(),dtype='f2').reshape(a.shape);assert np.max(a[:,:,3])>.05 and not np.array_equal(a,b)
result={'resolution':[app.w,app.h],'forced_star_inside_moon_completely_rejected':True,'cloud_alpha_max':float(a[:,:,3].max()),'coverage_alpha_above_001':float(np.mean(a[:,:,3]>.01)),'cloud_changed_continuously_at_30s':True,'cloud_gpu_ms':r.clouds.timer.samples}
app.step();previous_time=app.cloud_time;app.reset();app.step();assert app.cloud_time>previous_time;result['cloud_clock_survives_show_reset']=True
(root/'reports/cloud_checks.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result),flush=True);pygame.quit()
