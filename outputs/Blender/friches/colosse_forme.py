"""Le Berce-Colline (Les Friches) : une colline qui s'est levée. Formes et repères partagés.

Tout est en mètres, dans le repère du jeu : x à droite, y en haut, avant = -z, le sol en y = 0 sous les pieds.
Les volumes de beast_kit.py sont réglés pour des bêtes de quelques mètres : la sculpture se fait au dixième (K).
Aucune dépendance à Blender ici : colosse_corps.py et colosse_halte.py lisent les mêmes nombres.
"""
import numpy as np

F = np.float32
K = 0.1                                       # sculpture au dixième

# ------------------------------------------------------------------ squelette de repos
HIP = np.array([7.9, 27.0, 17.0])             # hanche droite arrière ; l'avant est en -z
KNEE = np.array([8.3, 15.0, 14.1])            # genou, toujours porté vers l'avant
ANKLE = np.array([8.3, 3.0, 17.0])
UPPER = float(np.linalg.norm(KNEE - HIP))
LOWER = float(np.linalg.norm(ANKLE - KNEE))
NECK = np.array([(0, 31.6, -21.5), (0, 31.6, -25.0), (0, 32.1, -28.5), (0, 33.3, -31.9), (0, 35.1, -35.1),
                 (0, 37.3, -37.9), (0, 39.6, -40.5), (0, 41.5, -43.4)], float)      # articulations du cou
HEAD = np.array([0, 42.6, -46.2])             # articulation de la tête
HK = 1.22                                     # la tête est dessinée petite puis agrandie autour de son articulation
EYE = HEAD + (np.array([2.42, 42.85, -51.3]) - HEAD) * HK          # oeil droit
EYE_R = 0.88 * HK

BONES = ["torse"] + ["cuisse_%s" % k for k in ("ag", "ad", "rg", "rd")] + ["jambe_%s" % k for k in ("ag", "ad", "rg", "rd")] \
    + ["pied_%s" % k for k in ("ag", "ad", "rg", "rd")] + ["cou%d" % i for i in range(len(NECK))] + ["tete"]
LEGS = {"ag": (-1, -1), "ad": (1, -1), "rg": (-1, 1), "rd": (1, 1)}        # avant/arrière, gauche/droite : signes de x et z


def leg(k):
    """Hanche, genou, cheville d'une patte."""
    sx, sz = LEGS[k]
    dz = np.array([0, 0, 0.0 if sz > 0 else -2 * HIP[2]])
    m = np.array([sx, 1, 1.0])
    return HIP * m + dz, KNEE * m + dz, ANKLE * m + dz


def sm(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------ le pays sur le dos
POND = (-4.4, 11.0, 4.3, 6.2)                 # centre x, z et rayons de la mare
POND_Y = 36.05                                # niveau de l'eau
SPILL = (-11.4, 10.2)                         # là où elle déborde
QUAY = (3.9, 7.5, -9.5, 8.5)                  # quai : x0, x1, z0, z1
QUAY_Y = 36.6                                 # herbe au pied du quai et sous la voie
RAIL_X = 9.0


def half_width(z):
    """Demi-largeur du pays selon z."""
    z = np.asarray(z, float)
    w = 12.0 * np.sqrt(np.clip(1 - np.abs((z - 0.5) / 26.5) ** 3.2, 0, 1))
    return w + 0.35 * np.sin(z * 0.37 + 1.0) + 0.22 * np.sin(z * 0.83 + 0.6 * np.sin(z * 0.31))


def rim(x, z):
    """0 au milieu du pays, 1 sur son bord."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    w = np.maximum(half_width(z), 0.4)
    ends = np.abs((z - 0.5) / 26.2)
    # échancrures inégales, différentes à gauche et à droite
    a = np.sign(x) * 2.3
    nick = 0.030 * np.sin(z * 0.71 + a) * np.sin(z * 0.29 + 2 * a) + 0.022 * np.sin(z * 1.63 + 3 * a) * np.sin(z * 0.43 - a)
    r = np.maximum(np.abs(x) / w, ends ** 1.5) + nick * sm(3.0, 9.0, np.abs(x))
    return r - 0.10 * np.exp(-((np.abs(z) - 17.0) / 2.6) ** 2) * sm(6.0, 11.0, np.abs(x))      # paliers au-dessus des pattes


def lumps(x, z):
    return 0.22 * np.sin(x * 0.62 + 1.3) * np.sin(z * 0.47 + 0.4) + 0.12 * np.sin(x * 1.35 - z * 0.9) + 0.07 * np.sin(z * 2.1 + x * 0.7)


def land(x, z):
    """Hauteur du sol sur le dos, repère de repos."""
    x, z = np.asarray(x, float), np.asarray(z, float)
    y = 36.7 + 3.4 * np.exp(-((z + 13.0) / 7.5) ** 2 - ((x + 1.5) / 8.5) ** 2) + 1.7 * np.exp(-((z - 20.5) / 5.5) ** 2 - ((x - 1.0) / 9.0) ** 2) - 0.35 * np.exp(-((z - 2) / 6.0) ** 2)
    y = y + lumps(x, z)
    # la place du quai et de la voie
    q = sm(2.0, 4.2, x) * sm(-14.0, -10.5, z) * sm(13.0, 9.5, z)
    y = y * (1 - q) + (QUAY_Y + 0.05 * lumps(x, z)) * q
    # la mare
    d = np.sqrt(((x - POND[0]) / POND[2]) ** 2 + ((z - POND[1]) / POND[3]) ** 2) + 0.05 * np.sin(np.arctan2(z - POND[1], x - POND[0]) * 5 + 1)
    shore = POND_Y + 0.16
    y = y * sm(0.95, 1.55, d) + shore * (1 - sm(0.95, 1.55, d))
    y = y - 1.05 * sm(1.06, 0.45, d)
    # le déversoir
    s = np.exp(-((z - SPILL[1] - 0.3 * np.sin(x * 0.9)) / 0.85) ** 2) * sm(-6.5, -8.5, x)
    y = y * (1 - s) + (POND_Y - 0.10 - 0.05 * np.clip(-8.0 - x, 0, 9)) * s
    # le bord s'arrondit et tombe
    r = rim(x, z)
    y = y - 3.4 * np.clip((r - 0.86) / 0.24, 0, 2) ** 2.2
    # la rampe douce vers le cou
    n = sm(3.4, 1.2, np.abs(x + 0.25 * np.sin(z))) * sm(-17.0, -21.5, z)
    return y * (1 - n) + (37.6 - 0.62 * np.clip(-17.5 - z, 0, 20)) * n


TREES = [  # essence, x, z, hauteur visée en mètres, tour (0..1)
    ("beech", -6.6, -14.5, 15.5, 0.10), ("ash", -2.8, -9.6, 11.0, 0.45), ("beech", -7.4, -7.2, 12.0, 0.70), ("birch", 2.9, -12.6, 10.5, 0.20),
    ("ash", 5.6, -16.2, 12.5, 0.85), ("birch", -9.0, -2.2, 9.0, 0.33), ("apple", 0.4, -5.6, 5.0, 0.60), ("birch", 7.9, -13.0, 8.0, 0.52),
    ("thorn", -4.4, -19.4, 6.5, 0.05), ("weeper", -9.1, 16.6, 9.5, 0.75), ("apple", 2.6, 15.4, 5.4, 0.15), ("beech", 6.4, 18.6, 11.5, 0.40),
    ("thorn", -1.6, 21.6, 6.0, 0.90), ("birch", 9.2, 14.2, 8.0, 0.27),
]
