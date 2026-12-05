#version 430
struct Particle{vec4 p;vec4 v;vec4 c;vec4 m;};layout(std430,binding=0) readonly buffer Particles{Particle a[];};
layout(std430,binding=1) readonly buffer History{vec4 h[];};
layout(std430,binding=3) readonly buffer Cooling{vec4 cooling[];};
uniform mat4 vp;uniform vec2 resolution;uniform int capacity;uniform int head;uniform int samples;uniform int stride;
out vec3 color;out float crossline;out float alpha;out vec3 world_position;
void main(){int id=gl_InstanceID/(samples-1)*stride;int segment=gl_InstanceID%(samples-1);Particle q=a[id];
 if(q.v.w==0.||q.p.w>=q.v.w+.65){gl_Position=vec4(2,2,2,1);color=vec3(0);crossline=0.;alpha=0.;return;}
 int i=(head-segment+samples)%samples;int j=(i-1+samples)%samples;
 vec4 a0=h[i*capacity+id],a1=h[j*capacity+id];vec4 p0=vp*vec4(a0.xyz,1),p1=vp*vec4(a1.xyz,1);
 vec2 d=(p1.xy/p1.w-p0.xy/p0.w)*resolution;float len=length(d);vec2 normal=vec2(-d.y,d.x)/max(len,.001);
 bool end=(gl_VertexID>=2);float side=(gl_VertexID%2==0)?-1.:1.;float age=float(segment+(end?1:0))/float(samples-1);
 float tail=pow(1.-age,2.2);float burn=pow(max(0.,1.-q.p.w/max(.01,q.v.w)),.7);
 vec4 p=end?p1:p0;float width=mix(.55,1.35,tail)*q.m.x/.075;p.xy+=normal*side*width/resolution*p.w;
 // Subpixel overlap seals MSAA cracks between separately rasterized history segments.
 p.xy+=(end?1.:-1.)*d/max(len,.001)*min(.45,len*.12)/resolution*p.w;
 world_position=end?a1.xyz:a0.xyz;gl_Position=p;crossline=side;color=mix(q.c.rgb,cooling[id].rgb,clamp(q.p.w/max(.01,q.v.w)*.7+age*.2,0.,1.));alpha=tail*burn*(end?a1.w:a0.w)*1.8;
 if(a0.w<=0.||a1.w<=0.||len>150.||q.p.w<.025||q.p.w>q.v.w+.6||float(segment+1)/60.>q.p.w)alpha=0.;
}
