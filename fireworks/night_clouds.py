"""Persistent distant stratiform volumes, independent of explosion smoke."""
import numpy as np
import moderngl
from .engine import shader
from .gpu_timer import GpuTimer
class NightCloudRenderer:
    def __init__(self,ctx,w,h,vp,noise,cfg):
        self.ctx=ctx;self.cfg=cfg;self.noise=noise;self.timer=GpuTimer();scale=cfg.get('cloud_render_scale',.25)
        self.texture=ctx.texture((max(1,int(w*scale)),max(1,int(h*scale))),4,dtype='f2');self.texture.filter=(moderngl.LINEAR,moderngl.LINEAR)
        self.depth=ctx.texture(self.texture.size,2,dtype='f2');self.depth.filter=(moderngl.LINEAR,moderngl.LINEAR);self.fbo=ctx.framebuffer([self.texture,self.depth])
        self.program=ctx.program(vertex_shader=shader('fullscreen.vert'),fragment_shader=shader('night_clouds.frag'));self.vao=ctx.vertex_array(self.program,[])
        self.program['inverse_vp'].write(np.linalg.inv(np.asarray(vp)).astype('f4').tobytes());self.program['density_noise']=7
        for key,value in {'cloud_density':cfg.get('cloud_density',.24),'wind':cfg.get('cloud_wind_speed',.12),'steps':cfg.get('cloud_raymarch_steps',40),'moon_position':tuple(cfg.get('moon_position',(.85,.18))),'moonlight':cfg.get('cloud_moonlight_strength',.025),'ambient':cfg.get('cloud_ambient_light',.002),'extinction':cfg.get('cloud_extinction',.45),'count':cfg.get('cloud_count',4),'thickness':cfg.get('cloud_thickness',3.5),'altitude':cfg.get('cloud_altitude',45.)}.items():self.program[key]=value
        self.program['shadow_strength']=cfg.get('cloud_self_shadow_strength',1.);self.program['light_count']=0
        self.program['coverage_scale']=max(.1,cfg.get('cloud_coverage',.14)/.10)
        self.program['noise_scale']=cfg.get('cloud_noise_scale',.085);self.program['octaves']=int(np.clip(cfg.get('cloud_noise_octaves',4),1,4))
        self.program['scattering']=cfg.get('cloud_scattering_strength',1.)
        self.program['moon_scattering']=cfg.get('moon_cloud_scattering_strength',1.)
        self.program['vp'].write(np.asarray(vp).astype('f4').tobytes());self.program['resolution']=(w,h)
        self.program['moon_size']=cfg.get('moon_size_ratio',.07);self.program['protection_radius']=max(cfg.get('cloud_moon_protection_radius',3.2),cfg.get('moon_glow_radius_ratio',2.8)+.4)
        self.program['moon_guard']=int(cfg.get('moon_enabled',True) and cfg.get('cloud_moon_avoidance_enabled',True))
    def render(self,time):
        self.timer.begin();self.fbo.use();self.ctx.viewport=(0,0,*self.texture.size);self.ctx.disable(moderngl.BLEND);self.noise.use(7);self.program['time']=time;self.vao.render(vertices=3);self.timer.end()
    def release(self):
        for x in (self.vao,self.program,self.fbo,self.texture,self.depth,self.timer):x.release()
