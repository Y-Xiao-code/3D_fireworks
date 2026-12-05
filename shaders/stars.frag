#version 330
in vec2 offset;flat in float sigma;flat in vec3 tint;out vec4 fragColor;uniform float exposure;
uniform vec2 resolution;uniform vec2 moon_position;uniform float moon_size;uniform int moon_mask;
vec3 inverseAces(vec3 y){vec3 A=2.51-2.43*y,B=.03-.59*y;return (-B+sqrt(B*B+4.*A*.14*y))/(2.*A);}
float cdf(float x){float s=sign(x);x=abs(x)*.70710678;float t=1./(1.+.3275911*x);float e=1.-(((((1.061405429*t-1.453152027)*t)+1.421413741)*t-.284496736)*t+.254829592)*t*exp(-x*x);return .5*(1.+s*e);}
void main(){if(moon_mask==1 && length(gl_FragCoord.xy-vec2(moon_position.x,1.-moon_position.y)*resolution)<moon_size*resolution.y*.5+1.)discard;vec2 lo=(offset-.5)/sigma,hi=(offset+.5)/sigma;float coverage=(cdf(hi.x)-cdf(lo.x))*(cdf(hi.y)-cdf(lo.y));float peak=pow(cdf(.5/sigma)-cdf(-.5/sigma),2.);vec3 display=clamp(tint*coverage/max(.08,peak),0.,.95);fragColor=vec4(inverseAces(pow(display,vec3(2.2)))/exposure,coverage);}
