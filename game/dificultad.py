"""Pacifista / Regular / Apeligrado: al empezar la partida se reemplazan las cifras de settings."""
from . import settings as S

NIVELES = {
    "pacifista": {
        "SEED_INTERVAL": (30.0, 22.0, 16.0), "PRIMER_AUDIO": 12.0, "HUDDLE_TIME": 1.8,
        "INFECT_BASE": 0.09, "VIRAL_MULT": (1.0, 1.15, 1.3),
        "PROB_VOZ": (0.0, 0.05, 0.10), "PROB_CAPTURA": (0.0, 0.10, 0.20),
        "MONSTER_SPEED": 38, "MONSTER_DAMAGE_PER_SEC": 10,
        "PLAYER_START_AMMO": 18, "PLANCHA_PACK": 10, "HEYFIT_HEAL": 35,
        "TIGER_HP": 280, "TIGER_SPEED": 46, "TIGRE_GOLPE": 12, "TIGRE_SALTO_CD": 3.2,
        "TIGRE_ATAQUES": ("zarpazo",), "TIGRE_PAUSA": 2.0, "ZARPAZO_DANO": 12, "ZARPAZO_AVISO": 0.5,
        "TIGRE_SE_DIVIDE": False,
        "FINAL_VIDA": 3.5, "FINAL_DANO": 1.0, "FINAL_RODILLAS": 11.0, "FINAL_MINIS": 2,
        "SOLO_FINAL_DANO": 0.8, "SOLO_FINAL_VIDA": 1.0, "DECIDE_TIEMPO": 2.5,
        "CAMP_MEGA_HP": 220, "CAMP_MEGA_GRITO": 8, "CAMP_MEGA_PULSO": 6, "EMBISTE_DANO_CAMPANA": 7,
    },
    "regular": {},
    "apeligrado": {
        "SEED_INTERVAL": (12.0, 8.5, 6.0), "PRIMER_AUDIO": 0.8, "HUDDLE_TIME": 0.8,     # casi el doble de audios
        "SEED_EXTRA": 1,
        "INFECT_BASE": 0.16, "VIRAL_MULT": (1.15, 1.4, 1.7),
        "PROB_VOZ": (0.05, 0.15, 0.25), "PROB_CAPTURA": (0.10, 0.25, 0.35),
        "MONSTER_SPEED": 60, "MONSTER_DAMAGE_PER_SEC": 21, "MONSTER_HP_PER_MEMBER": 36, "EMBISTE_DANO_CAMPANA": 14,
        "PLAYER_START_AMMO": 12, "PLANCHA_PACK": 7, "HEYFIT_HEAL": 20, "PICKUP_RESPAWN": 30.0,
        "TIGER_HP": 440, "TIGER_SPEED": 62, "TIGRE_GOLPE": 25, "TIGRE_SALTO_CD": 1.9,
        "TIGRE_PAUSA": 0.8, "ZARPAZO_DANO": 22, "ZARPAZO_AVISO": 0.33, "EMBESTIDA_DANO": 30,
        "EMBESTIDA_AVISO": 0.65, "EMBESTIDA_CD": 4.5, "RUGIDO_DANO": 16, "RUGIDO_CD": 5.5,
        "FINAL_VIDA": 5.5, "FINAL_DANO": 1.45, "FINAL_RODILLAS": 6.5, "FINAL_MINIS": 4,
        "SOLO_FINAL_DANO": 0.65, "SOLO_FINAL_VIDA": 0.75, "DECIDE_TIEMPO": 1.5,
        "CAMP_MEGA_HP": 400, "CAMP_MEGA_GRITO": 16, "CAMP_MEGA_PULSO": 12,
    },
}
NIVELES["susti"] = dict(NIVELES["apeligrado"], MONSTER_SPEED=78, MONSTER_DAMAGE_PER_SEC=20, TIGER_SPEED=76, TIGER_HP=1000,
                        PICKUP_RESPAWN=20.0, PLANCHA_PACK=8, PLAYER_MAX_AMMO=S.PLAYER_MAX_AMMO)
BASE = {k: getattr(S, k) for nivel in NIVELES.values() for k in nivel}


def aplicar(nivel):
    for k, v in BASE.items():
        setattr(S, k, v)
    for k, v in NIVELES.get(nivel, {}).items():
        setattr(S, k, v)
