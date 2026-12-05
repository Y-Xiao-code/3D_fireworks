#version 430
struct Particle{vec4 p;vec4 v;vec4 c;vec4 m;};layout(std430,binding=0) readonly buffer Particles{Particle particles[];};layout(std430,binding=8) readonly buffer MicroPrevious{vec4 previous[];};
uniform mat4 vp;uniform vec2 resolution;out vec3 color;out float crossline;out float alpha;out vec3 world_position;
void main(){int id=gl_InstanceID;Particle q=particles[id];color=vec3(0);crossline=0.;alpha=0.;world_position=q.p.xyz;
 if(q.m.z!=12.||q.v.w<=0.||q.p.w>=q.v.w){gl_Position=vec4(2,2,2,1);return;}
 vec4 old=previous[id];bool end=gl_VertexID>=2;float side=gl_VertexID%2==0?-1.:1.;vec4 p0=vp*vec4(q.p.xyz,1),p1=vp*vec4(old.xyz,1);vec2 d=(p1.xy/p1.w-p0.xy/p0.w)*resolution;
 vec2 normal=vec2(-d.y,d.x)/max(.001,length(d));vec4 p=end?p1:p0;p.xy+=normal*side*.65/resolution*p.w;gl_Position=p;world_position=end?old.xyz:q.p.xyz;crossline=side;color=q.c.rgb;alpha=(end?.08:.35)*pow(max(0.,1.-q.p.w/q.v.w),1.5);
}
