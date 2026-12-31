extends "res://friches/sites/chemins/veillee.gd"
## The bench of Haut-Val: the same way of sitting as by the fires, on a seat that walks. The time goes by at
## its own pace here, and one stays as long as one likes.

func _process(delta: float) -> void:
	if age < 0.0 or game == null:
		return
	age += delta
	if leaving >= 0.0:
		leaving += delta
	if game.hunting or game.player.state in ["down", "fainted"]:
		rise()
	var k := smoothstep(0.0, DOWN, age) * (1.0 - smoothstep(0.0, 0.9, leaving))
	turn = turn.lerp(wish, 1.0 - exp(-delta * 7.0))
	var here := seat
	here.basis = Basis(Vector3.UP, turn.x) * seat.basis * Basis(Vector3.RIGHT, turn.y)
	here.origin.y += 0.006 * sin(age * 1.4)
	var stand: Transform3D = Transform3D(game.cam.global_basis, game.cam.global_position)
	eye.global_transform = stand.interpolate_with(here, k)
	eye.fov = lerpf(fov, 64.0, k)
	if leaving > 0.95:
		over()
		return
	if leaving < 0.0 and age > DOWN:
		game.player.hp = minf(game.player.hp + delta * 3.0, game.player.max_hp)
	tell(delta)
	hint.modulate.a = k * smoothstep(3.0, 5.0, age) * (1.0 - smoothstep(9.0, 12.0, age))
