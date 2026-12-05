#version 430
struct Particle{vec4 p;vec4 v;vec4 c;vec4 m;};layout(std430,binding=0) readonly buffer Particles{Particle a[];};
layout(std430,binding=3) readonly buffer Cooling{vec4 cooling[];};
uniform mat4 vp;uniform float pixels;out vec3 color;out float energy;out vec3 world_position;out float sprite_size;out float core_size;
void main(){Particle q=a[gl_VertexID];world_position=q.p.xyz;color=vec3(0);energy=0.;sprite_size=1.;core_size=1.;if(q.v.w<=0.||q.p.w>=q.v.w){gl_Position=vec4(2,2,2,1);gl_PointSize=1.;return;}float t=q.p.w/max(.001,q.v.w);energy=pow(max(0.,1.-t),.75);
 float f=.83+.17*sin(q.m.y+q.p.w*67.);if(q.m.z==6.)f*=pow(.5+.5*sin(q.p.w*27.+q.m.y),4.);
 vec3 endColor=(q.m.z==7.||q.m.z>=11.)?q.c.rgb*.8:cooling[gl_VertexID].rgb;
 vec3 body=mix(q.c.rgb,endColor,smoothstep(.4,.95,t));float hot=1.-smoothstep(.0,.12,q.p.w);
 color=mix(body,vec3(max(body.r,max(body.g,body.b))),hot*.6)*f;
 world_position=q.p.xyz;gl_Position=vp*vec4(q.p.xyz,1);float diameter=q.m.x*pixels/max(1.,gl_Position.w);core_size=clamp(diameter,.8*pixels/1080.,2.5*pixels/1080.);sprite_size=clamp(core_size*4.,3.*pixels/1080.,8.*pixels/1080.);gl_PointSize=sprite_size;energy*=min(1.,max(.35,diameter));
 if(t>=1.)gl_Position=vec4(2,2,2,1);
}
