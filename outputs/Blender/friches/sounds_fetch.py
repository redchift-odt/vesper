"""Fetch the CC0 recordings used by sounds_*.py into work/cc0/ (outside the repository's tracked files).

  python sounds_fetch.py            everything missing (about 1 GB, resumable)
  python sounds_fetch.py vcsl       only the sources whose folder starts with this prefix

Instruments: Versilian Studios VSCO 2 Community Edition and Versilian Community Sample Library, both
released under CC0 1.0 on GitHub; two FreePats instruments (nylon guitar, button accordion), CC0 1.0 as well. Field recordings: OpenGameArt entries whose page states CC0.
The files are data only: nothing in them is ever run. See friches/sfx/CREDITS_SON.md.
"""
import glob, json, os, re, subprocess, sys, time, urllib.parse, urllib.request, zipfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
CC0 = os.path.normpath(os.path.join(HERE, "..", "..", "..", "work", "cc0"))
AGENT = {"User-Agent": "asset-fetcher/1.0"}
OGA = "https://opengameart.org/sites/default/files/"

# repository, local folder, [(short name, folder in the repository, pattern on the file name)]
LIBRARIES = [
	("sgossner/VSCO-2-CE", "son_vsco2", [
		("cello", "Strings/Cello Section/susvib", r"_v[13]_1"),
		("viola", "Strings/Viola Section/susvib", r"_v[12]_1"),
		("violins", "Strings/Violin Section/susVib", r"_v[12]"),
		("violin", "Strings/Solo Violin/Arco Vib", r"_p\."),
		("bass", "Strings/Solo Contrabass/SusVib", r"_v1_"),
		("bass_pizz", "Strings/Solo Contrabass/Pizz", r"_v1_"),
		("cello_pizz", "Strings/Cello Section/pizzT", r"_v[12]_"),
		("cello_spic", "Strings/Cello Section/spic", r""),
		("bass_spic", "Strings/Solo Contrabass/Spic", r""),
		("viola_spic", "Strings/Viola Section/spic", r""),
		("violins_spic", "Strings/Violin Section/Spic", r""),
		("violins_trem", "Strings/Violin Section/Trem", r""),
		("flute", "Woodwinds/Flute/susvib", r""),
		("clarinet", "Woodwinds/Clarinet/susLong", r"_v[12]_"),
		("oboe", "Woodwinds/Oboe/Vib", r"_v1_"),
		("horn", "Brass/F Horn/sus", r"_v[1-4]_1"),
		("horn_stac", "Brass/F Horn/stac", r""),
		("trombone", "Brass/Tenor Trombone/sus", r"_v[23]_"),
		("timpani", "Percussion/Timpani", r"Hit"),
		("odds", "Miscellania Raw/Misc 1", r"^(metal_hit|chain|brick|glass_break|bubbles|ambience)"),
	]),
	("sgossner/VCSL", "son_vcsl", [
		("piano", "Chordophones/Zithers/Upright Piano, Knight/Sustains", r"_vl1_rr1_(A|C#|F)-?\d"),
		("harp", "Chordophones/Composite Chordophones/Folk Harp", r"_v[23]_"),
		("strumstick", "Chordophones/Composite Chordophones/Strumstick/Finger", r"_vl[12]_"),
		("psaltery", "Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck", r""),
		("psaltery_bow", "Chordophones/Zithers/Psaltery, Bowed and Plucked/LongBow", r""),
		("kalimba", "Idiophones/Plucked Idiophones/Kalimba, Tanzania", r""),
		("tenor_rec", "Aerophones/Edge-blown Aerophones/Baroque Tenor Recorder/SusVib", r""),
		("alto_rec", "Aerophones/Edge-blown Aerophones/Baroque Alto Recorder/SusVib", r""),
		("ocarina", "Aerophones/Edge-blown Aerophones/Ocarina, Typical/Sustains/SusVib", r""),
		("harmonica", "Aerophones/Free Aerophones/Harmonica-Hohner-Super64/Sustains/Normal", r""),
		("glasses", "Idiophones/Friction Idiophones/Wine Glasses/Sustains/Slow", r""),
		("vibes_bow", "Idiophones/Struck Idiophones/Vibraphone/Bowed", r""),
		("vibes", "Idiophones/Struck Idiophones/Vibraphone/Soft Mallets", r"_v1_"),
		("chimes", "Idiophones/Struck Idiophones/Hand Chimes", r""),
		("marimba", "Idiophones/Struck Idiophones/Marimba", r"_soft_"),
		("bells", "Idiophones/Struck Idiophones/Tubular Bells 1", r"_pp?_"),
		("frame_drum", "Membranophones/Struck Membranophones/Frame Drum", r""),
		("ocean_drum", "Membranophones/Other Membranophones/Ocean Drum", r""),
		("bass_drum", "Membranophones/Struck Membranophones/Bass Drum 2", r"hit"),
		("tom", "Membranophones/Struck Membranophones/Tom 1/Mallet", r"Hit"),
		("tom_low", "Membranophones/Struck Membranophones/Tom 2/Mallet", r"Hit"),
		("shaker", "Idiophones/Struck Idiophones/Shaker, Small", r""),
		("cajon", "Idiophones/Struck Idiophones/Cajon", r""),
		("cymbal", "Idiophones/Struck Idiophones/Suspended Cymbal 1", r"(bow|cresc|hit_pp|hit_mp)"),
		("gong", "Idiophones/Struck Idiophones/Gong 1", r"(_p|_mp|_mf|scrape)"),
		("brake_drum", "Idiophones/Struck Idiophones/Brake Drum", r""),
		("anvil", "Idiophones/Struck Idiophones/Anvil", r""),
		("cowbells", "Idiophones/Struck Idiophones/Cowbells", r""),
		("hand_bells", "Idiophones/Struck Idiophones/Hand Bells, Nepalese", r""),
	]),
]

