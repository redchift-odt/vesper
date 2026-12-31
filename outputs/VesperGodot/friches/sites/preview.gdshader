shader_type spatial;
// Plain ground of the site preview: scanned layers chosen by region, slope and roads. No grass.
uniform sampler2DArray skin : source_color, filter_linear_mipmap_anisotropic, repeat_enable;   // meadow path moss rock mud leaves asphalt
uniform sampler2D regions : filter_linear;
uniform sampler2D regions2 : filter_linear;
uniform sampler2D ways : filter_linear;
varying vec3 at;
void vertex() { at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
vec3 layer(float k, float size) { return texture(skin, vec3(at.xz / size, k)).rgb; }
void fragment() {
	vec2 uv = (at.xz + 1024.0) / 2048.0;
	vec4 a = texture(regions, uv);
	vec4 b = texture(regions2, uv);
	vec4 w = texture(ways, uv);
	vec3 c = layer(0.0, 2.6);
	c = mix(c, layer(5.0, 2.2), smoothstep(0.3, 0.8, a.g) * 0.8);
	c = mix(c, layer(4.0, 2.8), smoothstep(0.3, 0.9, a.b) * 0.5);
	c = mix(c, layer(1.0, 2.4) * vec3(1.5, 1.4, 1.15), smoothstep(0.4, 0.9, a.a) * smoothstep(4.0, 1.0, at.y));
	c = mix(c, layer(1.0, 2.4) * vec3(1.05, 0.8, 0.62), smoothstep(0.3, 0.9, b.g) * 0.7);
	c = mix(c, layer(3.0, 4.0), w.a);
	c = mix(c, layer(1.0, 2.4), w.g * 0.85);
	c = mix(c, layer(6.0, 3.2), w.r * 0.8);
	c = mix(c, layer(4.0, 2.8) * 0.7, smoothstep(-0.9, -1.8, at.y));
	ALBEDO = c;
	ROUGHNESS = 0.92;
	SPECULAR = 0.25;
}
