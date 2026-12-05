#version 430
#include "smoke_transmission.glsl"
in vec3 color;in float energy;in vec3 world_position;in float sprite_size;in float core_size;out vec4 fragColor;
void main(){float r=length((gl_PointCoord-.5)*sprite_size);float core=exp(-r*r/max(.12,core_size*core_size*.22));float halo=exp(-r*r/max(.3,core_size*core_size*2.));vec3 hot=mix(color,vec3(max(color.r,max(color.g,color.b))),.45);fragColor=vec4((hot*core*3.2+color*halo*.065)*energy*smokeTransmission(world_position),1);}
