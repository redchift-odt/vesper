// How a leaf takes the light, near (leaf.gdshaderinc) and far (impostor.gdshader): a thin screen. What falls on
// its back comes out in front, yellower, and blazes when one looks towards the sun.
// The including shader sets `glass` (how much goes through) and `shelter` (occlusion inside the crown).
varying float glass;
varying float shelter;
varying float shine_share;

void light() {
	float facing = dot(NORMAL, LIGHT);
	float lit = ATTENUATION;
	if (LIGHT_IS_DIRECTIONAL) {
		// Light that has bounced from leaf to leaf reaches where the sun itself does not.
		lit = mix(lit, 1.0, 0.10 * shelter);
	}
#ifdef FAR_CROWN
	// No shadow map reaches the trees of the distance: the crown shades its own far side and its hollows.
	lit *= mix(own_shade, 1.0, smoothstep(-0.45, 0.45, facing)) * mix(0.08, 1.0, smoothstep(0.22, 0.90, shelter));
#endif
	float front = clamp((facing + 0.25) / 1.25, 0.0, 1.0);
	float back = clamp((0.35 - facing) / 1.35, 0.0, 1.0);
	float toward = max(dot(-VIEW, LIGHT), 0.0);
	vec3 through = vec3(0.74, 1.12, 0.46) * back * (0.62 + 1.25 * toward * toward * toward) * glass * mix(0.45, 1.0, shelter);
	DIFFUSE_LIGHT += LIGHT_COLOR / PI * lit * (front + through);
	float shine = pow(max(dot(NORMAL, normalize(VIEW + LIGHT)), 0.0), mix(48.0, 9.0, ROUGHNESS));
	SPECULAR_LIGHT += LIGHT_COLOR / PI * lit * shine * SPECULAR_AMOUNT * 0.10 * shine_share * (1.3 - ROUGHNESS);
}
