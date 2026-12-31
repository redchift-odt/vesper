extends RefCounted
## Every picture of the valley, made ready for the graphics card: read, mipmapped, then squeezed into the blocks
## the card samples directly. Four to eight times less video memory than plain pixels, for the same look.
##   COLOR   colours, masks: BC1, or BC3 when the alpha counts. A few milliseconds.
##   NORMAL  directions whose blue the shader does not need: BC5, a full channel for x and for y.
##   FINE    what is seen everywhere, stone, soil, wood, and the pictures that carry a direction and a roughness
##           together: BC7, the most faithful. Slow to compute, so the result is kept in user://images, once and
##           for all; friches.gd has them all made at the first launch.
##   PLAIN   small data, skies, drawings of the interface: left as they are.
## Without a graphics card (checks) or without those blocks, pictures stay plain: nothing else changes.

enum { AUTO, COLOR, NORMAL, FINE, PLAIN }
const HOME := "user://images/"
const EDITION := 1                     # raise it when the way of squeezing changes: the old files are then ignored
const FOLDERS := ["walls", "works", "village", "village/props", "camp", "props", "ground", "wilds", "wilds/objets", "pistes"]
const OTHERS := ["res://friches/tex/beasts/chouette_plumes.webp", "res://surfaces/brown_leather_nor_gl.jpg", "res://surfaces/brown_leather_Diffuse.jpg"]
const BARE := ["noise.png", "leaf.png", "strands.webp", "shell.png", "lanes.png", "crowns.png"]

static var blocks := -1                # bit 1: BC1 to BC5, bit 2: BC7
static var most := 0                   # the widest a picture may be (0: no limit); set by the quality, before anything is read


static func able(bit: int) -> bool:
	if blocks < 0:
		blocks = 0
		if DisplayServer.get_name() != "headless":
			blocks = (1 if RenderingServer.has_os_feature("s3tc") else 0) | (2 if RenderingServer.has_os_feature("bptc") else 0)
	return blocks & bit != 0


## What a file holds, by its name.
static func kind_of(path: String) -> int:
	var file := path.get_file()
	if file in BARE or "/sky/" in path or "/vues/" in path or file.begins_with("lampes_"):
		return PLAIN
	if path in OTHERS or path.get_base_dir().trim_prefix("res://friches/tex/") in FOLDERS:
		return FINE
	var name := file.get_basename()
	return NORMAL if name.ends_with("_n") or name.ends_with("_normal") or name.ends_with("_nor_gl") else COLOR


## The picture, with its mipmaps, ready for ImageTexture or Texture2DArray. Any thread may call this.
## stacked: one layer of an array, all of them in the same format. side: never wider than that.
static func read(path: String, kind := AUTO, stacked := false, side := 0) -> Image:
	if kind == AUTO:
		kind = kind_of(path)
	var keep := kind == FINE and able(2)
	if keep:
		var kept := recall(path)
		if kept:
			return trim(kept, side)
	var image := Image.load_from_file(path)
	if image == null or image.is_empty():
		return null
	if stacked:
		image.convert(Image.FORMAT_RGBA8)
	image.generate_mipmaps(kind == NORMAL)
	squeeze(image, kind, stacked)
	if keep and image.is_compressed():
		remember(path, image)
	return image if kind == PLAIN else trim(image, side)


## The wide pictures without their finest levels: a quarter of the memory for each one less.
static func trim(image: Image, side := 0) -> Image:
	var limit := side if side > 0 and (most == 0 or side < most) else most
	while limit > 0 and image.has_mipmaps() and maxi(image.get_width(), image.get_height()) > limit:
		image = Image.create_from_data(image.get_width() / 2, image.get_height() / 2, true, image.get_format(), image.get_data().slice(image.get_mipmap_offset(1)))
	return image


static func squeeze(image: Image, kind: int, stacked := false) -> void:
	if kind == PLAIN or image.is_compressed() or not able(2 if kind == FINE else 1) or image.get_width() % 4 or image.get_height() % 4:
		return
	match kind:
		FINE:
			image.compress(Image.COMPRESS_BPTC, Image.COMPRESS_SOURCE_GENERIC)
		NORMAL:
			image.convert(Image.FORMAT_RGB8)
			image.compress(Image.COMPRESS_S3TC, Image.COMPRESS_SOURCE_NORMAL)
		COLOR:
			if stacked:
				image.compress_from_channels(Image.COMPRESS_S3TC, Image.USED_CHANNELS_RGBA)
			else:
				if image.get_format() == Image.FORMAT_RGBA8 and image.detect_alpha() == Image.ALPHA_NONE:
					image.convert(Image.FORMAT_RGB8)
				image.compress_from_channels(Image.COMPRESS_S3TC, Image.USED_CHANNELS_RGB if image.get_format() == Image.FORMAT_RGB8 else Image.USED_CHANNELS_RGBA)


static func texture(path: String, kind := AUTO) -> ImageTexture:
	var image := read(path, kind)
	return ImageTexture.create_from_image(image) if image else null


# ---------------------------------------------------------------- the kept pictures

static func place(path: String) -> String:
	return HOME + path.md5_text() + ".bc7"


## Same file, same edition: a picture that was repainted is squeezed again.
static func stamp(path: String) -> Array:
	return [EDITION, FileAccess.get_modified_time(path)]


static func recall(path: String) -> Image:
	var f := FileAccess.open(place(path), FileAccess.READ)
	if f == null or f.get_length() < 32:
		return null
	var mark := stamp(path)
	if f.get_64() != mark[0] or f.get_64() != mark[1]:
		return null
	var w := f.get_32()
	var h := f.get_32()
	var size := f.get_64()
	if f.get_length() != 32 + size:
		return null                        # cut short: the computer went off in the middle
	return Image.create_from_data(w, h, true, Image.FORMAT_BPTC_RGBA, f.get_buffer(size))


static func remember(path: String, image: Image) -> void:
	DirAccess.make_dir_recursive_absolute(HOME)
	var at := place(path)
	var draft := at + ".%d_%d" % [OS.get_process_id(), OS.get_thread_caller_id()]
	var f := FileAccess.open(draft, FileAccess.WRITE)
	if f == null:
		return
	var mark := stamp(path)
	var data := image.get_data()
	f.store_64(mark[0])
	f.store_64(mark[1])
	f.store_32(image.get_width())
	f.store_32(image.get_height())
	f.store_64(data.size())
	f.store_buffer(data)
	var fine := f.get_error() == OK
	f.close()
	if not fine or DirAccess.rename_absolute(draft, at) != OK:      # full disk, or another game wrote it meanwhile
		DirAccess.remove_absolute(draft)


## The pictures still to be squeezed, so that none has to be in the middle of a walk.
static func missing() -> Array:
	var list := []
	if not able(2):
		return list
	var paths := OTHERS.duplicate()
	for folder: String in FOLDERS:
		var home := "res://friches/tex/%s/" % folder
		if DirAccess.dir_exists_absolute(home):
			for f in DirAccess.get_files_at(home):
				if f.get_extension() in ["webp", "jpg", "png"] and kind_of(home + f) == FINE:
					paths.append(home + f)
	for path: String in paths:
		var f := FileAccess.open(place(path), FileAccess.READ)
		var mark := stamp(path)
		if f == null or f.get_length() < 32 or f.get_64() != mark[0] or f.get_64() != mark[1]:
			list.append(path)
	return list
