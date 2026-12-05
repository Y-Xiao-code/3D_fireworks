#version 330
in vec2 uv;out vec4 fragColor;uniform sampler2D scene;uniform sampler2D b0;uniform sampler2D b1;uniform sampler2D b2;uniform sampler2D b3;uniform float exposure;uniform float strength;
vec3 aces(vec3 x){return clamp((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0.,1.);}
void main(){vec3 s=texture(scene,uv).rgb;vec3 nearGlow=texture(b1,uv).rgb;vec3 farGlow=texture(b3,uv).rgb;vec3 c=s+strength*(texture(b0,uv).rgb*.45+nearGlow*.28+texture(b2,uv).rgb*.18+farGlow*.09);
 fragColor=vec4(pow(aces(c*exposure),vec3(1./2.2)),1);}
