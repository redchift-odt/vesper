// Relief of the great map for every shader: height and normal anywhere, even past its edge, where the
// hills go on mirrored and the shores sink into the open sea.
uniform sampler2D heights : filter_linear, repeat_disable;       // terrain height, metres, one sample per metre
uniform sampler2D relief : filter_linear_mipmap, repeat_disable; // normals of the same grid
uniform float half_size = 1024.0;

float land_height(vec2 p) {
	vec2 q = clamp(p, vec2(-half_size), vec2(half_size));
	float size = 2.0 * half_size + 1.0;
	float h = textureLod(heights, (q + half_size + 0.5) / size, 0.0).r;
	vec2 past = p - q;
	if (past.x != 0.0 || past.y != 0.0) {
		float hills = textureLod(heights, (clamp(q - past, vec2(-half_size), vec2(half_size)) + half_size + 0.5) / size, 0.0).r;
		float sea = 1.0 - smoothstep(-1.6, 10.0, h);
		h = mix(hills, -22.0, sea * smoothstep(0.0, 70.0, length(past)));
	}
	return h;
}

// lod < 0: let the graphics card choose (fragment shaders only).
vec3 land_normal(vec2 p, float lod) {
	vec2 q = clamp(p, vec2(-half_size), vec2(half_size));
	vec2 past = p - q;
	vec2 uv = (q - past + half_size + 0.5) / (2.0 * half_size + 1.0);
	vec3 n = textureLod(relief, uv, max(lod, 0.0)).rgb * 2.0 - 1.0;
	n = vec3(n.x, n.z, -n.y);
	n.xz *= vec2(past.x != 0.0 ? -1.0 : 1.0, past.y != 0.0 ? -1.0 : 1.0);
	return normalize(n);
}

// Which flower owns a part of the meadows (meadow.gd): poppy, daisy, cornflower, meadowsweet, gazania.
vec3 petals_of(float owner) {
	if (owner > 0.2) {
		return vec3(0.40, 0.026, 0.016);
	}
	if (owner > 0.07) {
		return vec3(0.38, 0.37, 0.31);
	}
	if (owner > -0.07) {
		return vec3(0.070, 0.100, 0.42);
	}
	return owner > -0.2 ? vec3(0.35, 0.33, 0.23) : vec3(0.42, 0.17, 0.014);
}
