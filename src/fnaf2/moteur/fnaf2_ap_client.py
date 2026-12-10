# -*- coding: utf-8 -*-
"""
fnaf2_ap_client.py - client Archipelago pour Five Nights at Freddy's 2 (version 0.4.3).
0.4.3 : (10/12) clic sur le jeu pas au premier plan controle (fenetre sous la souris) ; clic sur un AUTRE ecran
        jamais controle ni refuse (avant : refuse si le jeu etait au premier plan). Comme FNAF 4 0.1.18.

Ce que fait le client :
  - VERROUILLE chaque capacite pas encore recue :
      masque et moniteur (barres du bas), lampe torche (touche Ctrl),
      lumiere gauche et lumiere droite (boutons des conduits), boite a musique (bouton de la camera 11).
    Les boutons restent VISIBLES (sans bip au refus, sauf avec --bip-refus).
  - detecte les nuits gagnees (sauvegarde du jeu) et envoie les checks tout seul ;
  - checks de jumpscare (Freddy, Bonnie, Chica, Foxy, Toy Freddy, Toy Bonnie, Toy Chica, Mangle,
    Golden Freddy, la Marionnette), Honk (nez) et 666 Honks, si actifs dans ton YAML ;
  - pieges : Door Jam (masque), Blackout (lampe + lumieres), Static Burst (moniteur), Power Drain (tout 10 s),
    Music Box Jam, Dead Flashlight, Mask Malfunction ; Battery Pack = bouclier contre le prochain piege ;
  - DeathLink : ta mort part aux autres ; la leur FERME le jeu si tu es en pleine nuit.

Lancement (EN ADMINISTRATEUR, dans le dossier du client) :
    py fnaf2_ap_client.py
Test sans serveur (tout bloque) :             py fnaf2_ap_client.py --hors-ligne
Test sans serveur, tout debloque :            py fnaf2_ap_client.py --hors-ligne --tout-debloque
  (+ --triche : autorise C + D + '+', qui passe la nuit ; bloquee sinon)
Bips : par defaut seulement capacite recue, nuit gagnee et Battery Pack.
  --bip-refus : bip a chaque clic / touche refuse ; --tous-les-bips : tous les bips de test.
Fichiers necessaires : fnaf_scanner.py, fnaf_move_test.py. Paquets : numpy, websockets.
Journal : fnaf2_ap_log.txt     Etat : fnaf2_ap_status.txt
"""
import asyncio, ctypes, json, os, queue, random, struct, sys, threading, time, uuid
if "--bip-refus" in sys.argv or "--tous-les-bips" in sys.argv:
    os.environ["FNAF2_BIP_REFUS"] = "1"     # lu par le processus d'interception (bip a chaque refus)
from collections import Counter, deque
from ctypes import wintypes
from datetime import datetime

