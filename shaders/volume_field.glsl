uniform sampler3D density_noise;
uniform float noise_scale;
float volumeField(vec3 p,float age,float seed){
 vec3 q=p*noise_scale+vec3(seed*.037,seed*.071,seed*.019)+vec3(age*.018,-age*.025,age*.011);
 vec4 warp=texture(density_noise,q*.27);q+=(warp.gba-.5)*.65;
 vec4 n=texture(density_noise,q*.45);
 float shape=1.-dot(p,p)+(warp.g-.5)*1.25+(warp.b-.5)*.35;
 float structure=smoothstep(.18,.75,(n.r-.34)*2.6+n.b*.38-(1.-n.a)*.13);
 return smoothstep(0.,.42,shape)*(.08+.92*structure);
}
