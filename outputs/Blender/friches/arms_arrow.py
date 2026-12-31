"""La flèche de la chasseuse de ronces : encoche à l'origine, pointe vers -Z."""
from arms_thorn import arrow

WHO = "briar"
POSE = {"hip": [0.0, -0.05, -0.30], "turn": [0.2, 0.9, 0.0]}
HOLDS = {}


def build(k):
    k.touch = []
    arrow(k, (0, 0, 0), (0, 0, -1))
    k.mark("rear", (0, 0, 0))
    k.mark("front", (0, 0, -0.52))
    k.mark("muzzle", (0, 0, -0.52))
    k.mark("port", (0, 0, 0))
