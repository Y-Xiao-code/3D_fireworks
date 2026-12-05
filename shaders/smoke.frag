#version 430
#include "volume_field.glsl"
in vec3 world;flat in vec3 center;flat in vec3 axes;flat in vec3 color;flat in float opacity;flat in float vage;flat in float vseed;
flat in float footprint;
uniform int steps;uniform float extinction;uniform float scattering;uniform float shadow_strength;uniform float light_intensity;uniform int light_count;
uniform float fog_near;uniform float fog_spacing;
struct Light{vec4 position;vec4 color;};layout(std430,binding=4) readonly buffer Lights{Light lights[];};
layout(std430,binding=9) readonly buffer FlashLights{Light flashes[];};
layout(location=0) out vec4 fragColor;layout(location=1) out vec4 optical0;layout(location=2) out vec4 optical1;layout(location=3) out vec4 optical2;layout(location=4) out vec4 optical3;layout(location=5) out vec4 optical4;layout(location=6) out vec4 optical5;
layout(location=7) out vec2 depthMoment;
vec3 incident(vec3 point,vec3 p,vec3 ray){
 vec3 sum=vec3(.0010);for(int k=0;k<12;k++){if(k>=light_count)break;Light l=lights[k];vec3 delta=l.position.xyz-point;float d2=dot(delta,delta);vec3 dir=delta*inversesqrt(max(.01,d2));
  // Integrate toward the actual light, clipped to this ellipsoid's exit distance.
  vec3 offset=dir/axes;float qa=dot(offset,offset),qb=dot(p,offset);float exitDistance=(-qb+sqrt(max(0.,qb*qb-qa*(dot(p,p)-1.69))))/qa;
  float segment=min(sqrt(d2),exitDistance);float optical=0.;
  for(int j=0;j<3;j++)optical+=volumeField(p+offset*segment*(float(j)+.5)/3.,vage,vseed)*segment/3.*opacity*extinction;
  float shadow=exp(-optical*shadow_strength);float mu=dot(dir,-ray);float phase=.65+.35*pow(max(0.,mu),2.);
  vec3 hue=mix(vec3(dot(l.color.rgb,vec3(.2126,.7152,.0722))),l.color.rgb,.38);
  sum+=hue*l.position.w/(1.+d2*.035)*shadow*phase*light_intensity;
 }
 for(int k=0;k<8;k++){Light l=flashes[k];if(l.position.w<.0001)continue;vec3 delta=l.position.xyz-point;float d2=dot(delta,delta);sum+=l.color.rgb*l.position.w/(1.+d2*.35)*exp(-opacity*extinction*.4)*.15;}
 return sum*color*scattering;
}
void main(){vec3 eye=vec3(0,12,65);vec3 ray=normalize(world-eye);vec3 o=(eye-center)/axes,d=ray/axes;float A=dot(d,d),B=dot(o,d),C=dot(o,o)-1.69;float disc=B*B-A*C;
 if(disc<=0.)discard;float start=max(0.,(-B-sqrt(disc))/A),finish=(-B+sqrt(disc))/A;
 int count=clamp(int(float(steps)*clamp((finish-start)/6.,.35,1.)*clamp(opacity*3.,.4,1.)*clamp(footprint/45.,.4,1.)),16,96);float ds=(finish-start)/float(count);float trans=1.;vec3 radiance=vec3(0);float bins[24];for(int b=0;b<24;b++)bins[b]=0.;depthMoment=vec2(0);
 // Lighting changes on a coarser scale than density. Cache three shadowed probes per ray.
 vec3 pa=eye+ray*mix(start,finish,.12),pb=eye+ray*mix(start,finish,.5),pc=eye+ray*mix(start,finish,.88);
 vec3 la=incident(pa,(pa-center)/axes,ray),lb=incident(pb,(pb-center)/axes,ray),lc=incident(pc,(pc-center)/axes,ray);
 // Midpoint samples stay stable between frames; subpixel MSAA resolves the sparks separately.
 for(int i=0;i<96;i++){if(i>=count)break;float distance=start+(float(i)+.5)*ds;vec3 point=eye+ray*distance;vec3 p=(point-center)/axes;float rho=volumeField(p,vage,vseed)*opacity;
  if(rho<.002)continue;float tau=rho*ds*extinction;float a=1.-exp(-tau);float f=(distance-start)/(finish-start);vec3 illumination=f<.5?mix(la,lb,clamp((f-.12)/.38,0.,1.)):mix(lb,lc,clamp((f-.5)/.38,0.,1.));radiance+=trans*a*illumination;trans*=1.-a;
  depthMoment+=vec2(distance,1.)*tau;int b=int(ceil((distance-fog_near)/fog_spacing));if(b<24)bins[max(0,b)]+=tau;
  if(trans<.015)break;
 }
 for(int b=1;b<24;b++)bins[b]+=bins[b-1];
 optical0=vec4(bins[0],bins[1],bins[2],bins[3]);optical1=vec4(bins[4],bins[5],bins[6],bins[7]);optical2=vec4(bins[8],bins[9],bins[10],bins[11]);optical3=vec4(bins[12],bins[13],bins[14],bins[15]);optical4=vec4(bins[16],bins[17],bins[18],bins[19]);optical5=vec4(bins[20],bins[21],bins[22],bins[23]);fragColor=vec4(radiance,1.-trans);
}
