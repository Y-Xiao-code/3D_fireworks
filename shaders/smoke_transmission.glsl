uniform sampler2D optical0;uniform sampler2D optical1;uniform sampler2D optical2;uniform sampler2D optical3;uniform sampler2D optical4;uniform sampler2D optical5;
uniform vec2 render_resolution;uniform int fog_enabled;uniform float fog_near;uniform float fog_spacing;
float opticalBin(int b,vec2 uv){
 if(b<0)return 0.;b=min(b,23);int group=b/4;vec4 q;
 if(group==0)q=texture(optical0,uv);else if(group==1)q=texture(optical1,uv);else if(group==2)q=texture(optical2,uv);else if(group==3)q=texture(optical3,uv);else if(group==4)q=texture(optical4,uv);else q=texture(optical5,uv);
 return q[b%4];
}
float smokeTransmission(vec3 world){
 if(fog_enabled==0)return 1.;float d=length(world-vec3(0,12,65));float z=(d-fog_near)/fog_spacing;int b=int(floor(z));vec2 uv=gl_FragCoord.xy/render_resolution;
 float tau=mix(opticalBin(b,uv),opticalBin(b+1,uv),fract(z));return exp(-max(0.,tau));
}
