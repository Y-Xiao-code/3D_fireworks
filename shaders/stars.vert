#version 330
uniform vec2 resolution;in vec2 position;in float diameter;in vec3 color;
in vec4 scintillation;in vec4 noise_properties;uniform float time;uniform float brightness_scale;
out vec2 offset;flat out float sigma;flat out vec3 tint;
float hash(float x){return fract(sin(x*12.9898)*43758.5453);}
float noise(float x,float seed){float i=floor(x),f=fract(x);return mix(hash(i+seed),hash(i+1.+seed),f*f*(3.-2.*f))*2.-1.;}
void main(){vec2 q=vec2((gl_VertexID&1)==0?-1.:1.,gl_VertexID<2?-1.:1.);offset=q*max(3.,diameter*1.5);gl_Position=vec4(position*2.-1.+offset*2./resolution,0,1);sigma=diameter*.4247;
 float t=time*scintillation.z,phase=scintillation.w;
 float wave=(.55*sin(t*6.283185+phase)+.25*sin(t*14.4513+phase*2.17)+.35*noise(t*.83,noise_properties.x))/1.15;
 float pulse=noise_properties.y*pow(max(0.,noise(t*.37,noise_properties.x+71.)),6.)*.55;
 float factor=clamp(1.+wave*(scintillation.y-1.)+pulse,scintillation.x,scintillation.y);
 tint=color*brightness_scale*factor;
}
