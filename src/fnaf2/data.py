"""Static data of the Five Nights at Freddy's APWorld.

IMPORTANT: item/location IDs are part of the "contract" between the APWorld
and the game client. Never renumber them once a multiworld has been generated.
Each FNAF game owns a fixed block of IDs so that new games can be added
later without touching existing IDs.
"""
from __future__ import annotations

THIS_GAME = "FNAF 2"                 # APWorld d'un seul jeu (0.4.0)
GAME_NAME = "Five Nights at Freddy's 2"
BASE_ID = 7_460_000

# Order and index are part of the ID scheme: do not reorder, only append.
GAMES: list[str] = [THIS_GAME]
RESERVED_GAMES: list[str] = ["FNAF 1", "FNAF 2", "FNAF 3", "FNAF 4", "Sister Location"]


def game_index(game: str) -> int:
    return RESERVED_GAMES.index(game) + 1  # 1-based


# --------------------------------------------------------------------------
# Abilities (progression items). Blocking them is done IN GAME by the client.
# --------------------------------------------------------------------------
# key -> (item name, ID offset inside the game's block)
FNAF1_ABILITIES: dict[str, tuple[str, int]] = {
    "left_door":   ("FNAF 1: Left Door",      1),
    "right_door":  ("FNAF 1: Right Door",     2),
    "left_light":  ("FNAF 1: Left Light",     3),
    "right_light": ("FNAF 1: Right Light",    4),
    "monitor":     ("FNAF 1: Camera Monitor", 5),
}

FNAF2_ABILITIES: dict[str, tuple[str, int]] = {
    "mask":        ("FNAF 2: Freddy Mask",      1),
    "monitor":     ("FNAF 2: Camera Monitor",   2),
    "flashlight":  ("FNAF 2: Flashlight",       3),
    "left_light":  ("FNAF 2: Left Vent Light",  4),
    "right_light": ("FNAF 2: Right Vent Light", 5),
    "music_box":   ("FNAF 2: Music Box",        6),
}

# FNAF 3 (client 0.1, 8/12) : tablette, Play Audio, fermeture des conduits (double-clic carte),
# et les 3 reboots du panneau de maintenance (Reboot All demande les 3).
FNAF3_ABILITIES: dict[str, tuple[str, int]] = {
    "monitor":      ("FNAF 3: Camera Monitor",     1),
    "audio":        ("FNAF 3: Audio Lure",         2),
    "vent_seal":    ("FNAF 3: Vent Seal",          3),
    "reboot_audio": ("FNAF 3: Reboot Audio",       4),
    "reboot_cams":  ("FNAF 3: Reboot Cameras",     5),
    "reboot_vent":  ("FNAF 3: Reboot Ventilation", 6),
}

# FNAF 4 (client 0.1, 9/12) : courir a la porte gauche / droite / au placard (clic), fermer (Shift), lampe (Ctrl).
FNAF4_ABILITIES: dict[str, tuple[str, int]] = {
    "left_door":  ("FNAF 4: Left Door",   1),
    "right_door": ("FNAF 4: Right Door",  2),
    "closet":     ("FNAF 4: Closet",      3),
    "close":      ("FNAF 4: Close Doors", 4),
    "flashlight": ("FNAF 4: Flashlight",  5),
}

ABILITIES: dict[str, dict[str, tuple[str, int]]] = {"FNAF 1": FNAF1_ABILITIES, "FNAF 2": FNAF2_ABILITIES,
                                                    "FNAF 3": FNAF3_ABILITIES, "FNAF 4": FNAF4_ABILITIES}
ABILITIES = {g: a for g, a in ABILITIES.items() if g == THIS_GAME}


def ability_item_id(game: str, offset: int) -> int:
    return BASE_ID + game_index(game) * 100 + offset


ABILITY_NAME_TO_ID: dict[str, int] = {
    name: ability_item_id(game, off)
    for game, abilities in ABILITIES.items()
    for (name, off) in abilities.values()
}
ABILITY_NAME_TO_GAME: dict[str, str] = {
    name: game for game, abilities in ABILITIES.items() for (name, _o) in abilities.values()
}

