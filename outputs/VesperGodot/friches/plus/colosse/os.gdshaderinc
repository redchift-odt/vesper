// The bones of the Berce-Colline: three rows of a matrix each, from the resting body to the torso (marche.gd).
// CUSTOM0: four bones, CUSTOM1: their weights.
uniform vec4 bones[72];

mat4 skin_rows(vec4 which, vec4 share) {
	mat4 r = mat4(vec4(0.0), vec4(0.0), vec4(0.0), vec4(0.0));
	float sum = 0.0;
	for (int i = 0; i < 4; i++) {
		if (share[i] > 0.001) {
			int k = int(which[i] * 255.0 + 0.5) * 3;
			r[0] += bones[k] * share[i];
			r[1] += bones[k + 1] * share[i];
			r[2] += bones[k + 2] * share[i];
			sum += share[i];
		}
	}
	return r * (1.0 / max(sum, 0.001));
}
