// The blue of distance: over hundreds of metres colours lose their warmth and their contrast.
// The haze itself belongs to light.gd; this only keeps far slopes and far trees in the same air.
vec3 through_air(vec3 color, float far) {
	float air = 1.0 - exp(-max(far - 140.0, 0.0) / 900.0);
	float grey = dot(color, vec3(0.2126, 0.7152, 0.0722));
	return mix(color, vec3(0.56, 0.80, 1.22) * (grey * 0.75 + 0.022), air * 0.78);
}