# --------------------------------------------------------------------------
# Shared consumables: applied by the client to whichever game is running.
# --------------------------------------------------------------------------
BONUS_BATTERY = "Battery Pack"            # +power (client applies it in-game)
FILLER_CUPCAKE = "Mr. Cupcake"            # cosmetic, tracker only
TRAP_POWER_DRAIN = "Power Drain"          # -power
TRAP_DOOR_JAM = "Door Jam"                # a door refuses to close for a while
TRAP_BLACKOUT = "Blackout"                # lights refuse to turn on for a while
TRAP_STATIC = "Static Burst"              # monitor forced down for a while

TRAP_MUSIC_JAM = "Music Box Jam"          # FNAF 2: the music box cannot be wound for a while
TRAP_DEAD_FLASHLIGHT = "Dead Flashlight"  # FNAF 2: the flashlight refuses to turn on for a while
TRAP_MASK_FAIL = "Mask Malfunction"       # FNAF 2: the mask cannot be put on for a while

TRAPS: list[str] = [TRAP_POWER_DRAIN, TRAP_DOOR_JAM, TRAP_BLACKOUT, TRAP_STATIC,
                    TRAP_MUSIC_JAM, TRAP_DEAD_FLASHLIGHT, TRAP_MASK_FAIL]
# traps that only do something in one game: they only appear if that game is enabled
TRAP_ONLY_FOR: dict[str, str] = {TRAP_MUSIC_JAM: "FNAF 2", TRAP_DEAD_FLASHLIGHT: "FNAF 2", TRAP_MASK_FAIL: "FNAF 2"}

TRAPS = [t for t in TRAPS if TRAP_ONLY_FOR.get(t, THIS_GAME) == THIS_GAME]
SHARED_ITEM_NAME_TO_ID: dict[str, int] = {
    BONUS_BATTERY: BASE_ID + 1,
    FILLER_CUPCAKE: BASE_ID + 2,
    TRAP_POWER_DRAIN: BASE_ID + 11,
    TRAP_DOOR_JAM: BASE_ID + 12,
    TRAP_BLACKOUT: BASE_ID + 13,
    TRAP_STATIC: BASE_ID + 14,
    TRAP_MUSIC_JAM: BASE_ID + 15,
    TRAP_DEAD_FLASHLIGHT: BASE_ID + 16,
    TRAP_MASK_FAIL: BASE_ID + 17,
}

SHARED_ITEM_NAME_TO_ID = {n: i for n, i in SHARED_ITEM_NAME_TO_ID.items()
                          if TRAP_ONLY_FOR.get(n, THIS_GAME) == THIS_GAME}

VICTORY_ITEM = "Victory"

# --------------------------------------------------------------------------
# Locations: one block of 1000 IDs per game. id = base + night*10 + hour,
# hour 0 = "night complete" (6 AM), hours 1..5 = "survived until N AM".
# --------------------------------------------------------------------------
MAX_NIGHT = 7
HOURS = (1, 2, 3, 4, 5)


def location_id(game: str, night: int, hour: int) -> int:
    return BASE_ID + game_index(game) * 1000 + night * 10 + hour


def location_name(game: str, night: int, hour: int) -> str:
    if hour == 0:
        return f"{game}: Night {night} Complete"
    return f"{game}: Night {night} - {hour} AM"


# --------------------------------------------------------------------------
# Extra checks (0.2.0): jumpscares and the "honk". IDs: base + game*1000 + 900 + offset
# (night checks only use 10..65, so 900+ never collides).
# key -> (location name, offset, abilities logically needed)
# --------------------------------------------------------------------------
JUMPSCARE_GROUP = "jumpscares"
GOLDEN_GROUP = "golden"
HONK_GROUP = "honk"
CAKE_GROUP = "cakes"

FNAF1_EXTRA: dict[str, tuple[str, int, str, tuple[str, ...]]] = {
    # 0.4.1 : Bonnie et Chica ne tuent qu'en baissant le moniteur (constate par M) : le moniteur est necessaire.
    "bonnie":       ("FNAF 1: Jumpscared by Bonnie",               1, JUMPSCARE_GROUP, ("FNAF 1: Camera Monitor",)),
    "chica":        ("FNAF 1: Jumpscared by Chica",                2, JUMPSCARE_GROUP, ("FNAF 1: Camera Monitor",)),
    "foxy":         ("FNAF 1: Jumpscared by Foxy",                 3, JUMPSCARE_GROUP, ()),
    # Freddy only comes in while you look at the cameras: the monitor is needed.
    "freddy":       ("FNAF 1: Jumpscared by Freddy",               4, JUMPSCARE_GROUP, ("FNAF 1: Camera Monitor",)),
    # Running out of power in time needs the doors (they are what drains it).
    "freddy_power": ("FNAF 1: Jumpscared by Freddy (Power Outage)", 5, JUMPSCARE_GROUP,
                     ("FNAF 1: Left Door", "FNAF 1: Right Door")),
    "golden":       ("FNAF 1: Golden Freddy (1987)",               6, GOLDEN_GROUP, ()),
    "honk":         ("FNAF 1: Honk Freddy's Nose",                 11, HONK_GROUP, ()),
}

