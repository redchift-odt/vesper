"""Prise de la barre du planeur, résolue par arms_grasp.py (rien d'autre n'est produit ici : la barre est dans arms_tools.py).

    blender -b --python-exit-code 1 -P arms_grasp.py -- barre show=bar views=fps,pres,dessous
Les angles et la place trouvés sont recopiés dans viewmodel.gd (GLIDE).
"""
import arms_tools as T

WHO = "rook"
POSE = {"hip": (0.250, 0.075, -0.36), "turn": (0.0, 0.0, 0.0)}
# Main gauche, paume en avant, un peu de biais dans la barre comme une vraie prise ; le pouce se referme dessous.
HOLDS = {
    "bar": {"hand": "L", "part": "Bar", "fingers": (0.26, 0.74, -0.62), "palm": (0.0, -0.62, -0.78), "at": (-0.2390, -0.0110, 0.0080), "thumb": (-0.2200, -0.0250, -0.0060), "nail": (0.30, -0.90, 0.30), "tier": "0", "solid": ["Bar"]},
}


def build(k):
    T.bar(k, (0, 0, 0))
