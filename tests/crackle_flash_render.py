"""Actual core-shader pixels at 60/120/144 presentation rates, no mock renderer."""
import os,sys,json
from pathlib import Path
root=Path(__file__).resolve().parents[1];sys.path[:0]=[str(root),str(root/'vendor')];os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,pygame,moderngl
from pyrr import Matrix44
from fireworks.engine import ParticleEngine,shader
pygame.init();pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MAJOR_VERSION,4);pygame.display.gl_set_attribute(pygame.GL_CONTEXT_MINOR_VERSION,3)
pygame.display.set_mode((320,180),pygame.OPENGL|pygame.DOUBLEBUF|pygame.HIDDEN);ctx=moderngl.create_context(require=430)
program=ctx.program(vertex_shader=shader('spark.vert'),fragment_shader=shader('spark.frag'));vao=ctx.vertex_array(program,[])
program['vp'].write(Matrix44.perspective_projection(48,320/180,.1,250,dtype='f4').tobytes());program['pixels']=180;program['fog_enabled']=0
program['render_resolution']=(320,180);program['fog_near']=30.;program['fog_spacing']=4.
for i in range(6):program['optical'+str(i)]=8+i
texture=ctx.texture((320,180),4,dtype='f2');fbo=ctx.framebuffer([texture]);fbo.use();ctx.viewport=(0,0,320,180);ctx.enable(moderngl.PROGRAM_POINT_SIZE|moderngl.BLEND);ctx.blend_func=(moderngl.ONE,moderngl.ONE)
cfg=json.loads((root/'config.json').read_text('utf8'));cfg.update(crackle_group_budget=32,crackle_parent_fraction=1.)
result={}
for fps in (60,120,144):
    engine=ParticleEngine(ctx,'low',2027,cfg);engine.emit((0,0,-10),np.array([[.5,0,0]],'f4'),np.array([[4,1,2]],'f4'),np.array([2.],'f4'),.07,.22,10)
    engine.crack_meta.write(np.array([[.025,1,0,0]],'f4').tobytes(),offset=0);acc=0.;energies=[]
    for frame in range(round(.20*fps)):
        acc+=1/fps
        while acc>=1/120-1e-10:engine.step();acc-=1/120
        fbo.clear();engine.micro.bind_to_storage_buffer(0);vao.render(moderngl.POINTS,vertices=1);engine.state.bind_to_storage_buffer(0)
        pixels=np.frombuffer(texture.read(),dtype='f2').reshape(180,320,4);energies.append(float(pixels[:,:,:3].sum()))
    visible=sum(e>0 for e in energies);assert visible>=2 and energies[-1]==0,(fps,energies)
    result[str(fps)]={'visible_frames':visible,'hdr_peak_frame_energy':max(energies),'frame_energies':energies};engine.release()
result['gl_error']=ctx.error;assert result['gl_error']=='GL_NO_ERROR';result['gpu']=ctx.info['GL_RENDERER']
(root/'reports/crackle_flash_pixels.json').write_text(json.dumps(result,indent=2),'utf8');print('PASS',json.dumps(result),flush=True);pygame.quit()