HONK666_GROUP = "honk666"

# FNAF 2 (client 0.1): every jumpscare recognised in the real game on 7/12.
FNAF2_EXTRA: dict[str, tuple[str, int, str, tuple[str, ...]]] = {
    "freddy":     ("FNAF 2: Jumpscared by Withered Freddy", 1, JUMPSCARE_GROUP, ()),
    "bonnie":     ("FNAF 2: Jumpscared by Withered Bonnie", 2, JUMPSCARE_GROUP, ()),
    "chica":      ("FNAF 2: Jumpscared by Withered Chica",  3, JUMPSCARE_GROUP, ()),
    "foxy":       ("FNAF 2: Jumpscared by Withered Foxy",   4, JUMPSCARE_GROUP, ()),
    "toy_freddy": ("FNAF 2: Jumpscared by Toy Freddy",      5, JUMPSCARE_GROUP, ()),
    "toy_bonnie": ("FNAF 2: Jumpscared by Toy Bonnie",      6, JUMPSCARE_GROUP, ()),
    "toy_chica":  ("FNAF 2: Jumpscared by Toy Chica",       7, JUMPSCARE_GROUP, ()),
    "mangle":     ("FNAF 2: Jumpscared by Mangle",          8, JUMPSCARE_GROUP, ()),
    "golden":     ("FNAF 2: Jumpscared by Golden Freddy",   9, JUMPSCARE_GROUP, ()),
    "puppet":     ("FNAF 2: Jumpscared by The Puppet",      11, JUMPSCARE_GROUP, ()),
    "honk":       ("FNAF 2: Honk Freddy's Nose",            12, HONK_GROUP, ()),
    "honk666":    ("FNAF 2: Honk 666 Times",                13, HONK666_GROUP, ()),
}

# FNAF 3 (client 0.1) : Springtrap (ses 2 animations = 1 check) et 4 fantomes. Pas de Mangle ni de Marionnette
# (fantomes sans animation reconnaissable a coup sur).
FNAF3_EXTRA: dict[str, tuple[str, int, str, tuple[str, ...]]] = {
    "springtrap":     ("FNAF 3: Jumpscared by Springtrap",     1, JUMPSCARE_GROUP, ()),
    "phantom_freddy": ("FNAF 3: Jumpscared by Phantom Freddy", 2, JUMPSCARE_GROUP, ()),
    "phantom_chica":  ("FNAF 3: Jumpscared by Phantom Chica",  3, JUMPSCARE_GROUP, ()),
    "phantom_foxy":   ("FNAF 3: Jumpscared by Phantom Foxy",   4, JUMPSCARE_GROUP, ()),
    "phantom_bb":     ("FNAF 3: Jumpscared by Phantom BB",     5, JUMPSCARE_GROUP, ()),
    # 0.7.3 : nez de Freddy sur l'affiche du bureau (M, 8/12)
    "honk":           ("FNAF 3: Honk Freddy's Nose",           11, HONK_GROUP, ()),
    # 0.7.4 : gateaux des mini-jeux secrets (cles de la sauvegarde freddy3, reperage de M le 9/12)
    "balloon_bb":     ("FNAF 3: Balloon - BB's Air Adventure", 26, CAKE_GROUP, ("FNAF 3: Camera Monitor",)),
    "cake_mangle":    ("FNAF 3: Cake - Mangle's Quest",       21, CAKE_GROUP, ("FNAF 3: Camera Monitor",)),
    "cake_bb":        ("FNAF 3: Cake - BB's Air Adventure",   22, CAKE_GROUP, ("FNAF 3: Camera Monitor",)),
    "cake_chica":     ("FNAF 3: Cake - Chica's Party",        23, CAKE_GROUP, ("FNAF 3: Camera Monitor",)),
    "cake_fredbear":  ("FNAF 3: Cake - Stage 01",             24, CAKE_GROUP, ()),
    "cake_shadow":    ("FNAF 3: Cake - Shadow Bonnie",        25, CAKE_GROUP, ()),
}