# local folder, files
FIELD = [
	("son_oga_australwaves", ["australwaves_cc0_ambience_pack.zip"]),
	("son_oga_park", ["park_ambience_birds.wav", "park_ambience_river.wav", "park_ambience_wind.wav"]),
	("son_oga_arwen", ["storm_arwen_2022.flac"]),
	("son_oga_alkai", ["wave_%02d_cc0-18363__jasinski__alkaibeach.flac" % i for i in (1, 2, 3, 4)]),
	("son_oga_waves", ["wave_%02d_cc0-11505__transitking__wavesound.flac" % i for i in (1, 2, 3, 4)]),
	("son_oga_vistula", ["VistulaShort_0.mp3"]),
	("son_oga_crickets", ["cricketsounds090613.wav"]),
	("son_oga_birds", ["birds-isaiah658_0.ogg"]),
	("son_oga_thunder", ["rain-thunder.ogg"]),
	("son_oga_gutter", ["rain-gutter-loop_0.mp3"]),
	("son_oga_rain_loops", ["Rain OGG.zip"]),
	("son_oga_rain2", ["amb_rain2.ogg"]),
	("son_oga_creak", ["tree_creak.flac"]),
]

# FreePats instruments, each page stating CC0 1.0: local folder, archive
FREEPATS = [
	("son_fp_nylon", "https://freepats.zenvoid.org/Guitar/SpanishClassicalGuitar/SpanishClassicalGuitar-SFZ+FLAC-20190618.7z"),
	("son_fp_squeezebox", "https://github.com/freepats/button-accordion-HN/releases/download/2024-03-29/ButtonAccordionHN-SFZ+FLAC-20240329.7z"),
]


def get(url, tries=5):
	for k in range(tries):
		try:
			with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=60) as r:
				return r.read()
		except Exception as e:
			last = e
			time.sleep(1.5 * (k + 1))
	raise last


def save(url, path, size=0):
	if os.path.exists(path) and (not size or os.path.getsize(path) == size):
		return 0
	data = get(url)
	if size and len(data) != size:
		raise IOError("%s: %d bytes instead of %d" % (path, len(data), size))
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path + ".part", "wb") as f:
		f.write(data)
	os.replace(path + ".part", path)
	return len(data)


def unzip(path):
	"""Sounds only, flat names: nothing else leaves the archive."""
	folder = os.path.splitext(path)[0]
	if os.path.isdir(folder):
		return
	os.makedirs(folder)
	with zipfile.ZipFile(path) as z:
		for m in z.infolist():
			name = os.path.basename(m.filename)
			if name.lower().endswith((".wav", ".ogg", ".flac", ".mp3", ".txt")):
				with open(os.path.join(folder, re.sub(r"[^\w. -]", "_", name)), "wb") as f:
					f.write(z.read(m))


def un7z(path):
	"""The same for the .7z archives, with the libarchive tar of Windows (or bsdtar); FLAC becomes WAV."""
	folder = os.path.splitext(path)[0]
	if os.path.isdir(folder):
		return
	os.makedirs(folder)
	tar = os.path.join(os.environ.get("SystemRoot", ""), "System32", "tar.exe")
	subprocess.run([tar if os.path.exists(tar) else "bsdtar", "-xf", path, "-C", folder, "--strip-components", "1", "--include", "*.flac", "--include", "*.sfz", "--include", "*.txt"], check=True)
	for f in glob.glob(os.path.join(folder, "**", "*.flac"), recursive=True):
		wav = os.path.join(os.path.dirname(path), os.path.splitext(os.path.basename(f))[0] + ".wav")
		subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-c:a", "pcm_s16le", wav], check=True)


def main():
	want = sys.argv[1:]
	jobs = []
	for repo, folder, sets in LIBRARIES:
		if want and not any(folder.startswith(w) or w in folder for w in want):
			continue
		tree = json.loads(get("https://api.github.com/repos/%s/git/trees/master?recursive=1" % repo))["tree"]
		for short, where, pattern in sets:
			for t in tree:
				d, name = os.path.split(t["path"])
				if d == where and name.lower().endswith(".wav") and re.search(pattern, name):
					url = "https://raw.githubusercontent.com/%s/master/%s" % (repo, urllib.parse.quote(t["path"]))
					jobs.append((url, os.path.join(CC0, folder, short, name), t["size"]))
	for folder, names in FIELD:
		if not want or any(w in folder for w in want):
			jobs += [(OGA + urllib.parse.quote(n), os.path.join(CC0, folder, n), 0) for n in names]
	for folder, url in FREEPATS:
		if not want or any(w in folder for w in want):
			jobs.append((url, os.path.join(CC0, folder, url.rsplit("/", 1)[1]), 0))
	t0 = time.time()
	total, failed = 0, []
	with ThreadPoolExecutor(8) as pool:
		todo = [(j, pool.submit(save, *j)) for j in jobs]
		for j, f in todo:
			try:
				total += f.result()
			except Exception as e:
				failed.append("%s: %r" % (j[1], e))
	for folder, names in FIELD:
		for n in names:
			p = os.path.join(CC0, folder, n)
			if n.endswith(".zip") and os.path.exists(p):
				unzip(p)
	for folder, url in FREEPATS:
		p = os.path.join(CC0, folder, url.rsplit("/", 1)[1])
		if os.path.exists(p):
			un7z(p)
	print("%d files, %.0f MB fetched in %.0f s" % (len(jobs), total / 1e6, time.time() - t0))
	for f in failed:
		print("FAILED", f)
	sys.exit(1 if failed else 0)


if __name__ == "__main__":
	main()
