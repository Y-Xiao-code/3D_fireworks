#version 330
in vec2 uv;out vec4 fragColor;uniform sampler2D sky;uniform float time;uniform float twinkle;
void main(){vec4 s=texture(sky,uv);float variation=1.+twinkle*(sin(time*.31+uv.x*73.+uv.y*51.)*.65+sin(time*.137+uv.y*83.)*.35)*min(1.,s.a*3.);fragColor=vec4(s.rgb*variation,1);}
