extends RefCounted
## Colour grading of Les Friches: a 3D lookup table applied by the environment after
## tonemapping, so it costs nothing per frame. Lifted blue-grey shadows, warm ivory lights,
## greens kept lush and natural, a soft shoulder instead of clipped whites.

const SIZE := 25


static func build() -> ImageTexture3D:
	var slices: Array[Image] = []
	for b in SIZE:
		var data := PackedByteArray()
		data.resize(SIZE * SIZE * 3)
		var i := 0
		for g in SIZE:
			for r in SIZE:
				var c := grade(Vector3(r, g, b) / float(SIZE - 1))
				data[i] = clampi(roundi(c.x * 255.0), 0, 255)
				data[i + 1] = clampi(roundi(c.y * 255.0), 0, 255)
				data[i + 2] = clampi(roundi(c.z * 255.0), 0, 255)
				i += 3
		slices.append(Image.create_from_data(SIZE, SIZE, false, Image.FORMAT_RGB8, data))
	var tex := ImageTexture3D.new()
	tex.create(Image.FORMAT_RGB8, SIZE, SIZE, SIZE, false, slices)
	return tex


## Display-referred colour in, display-referred colour out.
static func grade(c: Vector3) -> Vector3:
	var lum := c.dot(Vector3(0.2126, 0.7152, 0.0722))
	# How green is this pixel (0 for greys and warm tones)?
	var other := maxf(c.x, c.z)
	var green := clampf((c.y - other) / maxf(c.y, 0.001) * 2.2, 0.0, 1.0)
	c = c.lerp(Vector3(lum, lum, lum), -0.06 * green)
	c.x += 0.012 * green * lum            # a breath of olive, the plants are photographs already
	c.z += 0.012 * green
	# Vivid blues (sky) are calmed too, but reds and golds keep their voice.
	var blue := clampf((c.z - maxf(c.x, c.y)) / maxf(c.z, 0.001) * 2.0, 0.0, 1.0)
	c = c.lerp(Vector3(lum, lum, lum), 0.02 * blue)
	# Split toning.
	var shadow := pow(1.0 - lum, 3.0)
	var light := smoothstep(0.45, 1.0, lum)
	c += Vector3(0.008, 0.014, 0.022) * shadow
	c += Vector3(0.016, 0.006, -0.020) * light
	# Gentle S-curve around the midtones with a soft shoulder.
	for k in 3:
		var v: float = clampf(c[k], 0.0, 1.0)
		# Contrast in the lights, open shadows.
		c[k] = lerpf(v, v * v * (3.0 - 2.0 * v), 0.22 + 0.26 * smoothstep(0.15, 0.6, v))
	return c
