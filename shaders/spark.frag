#version 430
#include "smoke_transmission.glsl"
in vec3 color;in float energy;in vec3 world_position;out vec4 fragColor;
void main(){float r=length(gl_PointCoord*2.-1.);float core=2.*exp(-r*r*6.);float halo=.055*exp(-r*r*2.);fragColor=vec4(color*(core+halo)*energy*smokeTransmission(world_position),1);}
