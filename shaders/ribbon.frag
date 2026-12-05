#version 430
#include "smoke_transmission.glsl"
in vec3 color;in float crossline;in float alpha;in vec3 world_position;out vec4 fragColor;
void main(){float profile=exp(-crossline*crossline*2.5);fragColor=vec4(color*alpha*profile*smokeTransmission(world_position),1);}
