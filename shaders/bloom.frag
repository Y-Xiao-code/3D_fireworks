#version 330
in vec2 uv;out vec4 fragColor;uniform sampler2D source;uniform vec2 texel;uniform int extract;
void main(){vec3 c=texture(source,uv).rgb*.2;for(int i=0;i<4;i++){vec2 d=vec2((i&1)==0?-1.:1.,(i&2)==0?-1.:1.)*texel;c+=texture(source,uv+d).rgb*.2;}if(extract==1)c=max(c-.85,0.);fragColor=vec4(c,1);}
