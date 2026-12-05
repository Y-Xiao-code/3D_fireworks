#version 330
in vec2 uv;out vec4 fragColor;uniform sampler2D source;
void main(){fragColor=texture(source,uv);}
