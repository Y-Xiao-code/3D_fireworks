#version 330
uniform vec2 resolution;in vec2 position;in float diameter;in vec3 color;
out vec2 offset;flat out float sigma;flat out vec3 tint;
void main(){vec2 q=vec2((gl_VertexID&1)==0?-1.:1.,gl_VertexID<2?-1.:1.);offset=q*max(3.,diameter*1.5);gl_Position=vec4(position*2.-1.+offset*2./resolution,0,1);sigma=diameter*.4247;tint=color;}
