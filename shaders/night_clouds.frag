#version 430
in vec2 uv;layout(location=0) out vec4 fragColor;layout(location=1) out vec2 depthMoment;uniform mat4 inverse_vp;uniform sampler3D density_noise;uniform float time;uniform float cloud_density;uniform float wind;uniform int steps;uniform vec2 moon_position;uniform float moonlight;uniform float ambient;uniform float extinction;uniform int count;uniform float thickness;uniform float altitude;uniform float shadow_strength;uniform int light_count;
struct Light{vec4 position;vec4 color;};layout(std430,binding=4) readonly buffer Lights{Light lights[];};layout(std430,binding=9) readonly buffer FlashLights{Light flashes[];};
uniform float coverage_scale;uniform float noise_scale;uniform int octaves;uniform float scattering;uniform float moon_scattering;
uniform mat4 vp;uniform vec2 resolution;uniform float moon_size;uniform float protection_radius;uniform int moon_guard;
float field(vec3 p,int k){vec3 q=p*noise_scale+vec3(float(k)*.73,time*.0008,0);vec3 warp=texture(density_noise,q*.47).gba-.5;vec4 n=texture(density_noise,q+warp*.4);float fbm=mix(n.g,n.r,float(octaves-1)/3.);return smoothstep(.43,.68,fbm*.8+n.b*.35);}
float density(vec3 p,vec3 axes,int k){vec3 q=p/axes;return field(p,k)*smoothstep(0.,.5,1.-dot(q,q))*cloud_density;}
void main(){vec4 farPoint=inverse_vp*vec4(uv*2.-1.,1,1);vec3 eye=vec3(0,12,65),ray=normalize(farPoint.xyz/farPoint.w-eye);float trans=1.;vec3 light=vec3(0);depthMoment=vec2(0);
 vec4 moonPoint=inverse_vp*vec4(moon_position.x*2.-1.,(1.-moon_position.y)*2.-1.,1,1);vec3 moonDirection=normalize(moonPoint.xyz/moonPoint.w-eye);float g=.82;float phase=pow((1.-g)*(1.-g)/max(.001,1.+g*g-2.*g*dot(ray,moonDirection)),1.5);
 float protection=1.;if(moon_guard==1){float r=length((uv-vec2(moon_position.x,1.-moon_position.y))*resolution)/(moon_size*resolution.y*.5);protection=smoothstep(protection_radius,protection_radius+1.2,r);}
 for(int k=0;k<5;k++){if(k>=count)break;
  vec3 center=vec3(-72.+float(k)*47.+sin(float(k)*5.)*12.+time*wind*(.7+float(k)*.1),altitude+sin(float(k)*2.4)*16.,-86.-float(k%2)*20.);
  vec3 axes=vec3((23.+float(k%3)*5.)*coverage_scale,thickness*(1.+float(k%2)*.4),12.);
  if(moon_guard==1){vec3 moonAtDepth=eye+moonDirection*((center.z-eye.z)/min(-.001,moonDirection.z));float worldRadius=max(1.,(vp*vec4(center,1)).w)*.4452287*moon_size*protection_radius;
   float influence=1.-smoothstep(.60,1.5,abs(center.x-moonAtDepth.x)/(axes.x+worldRadius));float side=center.y>=moonAtDepth.y?1.:-1.;float shift=max(0.,axes.y+worldRadius*1.35-abs(center.y-moonAtDepth.y));center.y+=side*shift*influence;}
  vec3 o=(eye-center)/axes,d=ray/axes;float a=dot(d,d),b=dot(o,d),disc=b*b-a*(dot(o,o)-1.);
  if(disc<=0.)continue;float lo=max(0.,(-b-sqrt(disc))/a),hi=(-b+sqrt(disc))/a;if(hi<=lo)continue;float ds=(hi-lo)/float(steps);
  for(int i=0;i<96;i++){if(i>=steps)break;float distance=lo+(float(i)+.5)*ds;vec3 world=eye+ray*distance;float rho=density(world-center,axes,k)*protection;if(rho<.001)continue;
   float tau=rho*ds*extinction;float alpha=1.-exp(-tau);float optical=0.;for(int j=0;j<3;j++)optical+=density(world-center+moonDirection*(float(j)*3.+1.5),axes,k)*3.*extinction;
   float shadow=exp(-optical*shadow_strength);vec3 lighting=vec3(.72,.8,1.)*ambient+vec3(.91,.95,1.)*moonlight*phase*shadow*moon_scattering;
   for(int l=0;l<12;l++){if(l>=light_count)break;Light a=lights[l];vec3 delta=a.position.xyz-world;lighting+=a.color.rgb*a.position.w/(1.+dot(delta,delta)*.01)*.006;}
   for(int l=0;l<8;l++){Light a=flashes[l];if(a.position.w<.0001)continue;vec3 delta=a.position.xyz-world;lighting+=a.color.rgb*a.position.w/(1.+dot(delta,delta)*.015)*.003;}
   depthMoment+=vec2(distance,1.)*tau;
   light+=trans*alpha*lighting*scattering;trans*=1.-alpha;if(trans<.03)break;
  }
 }fragColor=vec4(light,1.-trans);}
