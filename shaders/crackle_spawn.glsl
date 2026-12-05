// Runs once in the existing mother-particle integrator, after its current XYZ update.
layout(std430,binding=5) buffer CrackMeta{vec4 crack_meta[];};
layout(std430,binding=6) buffer MicroParticles{Particle micro[];};
struct CrackBucket{int count;int x;int y;int z;int energy;int first_tick;int last_tick;int debris;};
layout(std430,binding=7) buffer CrackEvents{CrackBucket crack_events[];};
uniform int crack_fragments;uniform float crack_strength;
uniform int micro_stride;uniform float crack_range;uniform float velocity_inheritance;uniform float flash_gain;uniform float crack_detail;
float crandom(float seed){return fract(sin(seed*12.9898+78.233)*43758.5453);}
void crackle(uint id,inout Particle q){
 vec4 meta=crack_meta[id];if(meta.y<.5||meta.x<0.||q.p.w<meta.x||q.p.w>=q.v.w*.95)return;
 int base=int(meta.z)*micro_stride;float seed=q.m.y+meta.w*91.37;float roll=crandom(seed+10.);int tier=roll<.18?0:roll<.80?1:roll<.97?2:3;
 float radiusTier=tier==0?.85:tier==1?1.1:tier==2?1.5:1.9;
 float intensity=(tier==0?.75:tier==1?1.:tier==2?1.35:1.7)*(.9+crandom(seed)*.2)*crack_strength;
 float motherPeak=max(q.c.r,max(q.c.g,q.c.b));float peakGain=clamp(flash_gain*(tier==0?.8:tier==1?1.:tier==2?1.15:1.3),2.,4.);
 vec3 hot=mix(vec3(1.,.91,.75),q.c.rgb/max(.001,motherPeak),.08)*motherPeak*peakGain*crack_strength;Particle flash;
 float flashLife=tier==0?.05+crandom(seed+1.)*.03:tier==1?.06+crandom(seed+1.)*.035:tier==2?.075+crandom(seed+1.)*.04:.10+crandom(seed+1.)*.02;
 flash.p=vec4(q.p.xyz,0);flash.v=vec4(q.v.xyz,flashLife);flash.c=vec4(hot,q.c.w);flash.m=vec4(.095,q.m.y,11,float(tick));micro[base]=flash;
 int amount=tier==0?16+int(crandom(seed+2.)*5.):tier==1?crack_fragments+int(crandom(seed+2.)*13.)-6:tier==2?int(float(crack_fragments)*1.65+.5)+int(crandom(seed+2.)*17.)-8:int(float(crack_fragments)*2.35)+int(crandom(seed+2.)*17.)-8;
 amount=clamp(int(float(amount)*crack_detail),8,64);
 // Alternate debris banks: >=0.64 s before reuse exceeds the 0.55 s maximum life.
 int debrisBase=base+1+(int(meta.w)&1)*64;
 for(int j=1;j<=64;j++){if(j>amount)break;float s=seed+float(j)*17.13;
  vec3 dir=vec3(crandom(s)*2.-1.,crandom(s+1.)*2.-1.,crandom(s+2.)*2.-1.);dir=normalize(dir*vec3(1.,.7+crandom(seed+11.)*.5,.6+crandom(seed+12.)*.6)+vec3(.0001));
  float oldLife=.08+crandom(s+4.)*.20,oldDrag=1.3+crandom(s+6.)*.8,oldSpeed=.4+crandom(s+3.)*.85;
  float localRadius=oldSpeed*(1.-exp(-oldDrag*oldLife))/oldDrag*crack_range*radiusTier;
  float life=.18+crandom(s+4.)*(tier==0?.14:.22)+(tier==2?.10:tier==3?.15:0.);float drag=.9+crandom(s+6.)*.65;
  float speed=localRadius*drag/max(.001,1.-exp(-drag*life));
  Particle child;child.p=vec4(q.p.xyz,0);child.v=vec4(q.v.xyz*velocity_inheritance+dir*speed,life);
  child.c=vec4(mix(vec3(5.,3.9,2.1),q.c.rgb,.22)*(.65+crandom(s+5.)*.7)*intensity,drag);
  child.m=vec4(.022+crandom(s+7.)*.02,s,12,float(tick));micro[debrisBase+j-1]=child;
 }
 int bucket=clamp(int((q.p.x+40.)/20.),0,3)+4*int(q.p.y>22.);
 atomicAdd(crack_events[bucket].count,1);atomicAdd(crack_events[bucket].x,int(q.p.x*1024.));atomicAdd(crack_events[bucket].y,int(q.p.y*1024.));atomicAdd(crack_events[bucket].z,int(q.p.z*1024.));
 atomicAdd(crack_events[bucket].energy,int(intensity*1000.));atomicMin(crack_events[bucket].first_tick,tick);atomicMax(crack_events[bucket].last_tick,tick);atomicAdd(crack_events[bucket].debris,amount);
 meta.y-=1.;meta.w+=1.;meta.x=q.p.w+max(.32,q.v.w*(.09+crandom(seed+8.)*.08));if(meta.x>=q.v.w*.95)meta.y=0.;crack_meta[id]=meta;
 if(meta.y<.5 && crandom(seed+9.)>.82)q.v.w=min(q.v.w,q.p.w+.07);
}
