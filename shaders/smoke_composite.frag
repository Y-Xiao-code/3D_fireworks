#version 330
in vec2 uv;uniform sampler2D source;uniform sampler2D depth_moments;out vec4 fragColor;
void main(){ivec2 size=textureSize(source,0);vec2 p=uv*vec2(size)-.5;ivec2 base=ivec2(floor(p));vec2 fraction=fract(p);ivec2 nearest=clamp(ivec2(floor(p+.5)),ivec2(0),size-1);
 vec2 reference=texelFetch(depth_moments,nearest,0).rg;float referenceDepth=reference.x/max(.001,reference.y);float referenceAlpha=texelFetch(source,nearest,0).a;
 vec4 sum=vec4(0);float weights=0.;
 for(int y=0;y<2;y++)for(int x=0;x<2;x++){ivec2 at=clamp(base+ivec2(x,y),ivec2(0),size-1);vec2 moment=texelFetch(depth_moments,at,0).rg;vec4 sampleColor=texelFetch(source,at,0);
  float weight=(x==0?1.-fraction.x:fraction.x)*(y==0?1.-fraction.y:fraction.y);
  if(reference.y>.01&&moment.y>.01)weight*=exp(-abs(moment.x/moment.y-referenceDepth)/3.);
  else weight*=exp(-abs(sampleColor.a-referenceAlpha)*3.);
  sum+=sampleColor*weight;weights+=weight;
 }fragColor=sum/max(weights,.00001);}