PLUSH_GROUP = "plushtrap"

# FNAF 4 (client 0.1, reperage de M le 9/12). Nightmare : image fixe, reconnu par une mort sans autre jumpscare apres 4 AM.
FNAF4_EXTRA: dict[str, tuple[str, int, str, tuple[str, ...]]] = {
    "freddy":        ("FNAF 4: Jumpscared by Nightmare Freddy",   1, JUMPSCARE_GROUP, ()),
    "bonnie":        ("FNAF 4: Jumpscared by Nightmare Bonnie",   2, JUMPSCARE_GROUP, ()),
    "chica":         ("FNAF 4: Jumpscared by Nightmare Chica",    3, JUMPSCARE_GROUP, ()),
    "foxy":          ("FNAF 4: Jumpscared by Nightmare Foxy",     4, JUMPSCARE_GROUP, ()),
    "cupcake":       ("FNAF 4: Jumpscared by Cupcake",            5, JUMPSCARE_GROUP, ()),
    "fredbear":      ("FNAF 4: Jumpscared by Nightmare Fredbear", 6, JUMPSCARE_GROUP, ()),
    "nightmare":     ("FNAF 4: Jumpscared by Nightmare",          7, JUMPSCARE_GROUP, ()),
    "plushtrap":     ("FNAF 4: Jumpscared by Plushtrap",          8, JUMPSCARE_GROUP, ()),
    "honk":          ("FNAF 4: Honk Freddy's Nose",               11, HONK_GROUP, ("FNAF 4: Flashlight",)),
    "plushtrap_win": ("FNAF 4: Fun with Plushtrap",               21, PLUSH_GROUP, ("FNAF 4: Flashlight",)),
}

EXTRA: dict[str, dict[str, tuple[str, int, str, tuple[str, ...]]]] = {"FNAF 1": FNAF1_EXTRA, "FNAF 2": FNAF2_EXTRA,
                                                                      "FNAF 3": FNAF3_EXTRA, "FNAF 4": FNAF4_EXTRA}
EXTRA = {g: e for g, e in EXTRA.items() if g == THIS_GAME}

# 0.3.1 : premiere nuit ou chaque animatronique peut tuer (IA > 0), d'apres le tableau
# "FNaF Animatronic AI Movement" (Fennec Foxy Official). Un jumpscare d'une nuit N demande
# d'avoir atteint la nuit N (donc de pouvoir finir la nuit N-1). Si N > derniere nuit choisie,
# le check est EXCLU (il ne recoit qu'un objet sans importance) : pas de blocage possible.
# 0.4.1 : danger des la nuit 1 (constate en partie par M). FNAF 1 : Foxy s'active a 3 AM et tue
# souvent vers 5 AM -> il faut la porte gauche OU le moniteur a partir de 4 AM. FNAF 2 : les Toys
# entrent dans le bureau des 2-3 AM -> il faut le masque a partir de 3 AM. Valable aussi pour toute
# nuit suivante (il faut finir la nuit 1 pour y aller). Pas en logique "reckless".
NIGHT1_DANGER: dict[str, list[tuple[int, tuple[str, ...]]]] = {
    # (a partir de quelle heure, au moins un de ces objets) ; plusieurs dangers = tous necessaires.
    # 0.4.2 : le moniteur seul ne suffit pas (Bonnie entre par la gauche et tue quand on baisse le
    # moniteur, constate par M 2 fois) : il faut la porte gauche.
    "FNAF 1": [(4, ("FNAF 1: Left Door",))],
    # 0.6.2 : sans boite a musique, la Marionnette sort la nuit 1 vers 3 h 30 - 4 h 45 (M, 2 morts le 8/12).
    "FNAF 2": [(3, ("FNAF 2: Freddy Mask",)), (4, ("FNAF 2: Music Box",))],
    # FNAF 4 : la nuit 1 est deja dangereuse (Freddles sur le lit, Bonnie et Chica aux portes).
    "FNAF 4": [(2, ("FNAF 4: Flashlight",)), (3, ("FNAF 4: Left Door",)), (3, ("FNAF 4: Right Door",)),
               (3, ("FNAF 4: Close Doors",))],
}


