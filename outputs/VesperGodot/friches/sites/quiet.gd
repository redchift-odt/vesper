extends RefCounted
## Stands in for flora.gd in the preview when plants are switched off: accepts every call, grows nothing.
var materials := {}
var anchors: Array[Vector3] = []
var trees: Array[Vector3] = []
var planted: Array[Vector3] = []
var layers: Array = []
var followers: Array[ShaderMaterial] = []
func upright(p: Vector3, s: float, yaw := 0.0) -> Transform3D: return Transform3D(Basis(Vector3.UP, yaw).scaled(Vector3.ONE * s), p)
func settled(x: float, z: float, s: float, _sink := 0.0) -> Transform3D: return upright(Vector3(x, 0.0, z), s)
func tree(_p, _s, _giant := false, _ground := true) -> void: pass
func bush(_p, _s) -> void: pass
func strand(_top, _length, _out) -> void: pass
func curtain(_top, _out, _width, _length) -> void: pass
func roof_garden(_center, _half_x, _half_z, _frame, _rich) -> void: pass
func ivy_carpet(_center, _out, _width, _height) -> void: pass
func wall_ivy(_center, _out, _width, _height) -> void: pass
func trunk_ivy(_base, _radius, _height) -> void: pass
func seed_plant(_name, _x, _z, _s) -> void: pass
func drift(_name, _x, _z, _radius, _count, _lo, _hi) -> void: pass
func flush(_parent) -> void: pass
