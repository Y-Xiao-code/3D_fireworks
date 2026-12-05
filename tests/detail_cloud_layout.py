"""Moon protection follows position, diameter and output resolution in real GL."""
import sys,json,os
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')];os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pygame,moderngl
from pyrr import Matrix44
from fireworks.night_clouds import NightCloudRenderer
from fireworks.volume_noise import make_noise
pygame.init();pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,4);pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3);pygame.display.set_mode((320,180),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN);c=moderngl.create_context(require=430)
noise=c.texture3d((64,64,64),4,make_noise());noise.filter=(moderngl.LINEAR,moderngl.LINEAR)
lights=c.buffer(reserve=12*32);lights.clear();lights.bind_to_storage_buffer(4);flashes=c.buffer(reserve=8*32);flashes.clear();flashes.bind_to_storage_buffer(9)
base=json.loads((root/'config.json').read_text('utf8'));result=[]
for w,h,position,size in ((1920,1080,(.85,.18),.07),(960,540,(.3,.4),.12),(2560,1440,(.2,.12),.05)):
    cfg={**base,'moon_position':position,'moon_size_ratio':size};vp=(Matrix44.perspective_projection(48,w/h,.1,250,dtype='f4')*Matrix44.look_at((0,12,65),(0,22,0),(0,1,0),dtype='f4')).astype('f4');cloud=NightCloudRenderer(c,w,h,vp,noise,cfg);tw,th=cloud.texture.size;y,x=np.ogrid[:th,:tw]
    radius=size*th*.5;rr=np.sqrt((x+.5-position[0]*tw)**2+(y+.5-(1-position[1])*th)**2)/radius;maximum=0.;coverage=[]
    for t in (0,30,60):
        cloud.render(t);a=np.frombuffer(cloud.texture.read(),'f2').reshape(th,tw,4)[:,:,3];maximum=max(maximum,float(a[rr<2.8].max()));coverage.append(float((a>.01).mean()));assert maximum<.001 and a.max()>.1
    result.append({'output_resolution':[w,h],'moon_position':position,'moon_size_ratio':size,'main_glow_cloud_alpha_max':maximum,'coverage_at_0_30_60s':coverage});cloud.release()
(root/'reports/detail_cloud_layout.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result),flush=True);pygame.quit()
