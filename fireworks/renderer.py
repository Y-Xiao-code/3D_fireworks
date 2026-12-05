import numpy as np
import moderngl
from pyrr import Matrix44
from .engine import shader
from .night_sky import NightSkyRenderer
from .volume_noise import make_noise
from .gpu_timer import GpuTimer
from .night_clouds import NightCloudRenderer
class Renderer:
    def __init__(self,ctx,w,h,engine,cfg):
        self.outputw=w;self.outputh=h;scale=cfg.get('render_scale',1.);w=max(320,int(w*scale));h=max(180,int(h*scale))
        self.ctx=ctx;self.w=w;self.h=h;self.engine=engine;self.cfg=cfg;self.stride=1
        # Build/load the 1 MiB noise asset before allocating HDR/MSAA/smoke targets.
        if ctx.extra is None:ctx.extra={}
        shared_noise=ctx.extra.get('fireworks_noise_texture')
        noise=make_noise() if shared_noise is None else None
        self.vp=(Matrix44.perspective_projection(48,w/h,.1,250,dtype='f4')*Matrix44.look_at((0,12,65),(0,22,0),(0,1,0),dtype='f4')).astype('f4')
        def program(v,f):return ctx.program(vertex_shader=shader(v),fragment_shader=shader(f))
        self.spark=program('spark.vert','spark.frag');self.ribbon=program('ribbon.vert','ribbon.frag');self.smoke=program('smoke.vert','smoke.frag')
        for p in (self.spark,self.ribbon,self.smoke):p['vp'].write(self.vp.tobytes())
        self.spark['pixels']=h;self.ribbon['resolution']=(w,h);self.ribbon['capacity']=engine.capacity;self.ribbon['samples']=engine.samples
        self.sparkvao=ctx.vertex_array(self.spark,[]);self.trailvao=ctx.vertex_array(self.ribbon,[])
        self.micro_tail=program('micro_tail.vert','ribbon.frag');self.micro_tail['vp'].write(self.vp.tobytes());self.micro_tail['resolution']=(w,h);self.micro_tail_vao=ctx.vertex_array(self.micro_tail,[]);self.micro_timer=GpuTimer();self.micro_light_timer=GpuTimer()
        self.smokebuf=ctx.buffer(reserve=256*48);self.smokevao=ctx.vertex_array(self.smoke,[(self.smokebuf,'3f 3f 3f 1f 1f 1f /i','position','radii','tint','density','age','seed')])
        smoke_scale=cfg.get('smoke_render_scale',.5)
        if isinstance(smoke_scale,dict):smoke_scale=smoke_scale[cfg.get('smoke_quality','high')]
        smoke_size=(max(1,int(w*smoke_scale)),max(1,int(h*smoke_scale)))
        maximum_pixels=cfg.get('smoke_max_buffer_pixels',2073600)
        if smoke_size[0]*smoke_size[1]>maximum_pixels:
            reduction=(maximum_pixels/(smoke_size[0]*smoke_size[1]))**.5;smoke_size=(max(1,int(smoke_size[0]*reduction)),max(1,int(smoke_size[1]*reduction)))
        self.smoke_texture=ctx.texture(smoke_size,4,dtype='f2');self.smoke_texture.filter=(moderngl.LINEAR,moderngl.LINEAR)
        # 24 cumulative optical-depth bins share the same density integration as the fog.
        # Particles sample these at their true camera distance, rather than all appearing in front.
        self.optical=[]
        for _ in range(6):
            t=ctx.texture(smoke_size,4,dtype='f2');t.filter=(moderngl.LINEAR,moderngl.LINEAR);self.optical.append(t)
        self.smoke_depth=ctx.texture(smoke_size,2,dtype='f2');self.smoke_depth.filter=(moderngl.LINEAR,moderngl.LINEAR)
        self.smoke_fbo=ctx.framebuffer([self.smoke_texture]+self.optical+[self.smoke_depth]);self.smoke_comp=program('fullscreen.vert','smoke_composite.frag');self.smoke_comp_vao=ctx.vertex_array(self.smoke_comp,[]);self.smoke_comp['depth_moments']=14
        if shared_noise is None:
            shared_noise=ctx.texture3d((64,64,64),4,noise);ctx.extra['fireworks_noise_texture']=shared_noise
        self.noise=shared_noise;del noise
        self.noise.filter=(moderngl.LINEAR,moderngl.LINEAR)
        self.light_buffer=ctx.buffer(reserve=12*32);self.light_buffer.clear();self.light_buffer.bind_to_storage_buffer(4);self.smoke_timer=GpuTimer()
        quality=cfg.get('smoke_quality','high');self.smoke['steps']=cfg.get('smoke_raymarch_steps',{}).get(quality,{'low':20,'medium':36,'high':48,'ultra':80}[quality])
        self.smoke['pixels']=h
        for key,value in {'density_noise':7,'noise_scale':cfg.get('smoke_noise_scale',1.35),'extinction':cfg.get('smoke_extinction',.55),'scattering':cfg.get('smoke_scattering',.85),'shadow_strength':cfg.get('smoke_self_shadow_strength',.8),'light_intensity':cfg.get('smoke_light_intensity',.18),'light_count':0,'fog_near':30.,'fog_spacing':4.}.items():self.smoke[key]=value
        for p in (self.spark,self.ribbon,self.micro_tail):
            for i in range(6):p['optical'+str(i)]=8+i
            p['render_resolution']=(w,h);p['fog_near']=30.;p['fog_spacing']=4.;p['fog_enabled']=0
        # GL 4.3 per-attachment blending: premultiplied radiance, additive optical depth.
        import ctypes
        gl=ctypes.WinDLL('opengl32');get=gl.wglGetProcAddress;get.argtypes=[ctypes.c_char_p];get.restype=ctypes.c_void_p
        self.blend_attachment=ctypes.WINFUNCTYPE(None,ctypes.c_uint,ctypes.c_uint,ctypes.c_uint)(get(b'glBlendFunci'))
        self.texture=ctx.texture((w,h),4,dtype='f2');self.fbo=ctx.framebuffer([self.texture]);self.output=ctx.texture((self.outputw,self.outputh),4,dtype='f1');self.finalfbo=ctx.framebuffer([self.output])
        self.msaa=ctx.renderbuffer((w,h),components=4,samples=4,dtype='f2');self.drawfbo=ctx.framebuffer([self.msaa])
        self.bp=program('fullscreen.vert','bloom.frag');self.fp=program('fullscreen.vert','final.frag');self.bvao=ctx.vertex_array(self.bp,[]);self.fvao=ctx.vertex_array(self.fp,[])
        self.levels=[]
        for i in range(4):
            tex=ctx.texture((max(1,w//2**(i+1)),max(1,h//2**(i+1))),4,dtype='f2');tex.filter=(moderngl.LINEAR,moderngl.LINEAR);self.levels.append((tex,ctx.framebuffer([tex])))
        self.fp['scene']=0
        for i in range(4):self.fp['b'+str(i)]=i+1
        self.night_sky=NightSkyRenderer(ctx,w,h,cfg);self.sky_comp=program('fullscreen.vert','sky_composite.frag');self.sky_vao=ctx.vertex_array(self.sky_comp,[]);self.sky_comp['sky']=5;self.star_timer=GpuTimer()
        self.clouds=NightCloudRenderer(ctx,w,h,self.vp,self.noise,cfg);self.cloud_comp=program('fullscreen.vert','smoke_composite.frag');self.cloud_vao=ctx.vertex_array(self.cloud_comp,[]);self.cloud_comp['source']=6;self.cloud_comp['depth_moments']=15
    def render(self,smoke,time=0.,lights=None):
        self.micro_light_timer.begin();self.engine.micro_light_compute['groups']=self.engine.micro_live_groups;self.engine.micro_light_compute.run(1);self.ctx.memory_barrier();self.micro_light_timer.end()
        if lights is not None and len(lights):self.light_buffer.write(np.asarray(lights,'f4').tobytes())
        self.light_buffer.bind_to_storage_buffer(4);self.clouds.program['light_count']=0 if lights is None else len(lights)
        c=self.ctx;e=self.engine;c.enable(moderngl.BLEND|moderngl.PROGRAM_POINT_SIZE);c.disable(moderngl.DEPTH_TEST);self.drawfbo.use();c.viewport=(0,0,self.w,self.h);self.drawfbo.clear(0,0,0,1)
        if self.cfg.get('sky_enabled',True):
            c.disable(moderngl.BLEND);self.night_sky.texture.use(5);self.sky_vao.render(vertices=3);self.star_timer.begin();self.night_sky.draw_stars(getattr(self.clouds,'time_override',time));self.star_timer.end();c.enable(moderngl.BLEND)
        if self.cfg.get('cloud_enabled',True) and self.cfg.get('sky_enabled',True):
            self.clouds.render(getattr(self.clouds,'time_override',time));self.drawfbo.use();c.viewport=(0,0,self.w,self.h);c.enable(moderngl.BLEND);c.blend_func=(moderngl.ONE,moderngl.ONE_MINUS_SRC_ALPHA);self.clouds.texture.use(6);self.clouds.depth.use(15);self.cloud_vao.render(vertices=3)
        self.smoke_timer.begin();self.smoke_fbo.use();c.viewport=(0,0,*self.smoke_texture.size);self.smoke_fbo.clear(0,0,0,0)
        if len(smoke) and self.cfg['smoke']:
            self.smokebuf.write(np.asarray(smoke,'f4').tobytes());self.noise.use(7)
            self.light_buffer.bind_to_storage_buffer(4);self.smoke['light_count']=0 if lights is None else len(lights)
            c.blend_func=(moderngl.ONE,moderngl.ONE_MINUS_SRC_ALPHA)
            for i in range(1,8):self.blend_attachment(i,moderngl.ONE,moderngl.ONE)
            self.smokevao.render(moderngl.TRIANGLE_STRIP,vertices=4,instances=len(smoke))
            self.drawfbo.use();c.viewport=(0,0,self.w,self.h);c.blend_func=(moderngl.ONE,moderngl.ONE_MINUS_SRC_ALPHA);self.smoke_texture.use(0);self.smoke_depth.use(14);self.smoke_comp['source']=0;self.smoke_comp_vao.render(vertices=3)
        else:self.drawfbo.use();c.viewport=(0,0,self.w,self.h)
        self.smoke_timer.end()
        for i,t in enumerate(self.optical):t.use(8+i)
        for p in (self.spark,self.ribbon,self.micro_tail):p['fog_enabled']=int(bool(len(smoke)) and self.cfg['smoke'])
        c.blend_func=(moderngl.ONE,moderngl.ONE);self.ribbon['head']=e.head;self.ribbon['stride']=self.stride
        self.trailvao.render(moderngl.TRIANGLE_STRIP,vertices=4,instances=(e.capacity//self.stride)*(e.samples-1));self.sparkvao.render(moderngl.POINTS,vertices=e.capacity)
        e.embers.bind_to_storage_buffer(0);self.sparkvao.render(moderngl.POINTS,vertices=e.capacity);e.state.bind_to_storage_buffer(0)
        self.micro_timer.begin()
        if e.micro_live_groups:
            e.micro.bind_to_storage_buffer(0);self.sparkvao.render(moderngl.POINTS,vertices=e.micro_live_groups*e.micro_stride);self.micro_tail_vao.render(moderngl.TRIANGLE_STRIP,vertices=4,instances=e.micro_live_groups*e.micro_stride);e.state.bind_to_storage_buffer(0)
        self.micro_timer.end()
        c.copy_framebuffer(self.fbo,self.drawfbo);c.disable(moderngl.BLEND);source=self.texture
        for i,(tex,fbo) in enumerate(self.levels):
            if i>=self.cfg.get('bloom_levels',4):fbo.clear(0,0,0,0);continue
            fbo.use();c.viewport=(0,0,*tex.size);source.use(0);self.bp['source']=0;self.bp['extract']=int(i==0);self.bp['texel']=(1/source.width,1/source.height);self.bvao.render(vertices=3);source=tex
        self.compose(time)
    def compose(self,time=0.):
        c=self.ctx;self.finalfbo.use();c.viewport=(0,0,self.outputw,self.outputh);self.texture.use(0)
        for i,(tex,_) in enumerate(self.levels):tex.use(i+1)
        self.fp['exposure']=self.cfg['exposure'];self.fp['strength']=self.cfg['bloom'];self.fvao.render(vertices=3);c.copy_framebuffer(c.screen,self.finalfbo)
    def pixels(self):return self.finalfbo.read(components=3,alignment=1)
    def export_pixels(self):
        if not hasattr(self,'readback'):self.readback=bytearray(self.outputw*self.outputh*3)
        self.finalfbo.read_into(self.readback,components=3,alignment=1);return self.readback
    def capture(self,path):
        from PIL import Image
        Image.frombytes('RGB',(self.outputw,self.outputh),self.pixels()).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(path)
    def release(self):
        for v in vars(self).values():
            if hasattr(v,'release') and v is not self.engine and v is not self.ctx and v is not self.noise:v.release()
        for t,f in self.levels:f.release();t.release()
        for t in self.optical:t.release()