GAME = "Five Nights at Freddy's 2"
GAME_TAG = "FNAF 2"
CLIENT_VERSION = "0.4.4"
COMPATIBLE_WORLDS = ("0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "0.10")
AP_VERSION = {"major": 0, "minor": 6, "build": 8, "class": "Version"}
EXE = "FiveNightsatFreddys2.exe"
LOG = "fnaf2_ap_log.txt"
STATUS = "fnaf2_ap_status.txt"
CONFIG = "fnaf2_ap_config.txt"
PROGRESS = "fnaf2_ap_progress.json"

# --- identifiants (copies EXACTES de data.py de l'APWorld 0.3.0) ---
BASE_ID = 7_460_000
GI = 2                                   # index de FNAF 2
ABILITIES = [                            # (cle, nom affiche, nom Archipelago, decalage)
    ("MASK", "Masque", "FNAF 2: Freddy Mask", 1),
    ("MON", "Moniteur", "FNAF 2: Camera Monitor", 2),
    ("TORCH", "Lampe torche", "FNAF 2: Flashlight", 3),
    ("LG", "Lumiere gauche", "FNAF 2: Left Vent Light", 4),
    ("LD", "Lumiere droite", "FNAF 2: Right Vent Light", 5),
    ("MUSIC", "Boite a musique", "FNAF 2: Music Box", 6),
]
EMOJI = {'MASK': '🎭', 'MON': '📺', 'TORCH': '🔦', 'LG': '💡', 'LD': '💡', 'MUSIC': '🎵'}
ORDER = [a[0] for a in ABILITIES]
KEY_NAMES = {a[0]: a[1] for a in ABILITIES}
ABILITY_IDS = {BASE_ID + 100 * GI + a[3]: (a[0], a[2]) for a in ABILITIES}

ID_BATTERY, ID_CUPCAKE = BASE_ID + 1, BASE_ID + 2
ID_POWER_DRAIN, ID_DOOR_JAM, ID_BLACKOUT, ID_STATIC = BASE_ID + 11, BASE_ID + 12, BASE_ID + 13, BASE_ID + 14
ID_MUSIC_JAM, ID_DEAD_TORCH, ID_MASK_FAIL = BASE_ID + 15, BASE_ID + 16, BASE_ID + 17
TRAPS = {   # id -> (nom, cles bloquees, secondes)
    ID_POWER_DRAIN: ("Power Drain", ORDER, 10),
    ID_DOOR_JAM: ("Door Jam", ["MASK"], 15),
    ID_BLACKOUT: ("Blackout", ["TORCH", "LG", "LD"], 20),
    ID_STATIC: ("Static Burst", ["MON"], 15),
    ID_MUSIC_JAM: ("Music Box Jam", ["MUSIC"], 20),
    ID_DEAD_TORCH: ("Dead Flashlight", ["TORCH"], 20),
    ID_MASK_FAIL: ("Mask Malfunction", ["MASK"], 15),
}


def night_location_id(night):
    return BASE_ID + GI * 1000 + night * 10


def hour_location_id(night, hour):
    return night_location_id(night) + hour


# une nuit de FNAF 2 dure 429 s (mesure le 7/12) : 6 heures de 71,5 s. +2 s de marge : jamais en avance.
HOUR_AT = {h: 71.5 * h + 2 for h in range(1, 6)}

EXTRA = {   # cle -> (decalage, nom Archipelago, libelle)
    "freddy": (1, "FNAF 2: Jumpscared by Withered Freddy", "Jumpscare de Freddy"),
    "bonnie": (2, "FNAF 2: Jumpscared by Withered Bonnie", "Jumpscare de Bonnie"),
    "chica": (3, "FNAF 2: Jumpscared by Withered Chica", "Jumpscare de Chica"),
    "foxy": (4, "FNAF 2: Jumpscared by Withered Foxy", "Jumpscare de Foxy"),
    "toy_freddy": (5, "FNAF 2: Jumpscared by Toy Freddy", "Jumpscare de Toy Freddy"),
    "toy_bonnie": (6, "FNAF 2: Jumpscared by Toy Bonnie", "Jumpscare de Toy Bonnie"),
    "toy_chica": (7, "FNAF 2: Jumpscared by Toy Chica", "Jumpscare de Toy Chica"),
    "mangle": (8, "FNAF 2: Jumpscared by Mangle", "Jumpscare de Mangle"),
    "golden": (9, "FNAF 2: Jumpscared by Golden Freddy", "Jumpscare de Golden Freddy"),
    "puppet": (11, "FNAF 2: Jumpscared by The Puppet", "Jumpscare de la Marionnette"),
    "honk": (12, "FNAF 2: Honk Freddy's Nose", "Honk (nez)"),
    "honk666": (13, "FNAF 2: Honk 666 Times", "666 Honks"),
}
EXTRA_IDS = {k: BASE_ID + GI * 1000 + 900 + v[0] for k, v in EXTRA.items()}
EXTRA_LABELS = {k: v[2] for k, v in EXTRA.items()}
HONK_GOAL = 666


def _r(a, b):
    return set(range(a, b + 1))


# numeros d'image (+120) de l'image plein ecran du jumpscare (-8 = 9, -4 = 21), mesures le 7/12.
# 347-348 (Toy Freddy ou Chica) et 288-294 (parasites des cameras) sont exclus expres.
JUMPSCARE_FRAMES = {
    "freddy": _r(301, 313), "foxy": _r(315, 329), "toy_freddy": _r(332, 346), "chica": _r(349, 359),
    "toy_bonnie": _r(442, 454), "bonnie": _r(455, 469), "toy_chica": _r(470, 483), "mangle": _r(484, 496),
    "golden": _r(241, 276) | {377}, "puppet": (_r(282, 299) - _r(288, 294)) | {196, 375, 376},
}
JS_MIN = 5            # images DIFFERENTES de la plage, vues en 3 s, pour reconnaitre un jumpscare
JS_MIN_END = 4        # a la fin de la nuit (rattrapage sur les 8 dernieres secondes)
JS_TAG = (9, 21)      # mots -8 et -4 de l'enregistrement du jumpscare

# --- objets du jeu (FNAF 2, plein ecran etire 1024 x 768) ---
GAME_W, GAME_H = 1024, 768
BAR = (544, 74)                        # barres du masque (gauche) et du moniteur (droite)
VENT = (92, 141)                       # boutons des lumieres des conduits
MUSIC_SIZES = {(156, 65), (142, 37)}   # bouton de la boite a musique
NOSE = (11, 11)
GAME_OVER = {(692, 45), (206, 27), (36, 18), (48, 18), (22, 42)}
SHIFT = 5000
MARGIN = 3
MARGIN_VENT = 12            # tout le cadre du bouton LIGHT, pas seulement le carre
END_WATCH = 15.0
CUSTOM_SCREEN = {(125, 125): 8, (34, 52): 10}   # portraits + fleches de l ecran de reglage (mesure le 7/12)
CUSTOM_TO_NIGHT = 30.0
HOT_MARGIN = 8 * 1024 * 1024
TEST_DL_AFTER = 60


def ts():
    return datetime.now().strftime("%H:%M:%S")


def out(m):
    line = "[%s] %s" % (ts(), m)
    try:
        print(line, flush=True)
    except UnicodeEncodeError:          # console qui ne sait pas afficher les emojis
        print(line.encode("ascii", "replace").decode(), flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


# Bips : par defaut, seulement capacite recue, nuit gagnee et Battery Pack (keep=True).
# Option --tous-les-bips : tous les bips de test (debut de nuit, checks, refus, pieges...).
ALL_BEEPS = "--tous-les-bips" in sys.argv


def beep(fr, d=120, n=1, keep=False):
    if not (keep or ALL_BEEPS):
        return
    def run():
        try:
            import winsound
            for _ in range(n):
                winsound.Beep(fr, d); time.sleep(0.05)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


def classify_frames(samples, need):
    """samples : [(t, image)]. Cle du jumpscare dont au moins `need` images differentes sont passees."""
    vals = {v for _t, v in samples}
    best, n_best = None, 0
    for key, frames in JUMPSCARE_FRAMES.items():
        n = len(vals & frames)
        if n >= need and n > n_best:
            best, n_best = key, n
    return best


def fullscreen_records(raw, base):
    """Enregistrements >= 1000x700 dont le rectangle commence en 0,0."""
    import numpy as np
    v = np.frombuffer(raw[: len(raw) // 4 * 4], dtype="<i4")
    if len(v) < 40:
        return []
    m = len(v) - 18
    idx = np.flatnonzero((v[4:4 + m] >= 1000) & (v[4:4 + m] <= 1700) & (v[5:5 + m] >= 700) & (v[5:5 + m] <= 1000))
    res = []
    for i in idx:
        for g in range(0, 9):
            r = i + 6 + g
            if v[r] == 0 and v[r + 1] == 0 and v[r + 2] == v[i + 4] and v[r + 3] == v[i + 5] \
                    and v[i] == v[i + 2] and v[i + 1] == v[i + 3]:
                res.append(int(i) * 4)
                break
    return res


def read_save(path):
    d = {}
    try:
        with open(path, "rb") as f:
            for line in f.read().decode("latin-1").splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    try:
                        d[k.strip().lower()] = int(v.strip())
                    except ValueError:
                        pass
    except OSError:
        pass
    return d


def save_progress_of(before, after):
    """Nuit gagnee d'apres la sauvegarde avant / apres la nuit (None si rien n'indique une victoire)."""
    lb, la = before.get("level", 0), after.get("level", 0)
    if la > lb:
        return lb if 1 <= lb <= 6 else (1 if lb < 1 else None)
    if after.get("beatgame", 0) > before.get("beatgame", 0):
        return 5
    if after.get("beat6", 0) > before.get("beat6", 0):
        return 6
    return None


KNOWN = "fnaf2_ap_memoire.txt"


def load_known():
    try:
        with open(KNOWN, "r", encoding="utf-8") as f:
            return [int(x, 16) for x in f.read().split()][:6]
    except (OSError, ValueError):
        return []


def save_known(a, known):
    lst = [a] + [x for x in known if abs(x - a) > HOT_MARGIN]
    lst = lst[:6]
    try:
        with open(KNOWN, "w", encoding="utf-8") as f:
            f.write(" ".join("%X" % x for x in lst))
    except OSError:
        pass
    return lst


def fast_scan(be, workers=4, chunk=4 * 1024 * 1024):
    """Comme scan_objects, mais lit et analyse la memoire en 4 fils a la fois (environ 3 fois plus rapide)."""
    import numpy as np
    from concurrent.futures import ThreadPoolExecutor
    from fnaf_move_test import find_positions
    jobs = []
    for base, size in be.regions():
        off = 0
        while off < size:
            n = min(chunk + 128, size - off)       # 128 octets de recouvrement : rien n'est coupe en deux
            jobs.append((base + off, n))
            off += chunk

    def one(job):
        start, n = job
        d = be.read(start, n)
        if d is None or len(d) < 64:
            return []
        v = np.frombuffer(d, dtype="<i4", count=len(d) // 4)
        res = []
        for i, g in find_positions(v):
            a = start + i * 4
            if a >= start + chunk:
                continue                          # dans le recouvrement : vu par le morceau suivant
            res.append(dict(addr=a, gap=g, w=int(v[i + 4]), h=int(v[i + 5]),
                            fx=a, fl=a + (6 + g) * 4, ft=a + (7 + g) * 4, fr=a + (8 + g) * 4))
        return res

    with ThreadPoolExecutor(workers) as ex:
        return [o for part in ex.map(one, jobs) for o in part]


def menu_cluster(objs):
    """Objets de l'ecran affiche : le bloc d'adresses contigues autour de la mediane."""
    cand = sorted(o["addr"] for o in objs if 8 <= o["w"] <= 1100 and 8 <= o["h"] <= 800)
    if len(cand) < 5:
        return []
    mid = cand[len(cand) // 2]
    return [o for o in objs if abs(o["addr"] - mid) < 0x8000 and 8 <= o["w"] <= 1100 and 8 <= o["h"] <= 800][:60]


def scan_process(pid_v, ctl, q):
    """Processus de recherche complete : tourne en boucle hors des nuits, sans jamais ralentir le reste."""
    from fnaf_scanner import WindowsBackend
    be = None; cur = 0
    while True:
        if not ctl.value or not pid_v.value:
            time.sleep(0.02); continue
        if be is None or cur != pid_v.value:
            try:
                be = WindowsBackend(EXE); cur = be.pid
            except Exception:
                be = None; time.sleep(1); continue
        t0 = time.time()
        try:
            objs = fast_scan(be)
        except Exception:
            be = None; continue
        c = Counter((o["w"], o["h"]) for o in objs)
        night = c[BAR] >= 2 and c[VENT] >= 2
        custom = bool(CUSTOM_SCREEN) and all(c[sz] >= n for sz, n in CUSTOM_SCREEN.items())
        keep = [o for o in objs if (o["w"], o["h"]) in (BAR, VENT, NOSE) or (o["w"], o["h"]) in MUSIC_SIZES] if night else []
        known_menu = (not night) and (custom or c[(222, 31)] >= 1 or c[(222, 34)] >= 1
                                      or sum(1 for sz in GAME_OVER if c[sz]) >= 2)
        q.put((t0, time.time() - t0, night, keep, custom, menu_cluster(objs) if known_menu else []))


class Window:
    """Ne lit que [lo, hi[ de la memoire du jeu (recherche rapide)."""
    def __init__(self, be, lo, hi):
        self.be, self.lo, self.hi = be, lo, hi

    def regions(self):
        res = []
        for base, size in self.be.regions():
            a, b = max(base, self.lo), min(base + size, self.hi)
            if a < b:
                res.append((a, b - a))
        return res

    def read(self, a, n):
        return self.be.read(a, n)


# ============================================================================
class Shared:
    def __init__(self):
        self.lock = threading.Lock()
        self.unlocked = set()
        self.trap_until = {}
        self.events = queue.Queue()
        self.game_state = "jeu non lance"
        self.kill_request = 0.0
        self.pid = None
        self.win = None          # (x, y, largeur, hauteur) de la fenetre du jeu au premier plan, sinon None
        self.rects = []          # [(cle, (g, h, d, b))] boutons a surveiller, coordonnees du jeu
        self.block_cheat = True  # triche C + D + "+" (passe la nuit) bloquee
        self.pre_block = False   # une nuit se prepare : clics refuses tant que les boutons ne sont pas trouves

    def locked(self, key, now=None):
        now = now or time.time()
        with self.lock:
            return key not in self.unlocked or self.trap_until.get(key, 0) > now


# ============================================================================
# Interception souris / clavier (les boutons restent visibles)
# ============================================================================
LRESULT = ctypes.c_ssize_t
if sys.platform == "win32":
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)


class MSLL(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long), ("mouseData", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class KBLL(ctypes.Structure):
    _fields_ = [("vk", wintypes.DWORD), ("scan", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]


class PT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class RC(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


CTRL_KEYS = (0x11, 0xA2, 0xA3)


# memoire partagee avec le processus d'interception (un processus a part : les recherches en memoire
# du client ne peuvent jamais le ralentir, sinon Windows laisserait passer les clics)
SHM_WIN, SHM_PRE, SHM_CHEAT, SHM_LOCK, SHM_N, SHM_PID, SHM_R = 0, 5, 6, 7, 8, 9, 10
MAX_RECTS = 16
KEY_CODE = {"LG": 1, "LD": 2, "MUSIC": 3, "NOSE": 4, "MASK": 5, "MON": 6}
CLICK_KEYS = ("LG", "LD", "MUSIC")        # boutons dont le CLIC est refuse
BAR_KEYS = ("MASK", "MON")                 # barres : la souris ne peut pas y ENTRER si verrouillees
BAR_MARGIN = 8
LOCK_BIT = {"MASK": 1, "MON": 2, "TORCH": 4, "LG": 8, "LD": 16, "MUSIC": 32}


def hook_process(shm, q):
    """Processus d'interception : refuse les clics / touches des capacites verrouillees."""
    # bip a chaque refus : seulement avec l'option --bip-refus (silencieux par defaut, comme FNAF 1)
    refus_bip = os.environ.get("FNAF2_BIP_REFUS") == "1"
    u = ctypes.WinDLL("user32"); k = ctypes.WinDLL("kernel32")
    k.GetModuleHandleW.restype = wintypes.HMODULE
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    u.SetWindowsHookExW.restype = ctypes.c_void_p
    u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    u.CallNextHookEx.restype = LRESULT
    u.GetMessageW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
    hooks = {}; last = {"ctrl": 0.0}
    code_key = {v: k_ for k_, v in KEY_CODE.items()}

    def locked(key):
        return bool(shm[SHM_LOCK] & LOCK_BIT[key])

    try:
        u.SetProcessDPIAware()      # coordonnees en vrais pixels partout dans ce processus (ecrans a 125 % et plus)
    except Exception:
        pass
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u.GetCursorPos.argtypes = [ctypes.c_void_p]
    st = {"down": False}

    u.WindowFromPoint.argtypes = [PT]
    u.WindowFromPoint.restype = ctypes.c_void_p
    u.GetAncestor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    u.GetAncestor.restype = ctypes.c_void_p

    def game_win(x=None, y=None):
        """Fenetre du jeu : au premier plan, ou sous la souris (clic qui remet le jeu au premier plan)."""
        cands = [u.GetForegroundWindow()]
        if x is not None:
            hw2 = u.WindowFromPoint(PT(x, y))
            if hw2:
                cands.append(u.GetAncestor(ctypes.c_void_p(hw2), 2) or hw2)
        hw = None
        for c_ in cands:
            pid = ctypes.c_ulong(0)
            u.GetWindowThreadProcessId(ctypes.c_void_p(c_), ctypes.byref(pid))
            if shm[SHM_PID] and pid.value == shm[SHM_PID]:
                hw = c_
                break
        if hw is None:
            return None
        rc = RC(); o = PT()
        u.GetClientRect(ctypes.c_void_p(hw), ctypes.byref(rc)); u.ClientToScreen(ctypes.c_void_p(hw), ctypes.byref(o))
        if rc.r <= 0 or rc.b <= 0:
            return None
        return (o.x, o.y, rc.r, rc.b)

    def to_game(x, y, w):
        return ((x - w[0]) * GAME_W / w[2], (y - w[1]) * GAME_H / w[3])

    def hits(g):
        res = []
        for i in range(min(shm[SHM_N], MAX_RECTS)):
            c0 = SHM_R + 5 * i
            if shm[c0 + 1] <= g[0] < shm[c0 + 3] and shm[c0 + 2] <= g[1] < shm[c0 + 4]:
                res.append(code_key.get(shm[c0]))
        return res

    @HOOKPROC
    def mouse_proc(n, wp, lp):
        try:
            if n == 0 and wp == 0x202:
                st["down"] = False
            elif n == 0 and wp in (0x201, 0x200):
                m = ctypes.cast(lp, ctypes.POINTER(MSLL)).contents      # position du message (vrais pixels)
                w = game_win(m.x, m.y)
                g = to_game(m.x, m.y, w) if w else None
                if w and not (0 <= g[0] < GAME_W and 0 <= g[1] < GAME_H):
                    w = None                                              # hors du jeu (autre ecran) : libre
                if w:
                    if wp == 0x200:
                        # barre du masque / du moniteur verrouillee : le curseur ne peut pas entrer dedans
                        # (s'il y est deja, il peut en sortir librement)
                        bad = [k_ for k_ in hits(g) if k_ in BAR_KEYS and locked(k_)]
                        if bad:
                            cur = PT()
                            u.GetCursorPos(ctypes.byref(cur))
                            if not any(k_ in bad for k_ in hits(to_game(cur.x, cur.y, w))):
                                q.put(("barre", bad[0]))
                                return 1
                    if wp == 0x201:
                        if shm[SHM_PRE] and (locked("LG") or locked("LD") or locked("MUSIC")):
                            q.put(("pre",))
                            return 1
                        hit = hits(g)
                        if "NOSE" in hit:
                            q.put(("nose",))
                        elif any(key in CLICK_KEYS and locked(key) for key in hit):
                            q.put(("refus", ",".join(k_ for k_ in hit if k_ in CLICK_KEYS)))
                            (refus_bip and beep(400, 80, keep=True))
                            return 1
                        st["down"] = True
                        q.put(("passe", int(g[0]), int(g[1])))
                    elif st["down"]:
                        # bouton maintenu en glissant sur une capacite verrouillee : on "relache" le clic pour le jeu
                        if any(key in CLICK_KEYS and locked(key) for key in hits(g)):
                            st["down"] = False
                            u.mouse_event(0x0004, 0, 0, 0, 0)
                            q.put(("glisse",))
                            (refus_bip and beep(400, 80, keep=True))
                            return 1
        except Exception:
            pass
        return u.CallNextHookEx(hooks.get("m"), n, wp, lp)

    @HOOKPROC
    def key_proc(n, wp, lp):
        try:
            if n == 0 and shm[SHM_WIN]:
                kb = ctypes.cast(lp, ctypes.POINTER(KBLL)).contents
                if kb.vk in (0x6B, 0xBB) and shm[SHM_CHEAT]:
                    if wp in (0x100, 0x104):
                        q.put(("cheat",)); (refus_bip and beep(400, 80, keep=True))
                    return 1
                if kb.vk in CTRL_KEYS and locked("TORCH"):
                    if wp in (0x100, 0x104) and time.time() - last["ctrl"] > 0.6:
                        (refus_bip and beep(400, 80, keep=True))
                    last["ctrl"] = time.time()
                    return 1
        except Exception:
            pass
        return u.CallNextHookEx(hooks.get("k"), n, wp, lp)

    hmod = k.GetModuleHandleW(None)
    hooks["m"] = u.SetWindowsHookExW(14, mouse_proc, hmod, 0)
    hooks["k"] = u.SetWindowsHookExW(13, key_proc, hmod, 0)
    q.put(("hooks", bool(hooks["m"]), bool(hooks["k"])))
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        pass


class Hooks(threading.Thread):
    """Lance le processus d'interception et lui recopie l'etat 100 fois par seconde."""
    def __init__(self, shared):
        super().__init__(daemon=True)
        self.sh = shared

    def run(self):
        import multiprocessing as mp
        shm = mp.Array("i", SHM_R + 5 * MAX_RECTS, lock=False)
        q = mp.Queue()
        self.sh.shm = shm
        proc = mp.Process(target=hook_process, args=(shm, q), daemon=True)
        proc.start()
        last_bar = {}
        while True:
            time.sleep(0.01)
            sh = self.sh
            w = sh.win
            if w:
                shm[1], shm[2], shm[3], shm[4] = w
            shm[SHM_WIN] = 1 if w else 0
            shm[SHM_PID] = sh.pid or 0
            shm[SHM_PRE] = 1 if sh.pre_block else 0
            shm[SHM_CHEAT] = 1 if sh.block_cheat else 0
            now = time.time()
            shm[SHM_LOCK] = sum(bit for key, bit in LOCK_BIT.items() if sh.locked(key, now))
            rects = sh.rects[:MAX_RECTS]
            for i, (key, (a, b, c, d)) in enumerate(rects):
                c0 = SHM_R + 5 * i
                shm[c0], shm[c0 + 1], shm[c0 + 2], shm[c0 + 3], shm[c0 + 4] = KEY_CODE[key], int(a), int(b), int(c), int(d)
            shm[SHM_N] = len(rects)
            while not q.empty():
                ev = q.get()
                if ev[0] == "nose":
                    sh.events.put(("nose",))
                elif ev[0] == "glisse":
                    out("(bouton maintenu en glissant sur une capacite verrouillee : clic relache)")
                elif ev[0] == "pre":
                    out("(clic refuse : la nuit se prepare)")
                elif ev[0] == "refus":
                    out("(clic refuse sur %s)" % ev[1])
                elif ev[0] == "barre":
                    if time.time() - last_bar.get(ev[1], 0) > 3:
                        out("(souris bloquee au bord de la barre %s : verrouillee)"
                            % ("du moniteur" if ev[1] == "MON" else "du masque"))
                    last_bar[ev[1]] = time.time()
                elif ev[0] == "passe" and sh.pre_block is False and sh.game_state.startswith("nuit") is False \
                        and sh.game_state != "menu":
                    pass
                elif ev[0] == "passe" and sh.game_state == "menu":
                    out("(clic laisse passer au menu en %d,%d)" % (ev[1], ev[2]))
                elif ev[0] == "cheat":
                    out("Triche C + D + '+' bloquee (elle passerait la nuit).")
                elif ev[0] == "hooks" and not (ev[1] and ev[2]):
                    out("ATTENTION : interception souris/clavier impossible (lance en ADMINISTRATEUR).")
            if not proc.is_alive():
                out("Le processus d'interception s'est arrete : relance.")
                proc = mp.Process(target=hook_process, args=(shm, q), daemon=True)
                proc.start()


# ============================================================================
# Cote jeu
# ============================================================================
class GameLink(threading.Thread):
    def __init__(self, shared):
        super().__init__(daemon=True)
        self.sh = shared

    def run(self):
        import multiprocessing as mp
        self.scan_pid = mp.Value("i", 0, lock=False)
        self.scan_ctl = mp.Value("i", 0, lock=False)
        self.scan_q = mp.Queue()
        mp.Process(target=scan_process, args=(self.scan_pid, self.scan_ctl, self.scan_q), daemon=True).start()
        while True:
            try:
                self.session()
            except Exception as e:
                out("Erreur cote jeu : %r (nouvel essai dans 3 s)" % (e,))
            self.sh.rects = []; self.sh.win = None
            time.sleep(3)

    def session(self):
        import numpy as np
        from fnaf_scanner import WindowsBackend
        from fnaf_move_test import scan_objects
        try:
            be = WindowsBackend(EXE)
        except RuntimeError:
            self.sh.game_state = "jeu non lance"
            return
        k = be.k
        hp = k.OpenProcess(0x0439, False, be.pid) or k.OpenProcess(0x0438, False, be.pid)
        if not hp:
            out("Impossible d'ecrire dans le jeu : lance le client EN ADMINISTRATEUR.")
            time.sleep(10)
            return
        for fn in (k.WriteProcessMemory, k.ReadProcessMemory):
            fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                           ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
            fn.restype = ctypes.c_int
        k.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        k.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        u = ctypes.WinDLL("user32")
        u.GetForegroundWindow.restype = ctypes.c_void_p
        u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        u.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        u.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

        def alive():
            c = ctypes.c_ulong(0)
            return bool(k.GetExitCodeProcess(hp, ctypes.byref(c))) and c.value == 259

        def rdn(a, n):
            b = ctypes.create_string_buffer(n); g = ctypes.c_size_t(0)
            if not k.ReadProcessMemory(hp, ctypes.c_void_p(a), b, n, ctypes.byref(g)) or g.value != n:
                return None
            return b.raw

        def rd(a):
            r = rdn(a, 4)
            return None if r is None else struct.unpack("<i", r)[0]

        def wr(a, v):
            b = ctypes.create_string_buffer(struct.pack("<i", v), 4); g = ctypes.c_size_t(0)
            return bool(k.WriteProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)))

        def rd_block(a0, a1):
            parts = []; ok = 0; a = a0
            while a < a1:
                n = min(0x1000 - (a % 0x1000), a1 - a)
                r = rdn(a, n)
                parts.append(r if r is not None else bytes(n)); ok += r is not None
                a += n
            return b"".join(parts), ok

        def game_fg():
            hw = u.GetForegroundWindow()
            pid = ctypes.c_ulong(0)
            u.GetWindowThreadProcessId(ctypes.c_void_p(hw), ctypes.byref(pid))
            if pid.value != be.pid:
                return None
            rc = RC(); o = PT()
            u.GetClientRect(ctypes.c_void_p(hw), ctypes.byref(rc)); u.ClientToScreen(ctypes.c_void_p(hw), ctypes.byref(o))
            return (o.x, o.y, rc.r - rc.l, rc.b - rc.t)

        save = os.path.join(os.environ.get("APPDATA", ""), "MMFApplications", "freddy2")

        def mtime():
            try:
                return os.path.getmtime(save)
            except OSError:
                return None

        out("Jeu detecte (processus %d)." % be.pid)
        self.sh.pid = be.pid
        self.scan_pid.value = be.pid
        self.sh.game_state = "menu"
        st = {"stop": False, "hook_objs": [], "night": False, "bar_rects": []}
        js = {"blk": None, "frames": deque(maxlen=4000), "sent": None, "tick": 0}

        # --- fil 1 : fenetre du jeu + rectangles des boutons pour l'interception (100 fois par seconde)
        def updater():
            while not st["stop"]:
                time.sleep(0.01)
                try:
                    self.sh.win = game_fg()
                    # barres du masque / moniteur : position d'origine (avant decalage), fixe pendant la nuit
                    rects = [(k_, (a - BAR_MARGIN, b - BAR_MARGIN, c + BAR_MARGIN, d + BAR_MARGIN))
                             for k_, o, (a, b, c, d) in st["bar_rects"]
                             if self.sh.game_state.startswith("nuit") and rd(o["addr"] + 16) == o["w"]
                             and rd(o["addr"] + 20) == o["h"]]
                    for key, o in st["hook_objs"]:
                        L, T = rd(o["fl"]), rd(o["ft"])
                        if L is not None and T is not None and rd(o["addr"] + 16) == o["w"]:
                            mg = MARGIN_VENT if key in ("LG", "LD") else MARGIN
                            rects.append((key, (L - mg, T - mg, L + o["w"] + mg, T + o["h"] + mg)))
                    self.sh.rects = rects
                except Exception:
                    pass

        # --- fil 2 : image plein ecran du jumpscare (environ 40 lectures par seconde)
        def js_watch():
            while not st["stop"]:
                blk = js["blk"]
                if not st["night"] or blk is None:
                    time.sleep(0.05); continue
                raw, ok = rd_block(*blk)
                t = time.time()
                if ok:
                    for o in fullscreen_records(raw, blk[0]):
                        if o < 8 or o + 124 > len(raw):
                            continue
                        w = struct.unpack_from("<2i", raw, o - 8)
                        if w == JS_TAG:
                            js["frames"].append((t, struct.unpack_from("<i", raw, o + 120)[0]))
                    js["tick"] += 1
                    if js["sent"] is None and js["tick"] % 5 == 0:
                        key = classify_frames([(tt, v) for tt, v in js["frames"] if t - tt <= 3], JS_MIN)
                        if key:
                            js["sent"] = key
                            extra_event(key, "pendant le jumpscare")
                time.sleep(0.01)

        def extra_event(key, why):
            out("%s (%s)." % (EXTRA_LABELS[key], why))
            beep(2200, 70, 2)
            self.sh.events.put(("extra", key))

        threading.Thread(target=updater, daemon=True).start()
        threading.Thread(target=js_watch, daemon=True).start()

        bars, forced, written = [], {}, {}
        zones = {}           # MASK / MON -> objet barre
        night = None; night_t = 0.0; save_before = {}; end_t = None; last_scan = 0.0; last_check = 0.0
        killed = False
        last_hot = 0.0
        known = load_known()                   # adresses des barres lors des nuits precedentes (meme d'anciennes parties)
        hot = None
        full = {"busy": False, "res": None, "menu": None}
        menu = {"watch": [], "gone": 0.0}       # objets du menu affiche ; s'ils disparaissent, une nuit arrive
        hours = {"n": 0}
        last_mw = 0.0
        custom = {"now": False, "seen": 0.0}     # Custom Night : aucune nuit ni heure de l'histoire

        def objs_of(res, size):
            return [o for o in res[1] if (o["w"], o["h"]) == size]

        def is_custom_screen(objs):
            c = Counter((o["w"], o["h"]) for o in objs)
            return bool(CUSTOM_SCREEN) and all(c[sz] >= n for sz, n in CUSTOM_SCREEN.items())

        def is_night(objs):
            c = Counter((o["w"], o["h"]) for o in objs)
            return c[BAR] >= 2 and c[VENT] >= 2

        def still_there(o):
            return rd(o["addr"] + 16) == o["w"] and rd(o["addr"] + 20) == o["h"]

        def setup_night(objs):
            nonlocal zones, forced, written, bars
            bars = sorted([o for o in objs if (o["w"], o["h"]) == BAR], key=lambda o: rd(o["fl"]) or 0)
            zones = {"MASK": bars[0], "MON": bars[-1]}
            br = []
            for k_, o in zones.items():
                L, T = rd(o["fl"]), rd(o["ft"])
                if L is not None and T is not None:
                    if L > SHIFT // 2:          # deja decalee : on revient a la vraie position
                        L -= SHIFT
                    br.append((k_, o, (L, T, L + o["w"], T + o["h"])))
            st["bar_rects"] = br
            forced = {}; written = {}
            vents = sorted([o for o in objs if (o["w"], o["h"]) == VENT], key=lambda o: rd(o["fl"]) or 0)
            hk = [("LG", vents[0]), ("LD", vents[-1])]
            hk += [("MUSIC", o) for o in objs if (o["w"], o["h"]) in MUSIC_SIZES]
            hk += [("NOSE", o) for o in objs if (o["w"], o["h"]) == NOSE]
            st["hook_objs"] = hk
            # zone de l'image plein ecran du jumpscare : autour des objets du bureau
            near = [o["addr"] for o in objs if abs(o["addr"] - bars[0]["addr"]) < 0x80000
                    and o["w"] >= 100 and o["h"] >= 60]
            js["blk"] = (min(near) - 0x4000, max(near) + 0x10000)
            js["frames"].clear(); js["sent"] = None

        def release(key):
            f = forced.pop(key, None)
            if f and still_there(zones[key]):
                for a, v in f.items():
                    wr(a, v)
            for a in (f or {}):
                written.pop(a, None)

        def grab(key):
            o = zones[key]; f = {}
            for a in (o["fx"], o["fl"], o["fr"]):
                v = rd(a)
                if v is not None:
                    f[a] = v
            forced[key] = f

        def finish(kind, extra_txt=""):
            nonlocal end_t
            if kind == "win":
                n = save_progress_of(save_before, read_save(save))
                for h in range(hours["n"] + 1, 6):
                    self.sh.events.put(("hour", n, h))
                hours["n"] = 5
                out("VICTOIRE : nuit %s gagnee !%s (nuit finie %.1f s apres son debut)" % (n, extra_txt, end_t - night_t))
                beep(2000, 100, 3, keep=True)
                self.sh.events.put(("win", n))
            elif kind == "death":
                out("Mort pendant la nuit %s%s." % (night, extra_txt))
                self.sh.events.put(("death", night))
            end_t = None
            self.sh.game_state = "menu"

        try:
            while alive():
                time.sleep(0.01)
                t = time.time()
                if self.sh.kill_request:
                    req = self.sh.kill_request; self.sh.kill_request = 0.0
                    if st["night"] and t - req < 5:
                        out("DeathLink : fermeture du jeu (la nuit %s est perdue, comme une mort)." % night)
                        beep(300, 600)
                        killed = True
                        k.TerminateProcess(hp, 0)
                        time.sleep(1)
                        continue
                    out("DeathLink ignore : tu n'es pas en pleine nuit.")
                if st["night"] or end_t is not None:
                    self.scan_ctl.value = 0
                if st["night"]:
                    if t - last_check > 0.2:
                        last_check = t
                        if not all(still_there(o) for o in bars):
                            st["night"] = False; st["hook_objs"] = []; st["bar_rects"] = []; self.sh.rects = []
                            forced = {}; written = {}
                            end_t = t
                            self.sh.game_state = "fin de nuit %s" % night
                            continue
                    while hours["n"] < 5 and t - night_t >= HOUR_AT[hours["n"] + 1]:
                        hours["n"] += 1
                        if not custom["now"]:
                            self.sh.events.put(("hour", night, hours["n"]))
                    for key in ("MASK", "MON"):
                        want = self.sh.locked(key, t)
                        if want and key not in forced:
                            grab(key)
                        elif not want and key in forced:
                            release(key)
                    for f in forced.values():
                        for a in list(f):
                            cur = rd(a)
                            if cur is not None and cur != written.get(a):
                                f[a] = cur
                                wr(a, cur + SHIFT); written[a] = cur + SHIFT
                elif end_t is not None:
                    if t - last_scan < 0.4:
                        continue
                    last_scan = t
                    if save_progress_of(save_before, read_save(save)) is not None and mtime() != save_before.get("_mt"):
                        finish("win"); continue
                    objs = fast_scan(be)
                    sizes = Counter((o["w"], o["h"]) for o in objs)
                    late = classify_frames([(tt, v) for tt, v in js["frames"] if end_t - tt <= 8], JS_MIN_END) \
                        if js["sent"] is None else None
                    if late:
                        js["sent"] = late
                        extra_event(late, "vu juste avant la fin de la nuit")
                    if sizes[BAR] >= 2 and sizes[VENT] >= 2:
                        setup_night(objs); st["night"] = True; end_t = None; last_check = t
                        out("Boutons retrouves : la nuit %s continue, verrous remis." % night)
                        self.sh.game_state = "nuit %s" % night
                        continue
                    if any(sizes[s] for s in GAME_OVER) or js["sent"]:
                        if t - end_t > 2.5 or any(sizes[s] for s in GAME_OVER):
                            finish("death", " (%s)" % ("ecran Game Over" if any(sizes[s] for s in GAME_OVER)
                                                       else EXTRA_LABELS[js["sent"]]))
                            continue
                    if t - end_t > END_WATCH:
                        out("Nuit %s terminee sans victoire ni mort detectee (retour au menu ?)." % night)
                        end_t = None; self.sh.game_state = "menu"
                else:
                    # Hors des nuits, les clics dans le jeu ne passent QUE sur un ecran reconnu comme un menu
                    # (menu principal, reglage de la Custom Night, Game Over), vu par la recherche il y a moins de 2 s.
                    # Ecran de chargement, "12:00 AM", bureau pas encore trouve : tout est refuse.
                    if full["menu"] is not None:
                        t0m, mobjs, endm = full["menu"]; full["menu"] = None
                        if not menu["gone"] or t0m > menu["gone"]:
                            menu["watch"] = mobjs; menu["gone"] = 0.0
                            menu["seen"] = max(menu.get("seen", 0.0), endm)
                    if menu["watch"] and not menu["gone"] and t - last_mw > 0.02:
                        last_mw = t
                        alive_n = sum(1 for o in menu["watch"] if still_there(o))
                        if alive_n <= len(menu["watch"]) // 5:      # 80 % des objets du menu ont disparu
                            menu["gone"] = t
                            out("(le menu a disparu : clics refuses en attendant les boutons de la nuit)")
                    self.sh.pre_block = bool(menu["gone"]) or t > menu.get("seen", 0.0) + 2.0
                    # debut de nuit : recherche rapide autour des boutons de la nuit precedente (toutes les 0,08 s)
                    # + recherche complete en continu dans un fil a part
                    res = None
                    if (hot or known) and t - last_hot > 0.08:
                        last_hot = t; t0 = time.time()
                        wins = [hot] if hot else []
                        wins += [(a - HOT_MARGIN, a + HOT_MARGIN) for a in known
                                 if not hot or not (hot[0] <= a < hot[1])]
                        for w in wins[:3]:
                            objs = scan_objects(Window(be, *w))
                            if is_night(objs):
                                res = ("rapide", objs, time.time() - t0)
                                break
                    self.scan_ctl.value = 1
                    while not self.scan_q.empty():
                        t0s, durs, nightf, keep, cust, mlist = self.scan_q.get()
                        if cust:
                            custom["seen"] = t0s
                        if nightf:
                            full["res"] = ("complete", keep, durs)
                        elif mlist:
                            full["menu"] = (t0s, mlist, t0s + durs)
                    if res is None and full["res"] is not None:
                        res = full["res"]; full["res"] = None
                    if res is not None and not all(still_there(o) for o in objs_of(res, BAR)):
                        res = None          # resultat perime : cette nuit est deja finie
                    if res is not None:
                        kind, objs, dur = res
                        save_before = read_save(save); save_before["_mt"] = mtime()
                        lv = save_before.get("level", 1)
                        night = max(1, min(lv, 6))
                        setup_night(objs); st["night"] = True; night_t = t; last_check = t
                        hours["n"] = 0
                        gone_was = menu["gone"]
                        menu["watch"] = []; menu["gone"] = 0.0; self.sh.pre_block = False
                        custom["now"] = time.time() - custom["seen"] < CUSTOM_TO_NIGHT
                        if custom["now"]:
                            out("C'est une Custom Night : pas de check de nuit ni d'heure (jumpscares et DeathLink comptent).")
                        ad = [o["addr"] for o in bars]
                        hot = (min(ad) - HOT_MARGIN, max(ad) + HOT_MARGIN)
                        known = save_known(ad[0], known)
                        out("Debut de nuit (nuit %s d'apres la sauvegarde ; en Custom Night, aucune nuit n'est validee). "
                            "[recherche %s : %.2f s, barres en 0x%08X%s]" % (night, kind, dur, bars[0]["addr"],
                            ", menu disparu %.1f s avant" % (t - gone_was) if gone_was else ""))
                        self.sh.game_state = "nuit %s" % night
                        beep(1500)
        finally:
            st["stop"] = True
            self.scan_ctl.value = 0; self.scan_pid.value = 0
            self.sh.rects = []; self.sh.win = None; self.sh.pre_block = False
        self.sh.game_state = "jeu non lance"
        if killed:
            out("Le jeu a ete ferme par le DeathLink.")
        out("Le jeu est ferme.")


# ============================================================================
# Cote serveur Archipelago
# ============================================================================
class APClient:
    def __init__(self, shared, server, slot, password, transport=None):
        self.sh = shared
        self.server, self.slot, self.password = server, slot, password
        self.transport = transport
        self.slot_data = {}
        self.checked, self.missing = set(), set()
        self.items = []
        self.player_names = {}
        self.game_items = {}; self.game_locs = {}; self.slot_games = {}      # noms par jeu (DataPackage)
        self.item_names = {iid: name for iid, (_k, name) in ABILITY_IDS.items()}
        self.item_names.update({ID_BATTERY: "Battery Pack", ID_CUPCAKE: "Mr. Cupcake"})
        self.item_names.update({i: v[0] for i, v in TRAPS.items()})
        self.location_names = {night_location_id(n): "FNAF 2: Night %d Complete" % n for n in range(1, 7)}
        self.location_names.update({EXTRA_IDS[k]: v[1] for k, v in EXTRA.items()})
        self.location_names.update({hour_location_id(n, h): "FNAF 2: Night %d - %d AM" % (n, h)
                                    for n in range(1, 7) for h in range(1, 6)})
        self.seed = ""
        self.connected = False
        self.goal_sent = False
        self.progress = {}

    async def send(self, *msgs):
        await self.transport.send(json.dumps(list(msgs)))

    # ------------------------------------------------ progression locale (pieges deja appliques, boucliers, honks)
    def load_progress(self):
        try:
            with open(PROGRESS, "r", encoding="utf-8") as f:
                self.progress = json.load(f)
        except (OSError, ValueError):
            self.progress = {}

    def pget(self, name, default=0):
        return self.progress.get("%s|%s|%s" % (self.seed, self.slot, name), default)

    def pset(self, name, v):
        self.progress["%s|%s|%s" % (self.seed, self.slot, name)] = v
        try:
            with open(PROGRESS, "w", encoding="utf-8") as f:
                json.dump(self.progress, f)
        except OSError:
            pass

    def write_status(self):
        last = (self.slot_data.get("last_night") or {}).get(GAME_TAG, "?")
        lines = ["Archipelago FNAF 2 - client %s - %s" % (CLIENT_VERSION, ts()),
                 "Serveur : %s   Slot : %s   %s" % (self.server, self.slot, "CONNECTE" if self.connected else "deconnecte"),
                 "Jeu : %s" % self.sh.game_state, "", "Capacites :"]
        for key in ORDER:
            lines.append("  %-16s %s" % (KEY_NAMES[key], "DEBLOQUEE" if key in self.sh.unlocked else "verrouillee"))
        lines += ["", "Nuits (derniere nuit a gagner : %s) :" % last]
        for n in range(1, 7):
            lid = night_location_id(n)
            if lid in self.checked:
                lines.append("  Nuit %d : check envoye" % n)
            elif lid in self.missing:
                lines.append("  Nuit %d : a faire" % n)
        extra = [k for k in EXTRA if EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing]
        if extra:
            lines += ["", "Checks bonus :"]
            for k in extra:
                lines.append("  %-30s %s" % (EXTRA_LABELS[k], "check envoye" if EXTRA_IDS[k] in self.checked else "a faire"))
            if EXTRA_IDS["honk666"] in self.missing:
                lines.append("  (honks : %d / %d)" % (self.pget("honks"), HONK_GOAL))
        lines += ["", "Objectif : %s" % ("ATTEINT" if self.goal_sent else "pas encore")]
        try:
            with open(STATUS, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except OSError:
            pass

    async def handle(self, msg):
        cmd = msg.get("cmd")
        if cmd == "RoomInfo":
            self.seed = msg.get("seed_name", "")
            await self.send({"cmd": "GetDataPackage", "games": list(msg.get("games") or [])},
                            {"cmd": "Connect", "password": self.password, "game": GAME, "name": self.slot,
                             "uuid": str(uuid.uuid4()), "version": AP_VERSION, "items_handling": 0b111,
                             "tags": [], "slot_data": True})
        elif cmd == "DataPackage":
            games = (msg.get("data", {}).get("games") or {})
            for g, data in games.items():
                gi = self.game_items.setdefault(g, {}); gl = self.game_locs.setdefault(g, {})
                for name, i in data.get("item_name_to_id", {}).items():
                    gi[i] = name; self.item_names.setdefault(i, name)
                for name, i in data.get("location_name_to_id", {}).items():
                    gl[i] = name; self.location_names.setdefault(i, name)
            out("(noms des objets recus pour : %s)" % ", ".join(sorted(games)))
        elif cmd == "ConnectionRefused":
            errs = msg.get("errors") or []
            out("CONNEXION REFUSEE par le serveur : %s" % errs)
            if "InvalidSlot" in errs:
                out("Slot inconnu. Souvent : la salle archipelago.gg a redemarre sur un AUTRE PORT.")
                out("Relance le client et tape n pour donner la nouvelle adresse.")
            elif "InvalidPassword" in errs:
                out("Mot de passe incorrect. Relance le client et tape n pour le corriger.")
            raise SystemExit(1)
        elif cmd == "Connected":
            self.connected = True
            self.slot_data = msg.get("slot_data") or {}
            self.sh.trap_mult = float(self.slot_data.get("trap_duration", 1.0) or 1.0)
            self.checked = set(msg.get("checked_locations", []))
            self.missing = set(msg.get("missing_locations", []))
            for p in msg.get("players", []):
                self.player_names[p.get("slot")] = p.get("alias") or p.get("name")
            for sl, info in (msg.get("slot_info") or {}).items():
                try:
                    self.slot_games[int(sl)] = info.get("game", "")
                except (TypeError, ValueError):
                    pass
            self.load_progress()
            out("Connecte au serveur en tant que '%s'." % self.slot)
            v = self.slot_data.get("world_version")
            if v and ".".join(v.split(".")[:2]) not in COMPATIBLE_WORLDS:
                out("ATTENTION : APWorld %s ; ce client attend %s." % (v, " / ".join(COMPATIBLE_WORLDS)))
            if GAME_TAG not in (self.slot_data.get("enabled_games") or [GAME_TAG]):
                out("ATTENTION : FNAF 2 n'est pas active dans ce slot.")
            if self.slot_data.get("death_link"):
                await self.send({"cmd": "ConnectUpdate", "items_handling": 0b111, "tags": ["DeathLink"]})
                out("DeathLink actif.")
            self.write_status()
            self.show_checks()
            asyncio.get_running_loop().call_later(
                2, lambda: None if getattr(self, "_etat_montre", False) else self.show_abilities())
        elif cmd == "ReceivedItems":
            idx = msg.get("index", 0)
            if idx == 0:
                self.items = []
            elif idx != len(self.items):
                await self.send({"cmd": "Sync"})
                return
            self.items.extend(msg.get("items", []))
            self.apply_items()
            self.write_status()
        elif cmd == "RoomUpdate":
            if "checked_locations" in msg:
                self.checked |= set(msg["checked_locations"])
                self.missing -= set(msg["checked_locations"])
                self.write_status()
        elif cmd == "PrintJSON":
            parts = []
            for p in msg.get("data", []):
                t = p.get("type"); txt = p.get("text", "")
                try:
                    if t == "player_id":
                        txt = self.player_names.get(int(txt), txt)
                    elif t == "item_id":
                        g = self.slot_games.get(p.get("player"))
                        txt = self.game_items.get(g, {}).get(int(txt)) or self.item_names.get(int(txt), txt)
                    elif t == "location_id":
                        g = self.slot_games.get(p.get("player"))
                        txt = self.game_locs.get(g, {}).get(int(txt)) or self.location_names.get(int(txt), txt)
                except ValueError:
                    pass
                parts.append(str(txt))
            if parts:
                out("[serveur] " + "".join(parts))
        elif cmd == "Bounced":
            if "DeathLink" in msg.get("tags", []):
                d = msg.get("data", {})
                if d.get("source") != self.slot and self.slot_data.get("death_link"):
                    out("DeathLink recu de %s (%s)." % (d.get("source"), d.get("cause") or "sans cause"))
                    if self.sh.game_state.startswith("nuit"):
                        self.sh.kill_request = time.time()
                    else:
                        out("DeathLink ignore : tu n'es pas en pleine nuit.")

    def apply_items(self):
        done = self.pget("pieges")
        unlocked = set()
        for i, it in enumerate(self.items):
            iid = it.get("item")
            if iid in ABILITY_IDS:
                unlocked.add(ABILITY_IDS[iid][0])
            elif i >= done:
                apply_consumable(self.sh, iid, self.pget, self.pset)
        new = unlocked - self.sh.unlocked
        with self.sh.lock:
            self.sh.unlocked |= unlocked
        for key in ORDER:
            if key in new:
                out("CAPACITE RECUE : %s (debloquee dans le jeu)" % KEY_NAMES[key])
                beep(1800, 80, 2, keep=True)
        if new or not getattr(self, "_etat_montre", False):
            self.show_abilities()
        if len(self.items) > done:
            self.pset("pieges", len(self.items))

    async def check(self, lid, label):
        if lid in self.missing:
            await self.send({"cmd": "LocationChecks", "locations": [lid]})
            self.checked.add(lid); self.missing.discard(lid)
            out("CHECK ENVOYE : %s." % label)
            beep(2500, 80, 3)
            if lid in EXTRA_IDS.values() or lid % 10 == 0:
                self.show_checks()          # jumpscare, honk ou nuit gagnee : tableau mis a jour
            return True
        return False

    def show_abilities(self):
        """Tableau des capacites : debloquees / encore verrouillees."""
        self._etat_montre = True
        oui = [KEY_NAMES[k_] for k_ in ORDER if k_ in self.sh.unlocked]
        non = [KEY_NAMES[k_] for k_ in ORDER if k_ not in self.sh.unlocked]
        if "--sans-emoji" in sys.argv:
            out("-" * 60)
            out("DEBLOQUE   (%d/%d) : %s" % (len(oui), len(ORDER), ", ".join(oui) or "rien pour l'instant"))
            out("VERROUILLE (%d/%d) : %s" % (len(non), len(ORDER), ", ".join(non) or "rien, tout est debloque !"))
            out("-" * 60)
        else:
            out("=" * 34)
            out("   MES CAPACITES  (%d/%d debloquees)" % (len(oui), len(ORDER)))
            for k_ in ORDER:
                ok = k_ in self.sh.unlocked
                out("   %s  %s %s" % ("\u2705" if ok else "\U0001F512", EMOJI.get(k_, ""), KEY_NAMES[k_]))
            out("=" * 34)

    def show_checks(self):
        """Tableau lisible des nuits, jumpscares et checks bonus : fait / a faire."""
        def mark(lid):
            ok = lid in self.checked
            if "--sans-emoji" in sys.argv:
                return "[x]" if ok else "[ ]"
            return "\u2705" if ok else "\u2B1C"
        last = (self.slot_data.get("last_night") or {}).get(GAME_TAG, 5)
        nights = [n for n in range(1, 8) if night_location_id(n) in self.checked or night_location_id(n) in self.missing]
        js = [k for k in EXTRA if k.startswith(("freddy", "bonnie", "chica", "foxy", "toy_", "mangle", "golden", "puppet"))
              and (EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing)]
        bonus = [k for k in ("honk", "honk666") if EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing]
        out("=" * 34)
        if nights:
            done = sum(night_location_id(n) in self.checked for n in nights)
            out("   NUITS  (%d/%d, objectif : nuit %s)" % (done, len(nights), last))
            out("   " + "  ".join("%s %d" % (mark(night_location_id(n)), n) for n in nights))
        if js:
            done = sum(EXTRA_IDS[k] in self.checked for k in js)
            out("   JUMPSCARES  (%d/%d)" % (done, len(js)))
            for k in js:
                out("   %s  %s" % (mark(EXTRA_IDS[k]), EXTRA_LABELS[k].replace("Jumpscare de ", "")))
        for k in bonus:
            extra = "  (%d / %d)" % (self.pget("honks"), HONK_GOAL) if k == "honk666" and EXTRA_IDS[k] in self.missing else ""
            out("   %s  %s%s" % (mark(EXTRA_IDS[k]), EXTRA_LABELS[k], extra))
        out("=" * 34)

    async def game_events(self):
        while True:
            await asyncio.sleep(0.2)
            while self.connected and not self.sh.events.empty():
                ev = self.sh.events.get()
                if ev[0] == "win" and ev[1]:
                    n = ev[1]
                    await self.check(night_location_id(n), "Nuit %d gagnee" % n)
                    last = (self.slot_data.get("last_night") or {}).get(GAME_TAG, 5)
                    if last <= n <= 6 and not self.goal_sent:
                        await self.send({"cmd": "StatusUpdate", "status": 30})
                        self.goal_sent = True; self.sh.goal_done = True
                        out("OBJECTIF ATTEINT : derniere nuit (%d) gagnee !" % last)
                        beep(2500, 150, 4, keep=True)
                elif ev[0] == "hour":
                    await self.check(hour_location_id(ev[1], ev[2]), "Nuit %d - %d AM" % (ev[1], ev[2]))
                elif ev[0] == "extra":
                    if not await self.check(EXTRA_IDS[ev[1]], EXTRA_LABELS[ev[1]]):
                        out("(%s : pas de check a envoyer.)" % EXTRA_LABELS[ev[1]])
                elif ev[0] == "nose":
                    await self.check(EXTRA_IDS["honk"], EXTRA_LABELS["honk"])
                    if EXTRA_IDS["honk666"] in self.missing:
                        n = self.pget("honks") + 1
                        self.pset("honks", n)
                        if n % 111 == 0:
                            out("Honks : %d / %d" % (n, HONK_GOAL))
                        if n >= HONK_GOAL:
                            await self.check(EXTRA_IDS["honk666"], EXTRA_LABELS["honk666"])
                elif ev[0] == "death" and self.slot_data.get("death_link"):
                    await self.send({"cmd": "Bounce", "tags": ["DeathLink"],
                                     "data": {"time": time.time(), "source": self.slot,
                                              "cause": "%s n'a pas survecu a la nuit %s de FNAF 2." % (self.slot, ev[1])}})
                    out("DeathLink envoye.")
                self.write_status()

    async def status_loop(self):
        while True:
            await asyncio.sleep(2)
            self.write_status()

    async def run_once(self):
        tasks = [asyncio.create_task(self.game_events()), asyncio.create_task(self.status_loop())]
        try:
            while True:
                raw = await self.transport.recv()
                for msg in json.loads(raw):
                    await self.handle(msg)
        finally:
            for t in tasks:
                t.cancel()


def apply_consumable(sh, iid, pget, pset):
    now = time.time()
    if iid in TRAPS:
        name, keys, secs = TRAPS[iid]
        secs = int(round(secs * float(getattr(sh, "trap_mult", 1.0))))      # option trap_duration (0.10)
        if getattr(sh, "goal_done", False):
            out("PIEGE %s ignore : objectif deja atteint." % name)
            return
        if pget("bouclier") > 0:
            pset("bouclier", pget("bouclier") - 1)
            out("PIEGE %s annule par un Battery Pack." % name)
            beep(1200, 80, 2)
            return
        with sh.lock:
            for key in keys:
                sh.trap_until[key] = max(sh.trap_until.get(key, 0), now) + secs
        out("PIEGE %s : %s bloque(e)(s) %d s." % (name, " + ".join(KEY_NAMES[k] for k in keys), secs))
        beep(400, 300, 2 if iid == ID_POWER_DRAIN else 1)
    elif iid == ID_BATTERY:
        pset("bouclier", pget("bouclier") + 1)
        out("BONUS Battery Pack : le prochain piege sera annule (%d en reserve)." % pget("bouclier"))
        beep(1600, 80, 2, keep=True)
    elif iid == ID_CUPCAKE:
        out("Mr. Cupcake recu (objet decoratif).")


async def connect_loop(shared, server, slot, password):
    import websockets
    addr = server if "://" in server else None
    while True:
        for url in ([addr] if addr else ["wss://" + server, "ws://" + server]):
            try:
                out("Connexion a %s ..." % url)
                async with websockets.connect(url, max_size=None, ping_interval=20) as ws:
                    await APClient(shared, server, slot, password, transport=ws).run_once()
            except SystemExit:
                return
            except Exception as e:
                out("Connexion perdue ou impossible (%s)." % (e.__class__.__name__,))
        out("Nouvel essai dans 10 s.")
        await asyncio.sleep(10)


def arg_value(name):
    """Valeur d'une option --nom valeur de la ligne de commande (None si absente)."""
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


def watch_parent(pid):
    """Mode moteur : quand la fenetre Archipelago (le parent) est fermee, le moteur s'arrete aussi."""
    k32 = ctypes.WinDLL("kernel32")
    k32.OpenProcess.restype = ctypes.c_void_p
    k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    h = k32.OpenProcess(0x00100000, False, pid)          # SYNCHRONIZE
    if not h:
        return

    def run():
        k32.WaitForSingleObject(h, 0xFFFFFFFF)
        out("La fenetre Archipelago est fermee : arret du moteur.")
        try:
            import multiprocessing as mp
            for p in mp.active_children():           # hooks souris / clavier : sinon ils resteraient actifs
                p.terminate()
        except Exception:
            pass
        os._exit(0)
    threading.Thread(target=run, daemon=True).start()


def ask_config():
    # 0.4.0 : lance par la fenetre Archipelago (bouton "FNAF 2 Client") -> pas de questions
    if arg_value("--serveur") and arg_value("--slot"):
        return arg_value("--serveur"), arg_value("--slot"), arg_value("--mdp") or ""
    cfg = {}
    try:
        with open(CONFIG, "r", encoding="utf-8") as f:
            for line in f:
                if "=" in line:
                    k, v = line.rstrip("\n").split("=", 1)
                    cfg[k.strip()] = v
    except OSError:
        pass
    if cfg.get("server") and cfg.get("slot"):
        print("Derniere connexion : serveur %s, slot %s." % (cfg["server"], cfg["slot"]))
        if input("Entree = reutiliser, ou tape n pour changer : ").strip().lower() != "n":
            return cfg["server"], cfg["slot"], cfg.get("password", "")
    server = input("Adresse du serveur (ex. archipelago.gg:38281) : ").strip()
    slot = input("Nom du slot (champ 'name' de ton YAML) : ").strip()
    password = input("Mot de passe (Entree si aucun) : ").strip()
    with open(CONFIG, "w", encoding="utf-8") as f:
        f.write("server=%s\nslot=%s\npassword=%s\n" % (server, slot, password))
    return server, slot, password


def offline(shared):
    """Mode test sans serveur. Touches : F9 = tout bloquer / tout debloquer ; F10 = piege Blackout."""
    out("=" * 60)
    out("MODE HORS LIGNE (test). F9 = tout bloquer / debloquer. Ctrl + C pour arreter.")
    if "--tout-debloque" in sys.argv:
        shared.unlocked = set(ORDER)
    out("Capacites : %s" % ("TOUT DEBLOQUE" if shared.unlocked else "TOUT BLOQUE"))
    shared.block_cheat = "--triche" not in sys.argv
    if not shared.block_cheat:
        out("Triche C + D + '+' AUTORISEE (test).")
    test_dl = "--test-deathlink" in sys.argv
    honks = 0; night_seen = None; dl_done = False; f9 = False
    u = ctypes.WinDLL("user32"); u.GetAsyncKeyState.argtypes = [ctypes.c_int]
    try:
        while True:
            time.sleep(0.05)
            d = bool(u.GetAsyncKeyState(0x78) & 0x8000)
            if d and not f9:
                with shared.lock:
                    shared.unlocked = set() if shared.unlocked else set(ORDER)
                out("F9 : %s" % ("TOUT DEBLOQUE" if shared.unlocked else "TOUT BLOQUE"))
                beep(1500, 80, 2, keep=True) if shared.unlocked else beep(2000, 150, keep=True)
            f9 = d
            if shared.game_state.startswith("nuit"):
                night_seen = night_seen or time.time()
                if test_dl and not dl_done and time.time() - night_seen > TEST_DL_AFTER:
                    dl_done = True
                    out("TEST DEATHLINK : mort simulee d'un autre joueur.")
                    shared.kill_request = time.time()
            else:
                night_seen = None
            while not shared.events.empty():
                ev = shared.events.get()
                if ev[0] == "nose":
                    honks += 1
                    if honks == 1:
                        out("(hors ligne) CHECK : Honk (nez)"); beep(2500, 80, 3)
                    if honks % 111 == 0 or honks == HONK_GOAL:
                        out("(hors ligne) honks : %d / %d" % (honks, HONK_GOAL))
                    if honks == HONK_GOAL:
                        beep(2500, 80, 3)
                elif ev[0] == "hour":
                    out("(hors ligne) CHECK HORAIRE : nuit %d - %d AM" % (ev[1], ev[2])); beep(2500, 80, 3)
                elif ev[0] == "extra":
                    out("(hors ligne) CHECK : %s" % EXTRA_LABELS[ev[1]]); beep(2500, 80, 3)
                else:
                    out("(hors ligne) evenement : %s" % (ev,))
    except KeyboardInterrupt:
        return



def warn_if_not_admin():
    """Sans les droits administrateur, le client ne peut rien bloquer dans le jeu."""
    try:
        admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return
    if not admin:
        for line in ("!" * 70,
                     "!!  ATTENTION : le client N'EST PAS lance en administrateur.",
                     "!!  Il se connecte au serveur, mais il ne pourra RIEN bloquer dans le jeu.",
                     "!!  Ferme-le et relance-le avec le .bat (ou clic droit > Executer en tant qu'administrateur).",
                     "!" * 70):
            out(line)
        beep(400, 300, 2, keep=True)


def main():
    print(__doc__)
    warn_if_not_admin()
    shared = Shared()
    Hooks(shared).start()
    GameLink(shared).start()
    if "--hors-ligne" in sys.argv:
        return offline(shared)
    server, slot, password = ask_config()
    if arg_value("--parent"):
        try:
            watch_parent(int(arg_value("--parent")))
        except ValueError:
            pass
        out("MOTEUR du client FNAF 2 (lance par la fenetre Archipelago). Laisse cette fenetre ouverte (reduite).")
    out("=" * 60)
    out("Client FNAF 2 %s demarre. Tout est verrouille tant que rien n'est recu." % CLIENT_VERSION)
    try:
        asyncio.run(connect_loop(shared, server, slot, password))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
