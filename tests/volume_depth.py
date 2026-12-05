"""GPU image tests of real moon/star/particle transmission, not a final overlay mask."""
import sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
import main,numpy as np,pygame
from fireworks.night_sky import NightSkyRenderer
width=sys.argv[1] if len(sys.argv)>1 else '1920';sys.argv=['main.py','--scenario','night','--fixed','--width',width,'--height',str(int(width)*9//16)];app=main.App(main.parse());r=app.renderer;c=app.ctx
out=root/'captures/night_volume';out.mkdir(parents=True,exist_ok=True)
def frame(volumes,lights=None):
    r.render(volumes,0,lights);c.finish();return np.frombuffer(r.pixels(),dtype='u1').reshape(app.h,app.w,3).copy()
replica=NightSkyRenderer(c,app.w,app.h,app.cfg);assert np.array_equal(replica.stars,r.night_sky.stars);replica.release()
clear=frame([]);r.capture(out/'night.png');mask=np.ones(clear.shape[:2],bool);mx=int(app.cfg['moon_position'][0]*app.w);my=int((1-app.cfg['moon_position'][1])*app.h);radius=int(app.cfg['moon_size_ratio']*app.h*.5);mask[my-radius-10:my+radius+11,mx-radius-10:mx+radius+11]=False
assert clear[mask].max()>100
def at_screen(x,y,z=0):
    v=np.array((x*2-1,y*2-1,0,1))@np.linalg.inv(np.asarray(r.vp));v=v[:3]/v[3];eye=np.array((0,12,65));return eye+(v-eye)*((z-eye[2])/(v[2]-eye[2]))
center=at_screen(app.cfg['moon_position'][0],1-app.cfg['moon_position'][1]);fog=np.array([[*center,7,7,7,.9,.9,.9,2.,1.,42]],'f4')
covered=frame(fog);r.capture(out/'moon_occluded.png');roi=(slice(my-radius//2,my+radius//2+1),slice(mx-radius//2,mx+radius//2+1))
ratio=float(covered[roi].mean()/clear[roi].mean());assert ratio<.65,ratio
restored=frame([]);assert np.array_equal(restored,clear)
star=r.night_sky.stars[np.argmax(r.night_sky.stars[:,3:6].sum(1))];sx,sy=star[:2];center=at_screen(sx,sy);fog[0,:3]=center;star_clear=frame([]);star_fog=frame(fog)
x,y=int(sx*app.w),int(sy*app.h);box=(slice(y-2,y+3),slice(x-2,x+3));star_ratio=float(star_fog[box].sum()/max(1,star_clear[box].sum()));assert star_ratio<.75,star_ratio
# Same screen-space firework core, in front of and behind an optically thick cloud.
center=np.array((0,25,0),dtype=float);fog[0,:3]=center;fog[0,3:6]=5.;fog[0,9]=2.
direction=(center-np.array((0,12,65)));direction/=np.linalg.norm(direction)
def core(depth,cloud):
    p=np.array((*center,1))@np.asarray(r.vp);p=p[:3]/p[3];x=int((p[0]*.5+.5)*app.w);y=int((p[1]*.5+.5)*app.h)
    def energy():return float(np.frombuffer(r.texture.read(),dtype='f2').astype('f4').reshape(r.h,r.w,4)[y-3:y+4,x-3:x+4,:3].sum())
    app.engine.state.clear();frame(cloud);background=energy()
    app.engine.cursor=0;app.engine.emit(np.array([center+direction*depth]),np.zeros((1,3)),np.array([[4,3,2]]),np.array([3]),.08,.2)
    frame(cloud);return energy()-background
front_clear=core(-10,[]);front_fog=core(-10,fog);rear_clear=core(10,[]);rear_fog=core(10,fog)
front_ratio=front_fog/front_clear;rear_ratio=rear_fog/rear_clear;assert front_ratio>.90 and rear_ratio<.65,(front_ratio,rear_ratio)
# Residual physical volume survives dead stars, and receives light from a later burst.
smoke=app.smoke_system;smoke.emit((0,25,0),1,(3,1,2));
for _ in range(720):smoke.update(1/120)
old=smoke.packed();assert len(old)>0;dim=frame(old,smoke.packed_lights());
smoke.emit((2,26,1),.85,(.2,1,4),clusters=[{'velocity':[0,0,0],'color':[.2,1,4]}]);lit=frame(old,smoke.packed_lights());
gain=int(lit.sum(dtype='i8')-dim.sum(dtype='i8'));assert gain>1000*app.w*app.h/(1920*1080),gain
result={'resolution':[app.w,app.h],'moon_transmitted_mean_ratio':ratio,'star_transmitted_patch_ratio':star_ratio,'foreground_core_ratio':front_ratio,'rear_core_ratio':rear_ratio,'sky_restored_exactly':True,'residual_volumes_at_6s':len(old),'later_light_added_display_energy':gain}
(root/'reports/volume_depth_checks.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result),flush=True);pygame.quit()
