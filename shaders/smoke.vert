#version 430
uniform mat4 vp;uniform float pixels;in vec3 position;in vec3 radii;in vec3 tint;in float density;in float age;in float seed;
out vec3 world;flat out vec3 center;flat out vec3 axes;flat out vec3 color;flat out float opacity;flat out float vage;flat out float vseed;
flat out float footprint;
void main(){vec2 p=vec2((gl_VertexID&1)==0?-1.:1.,gl_VertexID<2?-1.:1.);float radius=max(radii.x,max(radii.y,radii.z))*1.3;
 world=position+vec3(p.x,p.y*.988,p.y*.152)*radius;gl_Position=vp*vec4(world,1);footprint=radius*pixels/max(1.,gl_Position.w);center=position;axes=radii;color=tint;opacity=density;vage=age;vseed=seed;}