# 0.9.2 : option "progressive_tools" (idee de M, 9/12) : en nuit 1, les outils arrivent avec les heures :
# 1 AM = lampe, 2 AM = porte gauche, 3 AM = porte droite, 4 AM = fermer. Le danger suit le meme rythme.
PROG_TOOLS: dict[str, list[tuple[int, str]]] = {
    "FNAF 4": [(1, "FNAF 4: Flashlight"), (2, "FNAF 4: Left Door"), (3, "FNAF 4: Right Door"), (4, "FNAF 4: Close Doors")],
}
NIGHT1_DANGER_PROG: dict[str, list[tuple[int, tuple[str, ...]]]] = {
    g: [(h + 1, (item,)) for h, item in tools] for g, tools in PROG_TOOLS.items()
}


def survive_any_of(game: str, level: str, night: int, hour: int,
                   progressive: bool = False) -> tuple[tuple[str, ...], ...]:
    """Groupes d'objets : il faut au moins UN objet de CHAQUE groupe (vide = rien de plus). hour 0 = nuit finie."""
    table = NIGHT1_DANGER_PROG if progressive and game in NIGHT1_DANGER_PROG else NIGHT1_DANGER
    if level == "reckless" or game not in table or night < 1:
        return ()
    return tuple(any_of for from_hour, any_of in table[game]
                 if night >= 2 or hour == 0 or hour >= from_hour)


FIRST_NIGHT: dict[str, dict[str, int]] = {
    "FNAF 1": {"bonnie": 1, "chica": 1, "foxy": 1, "freddy": 3, "freddy_power": 1},
    "FNAF 2": {"toy_freddy": 1, "toy_bonnie": 1, "toy_chica": 1, "puppet": 1, "mangle": 2, "foxy": 2,
               "freddy": 3, "bonnie": 3, "chica": 3, "golden": 6},
    "FNAF 3": {"springtrap": 2, "phantom_bb": 2, "phantom_foxy": 3, "phantom_freddy": 3, "phantom_chica": 3,
               "balloon_bb": 1, "cake_mangle": 2, "cake_bb": 3, "cake_chica": 3, "cake_fredbear": 4, "cake_shadow": 5},
    # Plushtrap : mini-jeu apres la nuit 1 (donc "nuit 2"). Fredbear : nuit 5. Nightmare : nuit 7 a 4 AM.
    "FNAF 4": {"freddy": 1, "bonnie": 1, "chica": 1, "cupcake": 1, "foxy": 2, "fredbear": 5, "nightmare": 7,
               "plushtrap": 2, "plushtrap_win": 2},
}

# nombre de nuits possibles par jeu (FNAF 4 : 1 a 7, la nuit 7 = Nightmare)
NIGHT_COUNT: dict[str, int] = {"FNAF 4": 7}


def extra_location_id(game: str, offset: int) -> int:
    return BASE_ID + game_index(game) * 1000 + 900 + offset


def all_location_name_to_id() -> dict[str, int]:
    out: dict[str, int] = {}
    for game in GAMES:
        for night in range(1, NIGHT_COUNT.get(game, MAX_NIGHT - 1) + 1):   # nights 1..6 (FNAF 4 : 1..7)
            for hour in (0, *HOURS):
                out[location_name(game, night, hour)] = location_id(game, night, hour)
        for name, off, _grp, _req in EXTRA.get(game, {}).values():
            out[name] = extra_location_id(game, off)
    return out


# --------------------------------------------------------------------------
# Logic: which abilities are required to be (logically) able to survive.
# This is a DESIGN CHOICE, not a measured fact about the games. Players can
# pick a stricter or looser logic in their YAML.
# --------------------------------------------------------------------------
LOGIC_LEVELS = ("strict", "normal", "reckless")


