"""Cached moon/gradient plus fixed star instances with independent GPU scintillation."""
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
        lo=cfg.get('star_size_min',.8);hi=cfg.get('star_size_max',3.);grade=rng.random(self.count);bright=grade>.9;ordinary=(grade>=.55)&~bright;diameter=rng.uniform(lo,min(1.4,hi),self.count);diameter[ordinary]=rng.uniform(min(1.4,hi),min(2.2,hi),ordinary.sum());diameter[bright]=rng.uniform(min(2.2,hi),hi,bright.sum())
        diameter*=height/1080
        luminosity=rng.uniform(.48,.66,self.count);luminosity[ordinary]=rng.uniform(.70,.88,ordinary.sum());luminosity[bright]=rng.uniform(.90,1.,bright.sum());luminosity*=cfg.get('star_brightness_multiplier',1.25)
        color=np.tile((.87,.93,1.),(self.count,1));warm=rng.random(self.count)<.05;color[warm]=(1.,.94,.84)
        self.stars=np.column_stack((position,diameter,color*luminosity[:,None])).astype('f4')
        # A separate RNG preserves all original positions, diameters and base colors.
        animation_rng=np.random.default_rng(cfg.get('star_seed',9017)+8123)
        amplitude=animation_rng.uniform(.10,.19,self.count);amplitude[ordinary]=animation_rng.uniform(.25,.45,ordinary.sum());amplitude[bright]=animation_rng.uniform(.45,.70,bright.sum())
        amplitude*=cfg.get('star_twinkle_strength',1.)
        self.animation=np.column_stack((1-amplitude,1+amplitude,1/animation_rng.uniform(.5,2.5,self.count),animation_rng.uniform(0,6.283,self.count),animation_rng.uniform(1,1000,self.count),bright.astype('f4'),np.zeros((self.count,2)))).astype('f4')
        self.texture=ctx.texture((width,height),4,dtype='f2');self.texture.filter=(moderngl.LINEAR,moderngl.LINEAR);self.fbo=ctx.framebuffer([self.texture])
        image=Image.open(ROOT/'assets/sky/lroc_color_2k.jpg').convert('RGB');self.moon=ctx.texture(image.size,3,image.tobytes());self.moon.build_mipmaps();self.moon.repeat_y=False
        self.background=ctx.program(vertex_shader=shader('fullscreen.vert'),fragment_shader=shader('night.frag'));self.background['bottom'].value=tuple(np.clip(cfg.get('sky_bottom_rgb',(3,5,12)),0,255)/255.);self.background['top'].value=tuple(np.clip(cfg.get('sky_top_rgb',(0,0,3)),0,255)/255.)
        for key,value in {'exposure':cfg['exposure'],'moon_map':0,'moon_enabled':int(cfg.get('moon_enabled',True)),'moon_position':tuple(cfg.get('moon_position',(.85,.15))),'moon_size':cfg.get('moon_size_ratio',.07),'moon_brightness':cfg.get('moon_brightness',.7),'resolution':(width,height)}.items():self.background[key]=value
        self.bgvao=ctx.vertex_array(self.background,[]);self.program=ctx.program(vertex_shader=shader('stars.vert'),fragment_shader=shader('stars.frag'));self.program['resolution']=(width,height)
        self.program['exposure']=cfg['exposure']
        self.program['moon_position']=tuple(cfg.get('moon_position',(.85,.18)));self.program['moon_size']=cfg.get('moon_size_ratio',.07);self.program['moon_mask']=int(cfg.get('moon_enabled',True) and cfg.get('moon_occlusion_enabled',True))
        self.program['time']=0.;self.program['brightness_scale']=cfg.get('star_dynamic_brightness_scale',.82)
        self.buffer=ctx.buffer(self.stars.tobytes() if self.count else bytes(24));self.animation_buffer=ctx.buffer(self.animation.tobytes() if self.count else bytes(32))
        self.vao=ctx.vertex_array(self.program,[(self.buffer,'2f 1f 3f /i','position','diameter','color'),(self.animation_buffer,'4f 4f /i','scintillation','noise_properties')])
        self.glow=ctx.program(vertex_shader=shader('fullscreen.vert'),fragment_shader=shader('moon_glow.frag'));self.glow_vao=ctx.vertex_array(self.glow,[])
        for key,value in {'resolution':(width,height),'moon_position':tuple(cfg.get('moon_position',(.85,.18))),'moon_size':cfg.get('moon_size_ratio',.07),'radius_ratio':cfg.get('moon_glow_radius_ratio',2.8),'strength':cfg.get('moon_glow_strength',.135) if cfg.get('moon_glow_enabled',True) and cfg.get('moon_enabled',True) else 0.,'exposure':cfg['exposure']}.items():self.glow[key]=value
        self.fbo.use();ctx.viewport=(0,0,width,height);ctx.disable(moderngl.BLEND);self.moon.use(0);self.bgvao.render(vertices=3)
        ctx.enable(moderngl.BLEND);ctx.blend_func=(moderngl.ONE,moderngl.ONE);self.glow_vao.render(vertices=3);ctx.disable(moderngl.BLEND)
    def draw_stars(self,time):
        if not self.count:return
        self.program['time']=time;self.ctx.enable(moderngl.BLEND);self.ctx.blend_func=(moderngl.ONE,moderngl.ONE);self.vao.render(moderngl.TRIANGLE_STRIP,vertices=4,instances=self.count)
    def release(self):
        for resource in (self.vao,self.buffer,self.animation_buffer,self.program,self.bgvao,self.background,self.fbo,self.texture,self.moon,self.glow_vao,self.glow):resource.release()
