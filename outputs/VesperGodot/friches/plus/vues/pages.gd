extends RefCounted
## The twelve pages of Colombe's notebook, in the order she painted them. at: x, z of the easel; eye: height
## above the ground there; yaw, pitch, fov: the view, degrees; hour, weather: when it was painted.
## "hint" is written in pencil under a page still to be found. The last page waits for all the others.

const PAGES := [
	{"id": "lilas", "title": "Rue des Lilas", "hint": "à deux pas, vers l’est, après les jardins",
		"note": "J’ai pris le mauvais chemin. Il sentait bon, j’ai continué.",
		"at": Vector2(235, 500), "eye": 1.62, "yaw": 0.0, "pitch": 4.0, "fov": 62.0, "hour": 9.4, "weather": "clair"},
	{"id": "place", "title": "La Grand-Place", "hint": "au cœur de la vieille ville",
		"note": "Des colonnes qui ne portent plus rien. Elles ont l’air soulagées.",
		"at": Vector2(6, 38), "eye": 1.62, "yaw": 8.0, "pitch": 6.0, "fov": 62.0, "hour": 17.6, "weather": "clair"},
	{"id": "serre", "title": "La Grande Serre", "hint": "dans le marais, face au dôme",
		"note": "Le verre tient par habitude. La brume entre et sort comme chez elle.",
		"at": Vector2(-506, 532), "eye": 1.62, "yaw": 118.0, "pitch": 7.0, "fov": 58.0, "hour": 7.4, "weather": "brume"},
	{"id": "arbre", "title": "L’Arbre-mère", "hint": "sous les plus grands arbres du Berceau",
		"note": "J’ai voulu le dessiner en entier. C’est le papier qui a manqué.",
		"at": Vector2(-640, -120), "eye": 1.62, "yaw": 60.0, "pitch": 12.0, "fov": 66.0, "hour": 16.6, "weather": "clair"},
	{"id": "lande", "title": "L’oiseau couché", "hint": "sur les landes, dans la bruyère",
		"note": "Il volait, paraît-il. Les alouettes font leur nid dedans, elles lui racontent.",
		"at": Vector2(-250, -620), "eye": 1.62, "yaw": 70.0, "pitch": 4.0, "fov": 60.0, "hour": 18.7, "weather": "clair"},
	{"id": "beffroi", "title": "Le Beffroi", "hint": "au pied de la butte, côté bergerie",
		"note": "L’horloge s’est arrêtée. J’ai eu tout mon temps.",
		"at": Vector2(-150, -560), "eye": 1.62, "yaw": -55.0, "pitch": 15.0, "fov": 62.0, "hour": 8.2, "weather": "clair"},
	{"id": "carriere", "title": "La Carrière", "hint": "plus haut que les fourneaux, au bord de l’eau",
		"note": "Ils ont creusé pour prendre la pierre. Le ciel est venu remplir le trou.",
		"at": Vector2(690, -520), "eye": 1.62, "yaw": -40.0, "pitch": 2.0, "fov": 64.0, "hour": 15.0, "weather": "clair"},
	{"id": "fourneau", "title": "Le Haut Fourneau", "hint": "aux Fonderies, sous l’escalier rouillé",
		"note": "De loin, on dirait un géant assis. Je lui ai dit bonsoir.",
		"at": Vector2(540, -345), "eye": 1.62, "yaw": -46.0, "pitch": 7.0, "fov": 60.0, "hour": 18.6, "weather": "clair"},
	{"id": "echouee", "title": "L’Échouée", "hint": "sur la grève, à l’heure où la mer se retire",
		"note": "Elle n’est pas échouée. Elle s’est arrêtée pour regarder la mer.",
		"at": Vector2(690, 618), "eye": 1.62, "yaw": -112.0, "pitch": 5.0, "fov": 60.0, "hour": 19.0, "weather": "voile"},
	{"id": "phare", "title": "Le Phare", "hint": "tout à l’est, dans les ajoncs",
		"note": "Personne ne l’allume. Il s’allume quand même. Je n’ai pas cherché plus loin.",
		"at": Vector2(780, 440), "eye": 1.62, "yaw": -56.0, "pitch": 7.0, "fov": 58.0, "hour": 20.3, "weather": "clair"},
	{"id": "cloche", "title": "La Grande Cloche", "hint": "au sud du Refuge, dans les coquelicots",
		"note": "Trop lourde pour moi. Quelqu’un viendra la faire sonner.",
		"at": Vector2(22, 772), "eye": 1.62, "yaw": -118.0, "pitch": 4.0, "fov": 58.0, "hour": 18.3, "weather": "clair"},
	{"id": "refuge", "title": "Dernière page", "hint": "« Je range mes pinceaux là où j’aurais dû commencer. »",
		"note": "Quatre murs, un canal, de la place pour vingt. Je range mes pinceaux. On va bâtir.",
		"spawn": true, "at": Vector2(30, 420), "eye": 1.62, "yaw": 0.0, "pitch": 6.0, "fov": 66.0, "hour": 8.6, "weather": "clair"},
]


## Where the eye was, once the ground of the world is known.
static func eye(p: Dictionary, world) -> Vector3:
	if p.has("spawn"):
		return world.camp_points.spawn + Vector3.UP * float(p.eye)
	return Vector3(p.at.x, maxf(world.terrain.height(p.at.x, p.at.y), world.terrain.WATER) + float(p.eye), p.at.y)