def night_requirements(game: str, level: str, night: int, gradual: bool = False) -> list[str]:
    """Item names logically needed to survive `night` completely.

    gradual=True (used when hour checks are disabled) asks for at most one more
    ability per night. Without it the first nights would have too few free checks to
    hold the abilities they require, and the seed could not be generated.
    """
    if game == "FNAF 2":
        return _fnaf2_requirements(level, night, gradual)
    if game == "FNAF 3":
        return _fnaf3_requirements(level, night, gradual)
    if game == "FNAF 4":
        return _fnaf4_requirements(level, night, gradual)
    if game != "FNAF 1":
        raise ValueError(f"No logic defined for {game}")
    a = FNAF1_ABILITIES
    ld, rd = a["left_door"][0], a["right_door"][0]
    ll, rl = a["left_light"][0], a["right_light"][0]
    mon = a["monitor"][0]
    priority = [ld, rd, mon, ll, rl]          # order in which abilities become "needed"
    everything = list(priority)
    if night <= 1:
        return []
    if level == "strict":
        reqs = everything
    elif level == "normal":
        reqs = {2: [ld, rd], 3: [ld, rd, mon]}.get(night, everything)
    else:  # reckless: the player accepts more risk
        reqs = {2: [], 3: [ld, rd], 4: [ld, rd, mon]}.get(night, [ld, rd, mon])
    if gradual:
        ordered = [x for x in priority if x in reqs]
        return ordered[: night - 1]
    return reqs


def _fnaf2_requirements(level: str, night: int, gradual: bool) -> list[str]:
    a = FNAF2_ABILITIES
    mask, mon, music = a["mask"][0], a["monitor"][0], a["music_box"][0]
    torch, ll, rl = a["flashlight"][0], a["left_light"][0], a["right_light"][0]
    priority = [mask, mon, music, torch, ll, rl]
    if night <= 1:
        return []
    if level == "strict":
        reqs = list(priority)
    elif level == "normal":
        reqs = {2: [mask, mon, music], 3: [mask, mon, music, torch]}.get(night, list(priority))
    else:  # reckless
        reqs = {2: [mask], 3: [mask, mon, music]}.get(night, [mask, mon, music, torch])
    if gradual:
        ordered = [x for x in priority if x in reqs]
        return ordered[: night - 1]
    return reqs


def _fnaf3_requirements(level: str, night: int, gradual: bool) -> list[str]:
    a = FNAF3_ABILITIES
    mon, audio, vent = a["monitor"][0], a["audio"][0], a["vent_seal"][0]
    rba, rbc, rbv = a["reboot_audio"][0], a["reboot_cams"][0], a["reboot_vent"][0]
    priority = [mon, audio, rbv, rba, rbc, vent]
    if night <= 1:                     # nuit 1 : personne ne peut tuer
        return []
    if level == "strict":
        reqs = list(priority)
    elif level == "normal":
        # 0.7.2 : sans les reboots camera et ventilation, la nuit 3 est quasi impossible (M, 4 morts le 8/12)
        reqs = {2: [mon, audio], 3: [mon, audio, rbv, rbc, rba]}.get(night, list(priority))
    else:  # reckless
        reqs = {2: [mon], 3: [mon, audio, rbv], 4: [mon, audio, rbv, rbc]}.get(night, [mon, audio, rbv, rbc, rba])
    if gradual:
        ordered = [x for x in priority if x in reqs]
        return ordered[: night - 1]
    return reqs


def _fnaf4_requirements(level: str, night: int, gradual: bool) -> list[str]:
    a = FNAF4_ABILITIES
    ld, rd, closet = a["left_door"][0], a["right_door"][0], a["closet"][0]
    shut, torch = a["close"][0], a["flashlight"][0]
    priority = [torch, ld, rd, shut, closet]
    if night <= 1:                     # nuit 1 : voir NIGHT1_DANGER (lampe, portes, fermer)
        return []
    if level in ("strict", "normal"):
        reqs = list(priority)          # Foxy arrive au placard des la nuit 2
    else:  # reckless
        # Hard (M, 10/12) : on peut empecher Foxy d'entrer depuis les portes ; le placard n'est
        # indispensable que contre Fredbear (nuit 5).
        reqs = {2: [torch, ld, rd], 3: [torch, ld, rd, shut], 4: [torch, ld, rd, shut]}.get(night, list(priority))
    if gradual:
        ordered = [x for x in priority if x in reqs]
        return ordered[: night - 1]
    return reqs


def night_rule(game: str, level: str, night: int, gradual: bool = False) -> tuple[tuple[str, ...], int]:
    """(pool, count): surviving `night` needs `count` abilities taken from `pool`.

    Without gradual logic: every listed ability (count == len(pool)).
    With gradual logic (0.2.1): ANY `count` abilities of the game, so the first useful item is not
    always the same one (before, night 2 always asked for the Left Door).
    """
    full = night_requirements(game, level, night)
    if not gradual:
        return tuple(full), len(full)
    pool = tuple(name for name, _off in ABILITIES[game].values())
    return pool, min(night - 1, len(full)) if night > 1 else 0
