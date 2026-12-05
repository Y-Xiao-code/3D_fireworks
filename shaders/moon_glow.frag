#version 330
in vec2 uv;out vec4 fragColor;
uniform vec2 resolution;uniform vec2 moon_position;uniform float moon_size;
uniform float radius_ratio;uniform float strength;uniform float exposure;
vec3 inverseAces(vec3 y){vec3 A=2.51-2.43*y,B=.03-.59*y;return (-B+sqrt(B*B+4.*A*.14*y))/(2.*A);}
void main(){float radius=moon_size*resolution.y*.5;float r=length((uv-vec2(moon_position.x,1.-moon_position.y))*resolution)/radius;
 if(r<=1.||r>=radius_ratio||strength<=0.){fragColor=vec4(0);return;}
 float x=(r-1.)/max(.1,radius_ratio-1.);
 float profile=.45*exp(-x*x/.012)+.40*exp(-x*x/.15)+.15*exp(-x*x/.50);
 profile*=smoothstep(0.,1.5/radius,r-1.)*(1.-smoothstep(.76,1.,x));
 vec3 display=vec3(.94,.97,1.)*strength*profile;
 fragColor=vec4(inverseAces(pow(clamp(display,0.,.7),vec3(2.2)))/exposure,0);
}
