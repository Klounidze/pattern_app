import math
from dataclasses import dataclass, field

GARMENTS = ["jumpsuit", "dress", "pants", "skirt", "top", "coat"]


@dataclass
class Params:
    size: int = 38
    height: int = 170
    sleeve_len: int = 58
    material: str = "stretch"
    ease_chest: float = 10.0
    ease_waist: float = 12.0
    ease_hip: float = 10.0
    ease_crotch: float = 4.0
    cuff_width: float = 6.0
    garment: str = "jumpsuit"     # <-- новое
    cv: dict = field(default_factory=dict)


def base_measures(p: Params) -> dict:
    chest_half = p.size
    waist_half = chest_half * 0.78
    hip_half = chest_half * 1.12
    back_len = p.height * 0.23

    if p.material == "stretch":
        ease = 0.0
    elif p.material == "knit":
        ease = 2.0
    else:
        ease = 4.0

    m = {
        "chest_half": chest_half + ease + p.ease_chest / 2,
        "waist_half": waist_half + ease + p.ease_waist / 2,
        "hip_half": hip_half + ease + p.ease_hip / 2,
        "back_len": back_len,
        "neck_half": chest_half * 0.18,
        "shoulder": chest_half * 0.34,
        "armhole_depth": chest_half * 0.42,
        "sleeve_len": p.sleeve_len,
        "sleeve_w": chest_half * 0.55,
        "sleeve_cuff": chest_half * 0.30,
        "cuff_w": p.cuff_width,
        "crotch_depth": p.height * 0.15 + p.ease_crotch,
        # длины по умолчанию (от талии вниз)
        "skirt_len": p.height * 0.25,
        "pants_len": p.height * 0.53,
        "dress_len": p.height * 0.45,
        "coat_len": p.height * 0.55,
    }

    if p.cv and p.cv.get("confidence", 0) > 0.4:
        torso = p.cv["torso_cm"]
        thigh = p.cv["thigh_cm"]
        shin = p.cv["shin_cm"]
        m["back_len"] = torso
        m["leg_len"] = thigh + shin
        m["thigh_len"] = thigh
        m["shin_len"] = shin
        m["sleeve_len"] = p.cv["arm_cm"] + 5.0
    else:
        m["leg_len"] = p.height * 0.53
        m["thigh_len"] = m["leg_len"] * 0.50
        m["shin_len"] = m["leg_len"] * 0.50

    return m