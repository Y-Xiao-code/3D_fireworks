#version 330
in vec2 uv;uniform vec3 bottom;uniform vec3 top;out vec4 fragColor;
uniform sampler2D moon_map;uniform int moon_enabled;uniform vec2 moon_position;uniform vec2 resolution;
uniform float moon_size;uniform float moon_brightness;uniform float moon_glow;uniform float exposure;
vec3 inverseAces(vec3 y){vec3 A=2.51-2.43*y,B=.03-.59*y;return (-B+sqrt(B*B+4.*A*.14*y))/(2.*A);}
void main(){vec3 display=mix(top,bottom,pow(1.-uv.y,1.8));
 if(moon_enabled==1){vec2 p=(uv-vec2(moon_position.x,1.-moon_position.y))*resolution/(moon_size*resolution.y*.5);float r=length(p);
  float aa=2./(moon_size*resolution.y);float coverage=1.-smoothstep(1.-aa,1.+aa,r);
  if(r<1.+aa){vec3 normal=vec3(p,sqrt(max(0.,1.-dot(p,p))));vec2 lunar=vec2(.5+atan(normal.x,normal.z)/6.2831853,.5-asin(clamp(normal.y,-1.,1.))/3.14159265);
   vec3 albedo=texture(moon_map,lunar).rgb;float grey=dot(albedo,vec3(.2126,.7152,.0722));float limb=.75+.25*pow(normal.z,.3);display=mix(display,vec3(grey)*moon_brightness*limb,coverage);}
  display+=vec3(.9,.94,1.)*moon_glow*exp(-max(0.,r-1.)*6.)*smoothstep(.97,1.05,r);
 }fragColor=vec4(inverseAces(pow(clamp(display,0.,.95),vec3(2.2)))/exposure,0);}
