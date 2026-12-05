#version 330
in vec2 uv;out vec4 fragColor;uniform sampler2D sky;
void main(){fragColor=vec4(texture(sky,uv).rgb,1);}
