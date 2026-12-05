"""Sparse static GPU sky at infinity; no objects or random positions per frame."""
import numpy as np
import moderngl
from PIL import Image
from .engine import shader
from .engine import ROOT

class NightSkyRenderer:
    def __init__(self,ctx,width,height,cfg):
        self.ctx=ctx;self.width=width;self.height=height;self.count=int(np.clip(cfg.get('star_count',200),0,500)) if cfg.get('star_enabled',True) else 0;rng=np.random.default_rng(cfg.get('star_seed',9017))
        position=rng.uniform(.015,.985,(self.count,2));n=self.count//10
        if n:
            centers=rng.uniform(.12,.88,(3,2));position[-n:]=np.clip(centers[rng.integers(0,3,n)]+rng.normal(0,.045,(n,2)),.015,.985)
        lo=cfg.get('star_size_min',.8);hi=cfg.get('star_size_max',2.5);diameter=rng.uniform(lo,min(1.8,hi),self.count);bright=rng.random(self.count)<.12;diameter[bright]=rng.uniform(min(1.8,hi),hi,bright.sum())
        diameter*=height/1080
        luminosity=np.exp(rng.uniform(np.log(.20),np.log(.48),self.count));luminosity[bright]=rng.uniform(.55,.78,bright.sum());luminosity*=cfg.get('star_brightness_multiplier',1.25)
        color=np.tile((.87,.93,1.),(self.count,1));warm=rng.random(self.count)<.05;color[warm]=(1.,.94,.84)
        self.stars=np.column_stack((position,diameter,color*luminosity[:,None])).astype('f4')
        self.texture=ctx.texture((width,height),4,dtype='f2');self.texture.filter=(moderngl.LINEAR,moderngl.LINEAR);self.fbo=ctx.framebuffer([self.texture])
        image=Image.open(ROOT/'assets/sky/lroc_color_2k.jpg').convert('RGB');self.moon=ctx.texture(image.size,3,image.tobytes());self.moon.build_mipmaps();self.moon.repeat_y=False
        self.background=ctx.program(vertex_shader=shader('fullscreen.vert'),fragment_shader=shader('night.frag'));self.background['bottom'].value=tuple(np.clip(cfg.get('sky_bottom_rgb',(3,5,12)),0,255)/255.);self.background['top'].value=tuple(np.clip(cfg.get('sky_top_rgb',(0,0,3)),0,255)/255.)
        for key,value in {'exposure':cfg['exposure'],'moon_map':0,'moon_enabled':int(cfg.get('moon_enabled',True)),'moon_position':tuple(cfg.get('moon_position',(.85,.15))),'moon_size':cfg.get('moon_size_ratio',.07),'moon_brightness':cfg.get('moon_brightness',.7),'moon_glow':cfg.get('moon_glow_strength',.008),'resolution':(width,height)}.items():self.background[key]=value
        self.bgvao=ctx.vertex_array(self.background,[]);self.program=ctx.program(vertex_shader=shader('stars.vert'),fragment_shader=shader('stars.frag'));self.program['resolution']=(width,height)
        self.program['exposure']=cfg['exposure']
        self.buffer=ctx.buffer(self.stars.tobytes() if self.count else bytes(24));self.vao=ctx.vertex_array(self.program,[(self.buffer,'2f 1f 3f /i','position','diameter','color')])
        self.fbo.use();ctx.viewport=(0,0,width,height);ctx.disable(moderngl.BLEND);self.moon.use(0);self.bgvao.render(vertices=3)
        ctx.enable(moderngl.BLEND);ctx.blend_func=(moderngl.ONE,moderngl.ONE);self.vao.render(moderngl.TRIANGLE_STRIP,vertices=4,instances=self.count);ctx.disable(moderngl.BLEND)
    def release(self):
        for resource in (self.vao,self.buffer,self.program,self.bgvao,self.background,self.fbo,self.texture,self.moon):resource.release()
