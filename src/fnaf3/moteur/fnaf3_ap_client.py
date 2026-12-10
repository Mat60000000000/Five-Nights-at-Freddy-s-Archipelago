# -*- coding: utf-8 -*-
"""
fnaf3_ap_client.py - client Archipelago pour Five Nights at Freddy's 3 (version 0.2.1).
0.2.1 : (10/12) clic sur le jeu pas au premier plan controle (fenetre sous la souris) ; clic sur un AUTRE ecran
        jamais controle ni refuse (avant : refuse si le jeu etait au premier plan). Comme FNAF 4 0.1.18.
0.2.0 : triche "nuits rapides" (fast=1 dans la sauvegarde) : heures 2 fois plus courtes (nuit 1 = 120 s mesures) ;
        mini-jeux affiches dans l'ordre du jeu (ballon, Mangle, Chica, BB, Fredbear, Shadow Bonnie).
0.1.9 : un gateau deja a 1 dans la sauvegarde au lancement du client n'est PAS envoye (reste d'une ancienne
        partie) ; il le sera s'il repasse a 0 (New Game) puis a 1.
0.1.8 : check du ballon du 1er mini-jeu de Balloon Boy (cle bb = 1).
0.1.7 : checks des gateaux des mini-jeux, lus dans la sauvegarde (cle -> 1) : Mangle = cake, BB = k1,
        Chica = k2, Stage 01 = k3, Shadow Bonnie = k4 (reperage de M le 9/12 ; New Game les remet a 0).
0.1.6 : check "Honk" : clic sur le nez de Freddy (affiche du bureau, objet 13x13, reperage de M le 8/12).
0.1.5 : checks horaires envoyes PENDANT la nuit (mesure de M le 8/12 : nuit 1 = 240 s, soit 40 s par heure ;
        nuit 2 = 360 s, soit 60 s par heure). Avant, ils ne partaient qu'a la victoire : bloquant si la logique
        comptait sur 1 AM / 2 AM d'une nuit pas encore gagnable.
0.1.4 : verrous valides par M (8/12) ; journal de diagnostic des clics seulement avec --diag.
0.1.3 : le jeu prenait le 1er et le 3e clic pour un double-clic (le 2e, refuse, lui est invisible) : un clic
        sur la carte est maintenant refuse s'il suit de moins de 0,7 s le dernier clic ACCEPTE au meme endroit.
0.1.2 : reperage de M (8/12) : la tablette s'ouvre en CLIQUANT sur la barre verticale "CLICK" en haut a droite
        (objet 92x280), pas sur le 263x143 (qui est sous les cameras 1 et 2) ; Play Audio = le 116x69 juste au-dessus
        de Map Toggle ; double-clic des conduits bloque sur toute la zone des cameras ; plus de blocage au survol.
0.1.1 : la tablette s'ouvrait quand meme (au survol ?) -> la souris ne peut plus ENTRER sur le bouton de la
        tablette tant qu'elle est verrouillee ; relachement du clic refuse aussi bloque ; Play Audio reconnu
        plus largement ; journal de diagnostic a chaque clic pendant la nuit (positions des boutons).

Ce que fait le client :
  - VERROUILLE chaque capacite pas encore recue (les boutons restent VISIBLES, le clic est refuse) :
      tablette des cameras (bouton en bas a droite), Play Audio, fermeture des conduits (double-clic
      sur une camera des conduits), et dans le panneau de maintenance : Reboot Audio, Reboot Cameras,
      Reboot Ventilation (Reboot All ne marche qu'avec les 3).
  - detecte les nuits gagnees (sauvegarde freddy3) et envoie les checks tout seul ;
    les checks horaires (1 AM a 5 AM) partent a la victoire (duree d'une heure pas encore mesuree) ;
  - checks de jumpscare : Springtrap (ses 2 animations), Phantom Freddy, Phantom Foxy, Phantom BB, Phantom Chica ;
  - pieges : Static Burst (tablette), Blackout (Play Audio), Door Jam (conduits), Power Drain (tout 10 s) ;
    Battery Pack = bouclier contre le prochain piege ;
  - DeathLink : ta mort part aux autres ; la leur FERME le jeu si tu es en pleine nuit.

Lancement : par la fenetre Archipelago (bouton "FNAF 3 Client"), ou EN ADMINISTRATEUR : py fnaf3_ap_client.py
Test sans serveur (tout bloque) :             py fnaf3_ap_client.py --hors-ligne
Test sans serveur, tout debloque :            py fnaf3_ap_client.py --hors-ligne --tout-debloque
  En test : F9 = tout bloquer / tout debloquer.
Bips : par defaut seulement capacite recue, nuit gagnee et Battery Pack.
  --bip-refus : bip a chaque clic refuse ; --tous-les-bips : tous les bips de test.
Fichiers necessaires : fnaf_scanner.py, fnaf_move_test.py. Paquets : numpy, websockets.
Journal : fnaf3_ap_log.txt     Etat : fnaf3_ap_status.txt
"""
import asyncio, ctypes, json, os, queue, random, struct, sys, threading, time, uuid
if "--bip-refus" in sys.argv or "--tous-les-bips" in sys.argv:
    os.environ["FNAF3_BIP_REFUS"] = "1"     # lu par le processus d'interception (bip a chaque refus)
from collections import Counter, deque
from ctypes import wintypes
from datetime import datetime

GAME = "Five Nights at Freddy's 3"
GAME_TAG = "FNAF 3"
CLIENT_VERSION = "0.2.2"
COMPATIBLE_WORLDS = ("0.6", "0.7", "0.8", "0.9", "0.10")
AP_VERSION = {"major": 0, "minor": 6, "build": 8, "class": "Version"}
EXE = "FiveNightsatFreddys3.exe"
LOG = "fnaf3_ap_log.txt"
STATUS = "fnaf3_ap_status.txt"
CONFIG = "fnaf3_ap_config.txt"
PROGRESS = "fnaf3_ap_progress.json"
SAVE_NAME = "freddy3"

# --- identifiants (copies EXACTES de data.py de l'APWorld 0.7) ---
BASE_ID = 7_460_000
GI = 3                                   # index de FNAF 3
ABILITIES = [                            # (cle, nom affiche, nom Archipelago, decalage)
    ("MON", "Tablette (cameras)", "FNAF 3: Camera Monitor", 1),
    ("AUDIO", "Play Audio", "FNAF 3: Audio Lure", 2),
    ("VENT", "Fermer les conduits", "FNAF 3: Vent Seal", 3),
    ("RBA", "Reboot Audio", "FNAF 3: Reboot Audio", 4),
    ("RBC", "Reboot Cameras", "FNAF 3: Reboot Cameras", 5),
    ("RBV", "Reboot Ventilation", "FNAF 3: Reboot Ventilation", 6),
]
EMOJI = {'MON': '📺', 'AUDIO': '🔊', 'VENT': '🚪', 'RBA': '🔧', 'RBC': '🔧', 'RBV': '🔧'}
ORDER = [a[0] for a in ABILITIES]
KEY_NAMES = {a[0]: a[1] for a in ABILITIES}
ABILITY_IDS = {BASE_ID + 100 * GI + a[3]: (a[0], a[2]) for a in ABILITIES}

ID_BATTERY, ID_CUPCAKE = BASE_ID + 1, BASE_ID + 2
ID_POWER_DRAIN, ID_DOOR_JAM, ID_BLACKOUT, ID_STATIC = BASE_ID + 11, BASE_ID + 12, BASE_ID + 13, BASE_ID + 14
TRAPS = {   # id -> (nom, cles bloquees, secondes)
    ID_POWER_DRAIN: ("Power Drain", ORDER, 10),
    ID_DOOR_JAM: ("Door Jam", ["VENT"], 20),
    ID_BLACKOUT: ("Blackout", ["AUDIO"], 20),
    ID_STATIC: ("Static Burst", ["MON"], 15),
}


def night_location_id(night):
    return BASE_ID + GI * 1000 + night * 10


def hour_location_id(night, hour):
    return night_location_id(night) + hour


EXTRA = {   # cle -> (decalage, nom Archipelago, libelle)
    "springtrap": (1, "FNAF 3: Jumpscared by Springtrap", "Jumpscare de Springtrap"),
    "phantom_freddy": (2, "FNAF 3: Jumpscared by Phantom Freddy", "Jumpscare de Phantom Freddy"),
    "phantom_chica": (3, "FNAF 3: Jumpscared by Phantom Chica", "Jumpscare de Phantom Chica"),
    "phantom_foxy": (4, "FNAF 3: Jumpscared by Phantom Foxy", "Jumpscare de Phantom Foxy"),
    "phantom_bb": (5, "FNAF 3: Jumpscared by Phantom BB", "Jumpscare de Phantom BB"),
    "honk": (11, "FNAF 3: Honk Freddy's Nose", "Honk (nez de Freddy)"),
    "balloon_bb": (26, "FNAF 3: Balloon - BB's Air Adventure", "Ballon de Balloon Boy (1er mini-jeu)"),
    "cake_mangle": (21, "FNAF 3: Cake - Mangle's Quest", "Gateau de Mangle"),
    "cake_chica": (23, "FNAF 3: Cake - Chica's Party", "Gateau de Chica"),
    "cake_bb": (22, "FNAF 3: Cake - BB's Air Adventure", "Gateau de Balloon Boy"),
    "cake_fredbear": (24, "FNAF 3: Cake - Stage 01", "Gateau de Fredbear (Stage 01)"),
    "cake_shadow": (25, "FNAF 3: Cake - Shadow Bonnie", "Gateau de Shadow Bonnie"),
}
CAKE_KEYS = {"bb": "balloon_bb", "cake": "cake_mangle", "k1": "cake_bb", "k2": "cake_chica", "k3": "cake_fredbear", "k4": "cake_shadow"}
EXTRA_IDS = {k: BASE_ID + GI * 1000 + 900 + v[0] for k, v in EXTRA.items()}
EXTRA_LABELS = {k: v[2] for k, v in EXTRA.items()}


def _r(a, b):
    return set(range(a, b + 1))


# animations reperees par M le 8/12 (marqueur -8, numero d'image +120), objets apparus pendant la nuit
JUMPSCARES = {   # cle -> (marqueur -8, images, nombre d'images DIFFERENTES vues en 3 s)
    "springtrap": (5, _r(326, 366) | _r(368, 407), 6),
    "phantom_freddy": (3, _r(135, 152), 6),
    "phantom_foxy": (3, _r(263, 275), 5),
    "phantom_bb": (3, _r(300, 309), 5),
    "phantom_chica": (3, _r(283, 296), 5),
}

GAME_W, GAME_H = 1024, 768               # FNAF 3 est ETIRE sur toute la fenetre (pas de bandes noires)
NIGHT_SIZES = ((92, 280), (253, 57))     # presents seulement dans le bureau
PANEL_BAR = (253, 57)                    # ouvre le panneau de maintenance (jamais verrouille)
MON_BTN = (92, 280)                      # barre verticale "CLICK" en haut a droite : ouvre / ferme la tablette
ROWS = {(286, 39): "RBA", (287, 41): "RBC", (253, 39): "RBV", (216, 38): "RBALL"}
BTN_116 = (116, 69)                      # Play Audio (avec le texte 79x43) / Map Toggle (texte 96x48)
AUDIO_TXT = (79, 43)
NOSE = (13, 13)                          # nez de Freddy sur l'affiche du bureau (clic = honk)
MAP_ZONE = (620, 375, 1005, 705)         # zone des boutons de cameras (coordonnees du jeu, reperage 8/12)
MARGIN = 3
DBL_TIME, DBL_DIST = 0.7, 40             # clic "double" : moins de 0,7 s et 40 pixels apres le dernier clic accepte
END_WATCH = 15.0
HOT_MARGIN = 8 * 1024 * 1024
TEST_DL_AFTER = 60
HOUR_MARGIN = 2.0                        # secondes de marge avant d'envoyer une heure


def seconds_per_hour(night, fast=False):
    s = 40.0 if night == 1 else 60.0
    return s / 2 if fast else s          # triche "nuits rapides" de l'ecran des extras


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



def anim_records(raw):
    """Positions (dans raw) des enregistrements d'objets d'au moins 250x250 (jumpscares des fantomes, Springtrap)."""
    import numpy as np
    v = np.frombuffer(raw[: len(raw) // 4 * 4], dtype="<i4")
    if len(v) < 40:
        return []
    m = len(v) - 18
    idx = np.flatnonzero((v[4:4 + m] >= 250) & (v[4:4 + m] <= 2000) & (v[5:5 + m] >= 250) & (v[5:5 + m] <= 1100))
    res = []
    for i in idx:
        for g in range(0, 9):
            r = i + 6 + g
            if v[r] == v[i] - v[i + 2] and v[r + 1] == v[i + 1] - v[i + 3] \
                    and v[r + 2] == v[r] + v[i + 4] and v[r + 3] == v[r + 1] + v[i + 5] \
                    and -2500 < v[r] < 2500 and -2000 < v[r + 1] < 2000:
                res.append(int(i) * 4)
                break
    return res


def classify(samples, sent):
    """samples : [(t, marqueur, image)]. Premiere animation reconnue pas encore envoyee cette nuit."""
    for key, (m8, frames, need) in JUMPSCARES.items():
        if key in sent:
            continue
        if len({im for _t, mk, im in samples if mk == m8 and im in frames}) >= need:
            return key
    return None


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


KNOWN = "fnaf3_ap_memoire.txt"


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
            n = min(chunk + 128, size - off)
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
                continue
            res.append(dict(addr=a, gap=g, w=int(v[i + 4]), h=int(v[i + 5]),
                            fx=a, fl=a + (6 + g) * 4, ft=a + (7 + g) * 4, fr=a + (8 + g) * 4))
        return res

    with ThreadPoolExecutor(workers) as ex:
        return [o for part in ex.map(one, jobs) for o in part]


def is_night(objs):
    c = Counter((o["w"], o["h"]) for o in objs)
    return all(c[s] >= 1 for s in NIGHT_SIZES)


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
        if is_night(objs):
            bar = [o for o in objs if (o["w"], o["h"]) == PANEL_BAR][0]
            near = [o for o in objs if abs(o["addr"] - bar["addr"]) < 0x80000]
            q.put((t0, time.time() - t0, near))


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


# memoire partagee avec le processus d'interception (un processus a part : les recherches en memoire
# du client ne peuvent jamais le ralentir, sinon Windows laisserait passer les clics)
SHM_WIN, SHM_CHEAT, SHM_LOCK, SHM_N, SHM_PID, SHM_R = 0, 5, 6, 7, 8, 10
MAX_RECTS = 16
KEY_CODE = {"MON": 1, "AUDIO": 2, "RBA": 3, "RBC": 4, "RBV": 5, "RBALL": 6, "MAP": 7, "NOSE": 8}
LOCK_BIT = {"MON": 1, "AUDIO": 2, "VENT": 4, "RBA": 8, "RBC": 16, "RBV": 32}


def hook_process(shm, q):
    """Processus d'interception : refuse les clics des capacites verrouillees."""
    refus_bip = os.environ.get("FNAF3_BIP_REFUS") == "1"
    u = ctypes.WinDLL("user32"); k = ctypes.WinDLL("kernel32")
    k.GetModuleHandleW.restype = wintypes.HMODULE
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    u.SetWindowsHookExW.restype = ctypes.c_void_p
    u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    u.CallNextHookEx.restype = LRESULT
    u.GetMessageW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
    hooks = {}
    code_key = {v: k_ for k_, v in KEY_CODE.items()}
    st = {"down": False, "last": (0.0, -999.0, -999.0), "eat_up": False, "pos": None, "warn": 0.0}

    def locked(key):
        if key == "RBALL":       # Reboot All : seulement avec les 3 reboots
            return any(shm[SHM_LOCK] & LOCK_BIT[k_] for k_ in ("RBA", "RBC", "RBV"))
        if key == "MAP":
            return bool(shm[SHM_LOCK] & LOCK_BIT["VENT"])
        return bool(shm[SHM_LOCK] & LOCK_BIT[key])

    try:
        u.SetProcessDPIAware()
    except Exception:
        pass
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u.GetClientRect.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u.ClientToScreen.argtypes = [ctypes.c_void_p, ctypes.c_void_p]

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
                if st["eat_up"]:
                    st["eat_up"] = False
                    return 1
            elif n == 0 and wp == 0x201:
                m = ctypes.cast(lp, ctypes.POINTER(MSLL)).contents
                w = game_win(m.x, m.y)
                g = to_game(m.x, m.y, w) if w else None
                if w and not (0 <= g[0] < GAME_W and 0 <= g[1] < GAME_H):
                    w = None                                              # hors du jeu (autre ecran) : libre
                if w:
                    hit = hits(g)
                    now = time.time()
                    t0, x0, y0 = st["last"]           # dernier clic ACCEPTE (un clic refuse ne compte pas)
                    bad = sorted({k_ for k_ in hit if k_ not in ("MAP", "NOSE") and locked(k_)})
                    if bad:
                        q.put(("refus", ",".join(bad)))
                        q.put(("clic", g[0], g[1], "refuse"))
                        (refus_bip and beep(400, 80, keep=True))
                        st["eat_up"] = True
                        return 1
                    if "MAP" in hit and locked("MAP") and now - t0 < DBL_TIME \
                            and abs(g[0] - x0) < DBL_DIST and abs(g[1] - y0) < DBL_DIST:
                        # clic trop proche du dernier clic accepte = double-clic pour le jeu (fermer un conduit) : refuse
                        q.put(("refus", "VENT (double-clic)"))
                        q.put(("clic", g[0], g[1], "refuse (double-clic)"))
                        (refus_bip and beep(400, 80, keep=True))
                        st["eat_up"] = True
                        return 1
                    q.put(("clic", g[0], g[1], "laisse passer"))
                    if "NOSE" in hit:
                        q.put(("nose",))
                    st["last"] = (now, g[0], g[1])
                    st["down"] = True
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
                        q.put(("cheat",))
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
        last_refus = {}
        while True:
            time.sleep(0.01)
            sh = self.sh
            w = sh.win
            if w:
                shm[1], shm[2], shm[3], shm[4] = w
            shm[SHM_WIN] = 1 if w else 0
            shm[SHM_PID] = sh.pid or 0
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
                if ev[0] == "refus":
                    if now - last_refus.get(ev[1], 0) > 1.0:
                        out("(clic refuse sur %s : verrouille)" % ev[1])
                    last_refus[ev[1]] = now
                elif ev[0] == "clic":
                    f = getattr(sh, "on_click", None)
                    if f:
                        try:
                            f(*ev[1:])
                        except Exception:
                            pass
                elif ev[0] == "nose":
                    if not getattr(sh, "honk_done", False):
                        sh.honk_done = True
                        out("Honk ! (nez de Freddy)")
                        beep(2200, 70, 2)
                        sh.events.put(("extra", "honk"))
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
            out("Impossible de lire le jeu : lance le client EN ADMINISTRATEUR.")
            time.sleep(10)
            return
        k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        k.ReadProcessMemory.restype = ctypes.c_int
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

        save = os.path.join(os.environ.get("APPDATA", ""), "MMFApplications", SAVE_NAME)

        def mtime():
            try:
                return os.path.getmtime(save)
            except OSError:
                return None

        out("Jeu detecte (processus %d)." % be.pid)
        self.sh.pid = be.pid
        self.scan_pid.value = be.pid
        self.sh.game_state = "menu"
        st = {"stop": False, "night": False, "btn": []}
        js = {"blk": None, "frames": deque(maxlen=6000), "sent": set(), "tick": 0}

        def live(o):
            """(L, T, w, h) de l'objet s'il a toujours sa taille d'origine, sinon None."""
            if rd(o["addr"] + 16) != o["w"] or rd(o["addr"] + 20) != o["h"]:
                return None
            L, T = rd(o["fl"]), rd(o["ft"])
            if L is None or T is None:
                return None
            return (L, T, o["w"], o["h"])

        def centre_in(a, b, m=6):
            cx, cy = a[0] + a[2] / 2, a[1] + a[3] / 2
            return b[0] - m <= cx <= b[0] + b[2] + m and b[1] - m <= cy <= b[1] + b[3] + m

        def diag(gx, gy, verdict):
            """Journal de diagnostic : ou etait chaque bouton au moment du clic."""
            if not st["night"] or "--diag" not in sys.argv:
                return
            parts = []
            for key, o in st["btn"]:
                p = live(o)
                if p:
                    parts.append("%s %dx%d@%d,%d" % (key, p[2], p[3], p[0], p[1]))
            for o in st["audio_txt"] + st.get("map_txt", []):
                p = live(o)
                if p:
                    parts.append("txt %dx%d@%d,%d" % (p[2], p[3], p[0], p[1]))
            under = []
            for key, o in st["btn"]:
                p = live(o)
                if p and p[0] <= gx < p[0] + p[2] and p[1] <= gy < p[1] + p[3]:
                    under.append("%s %dx%d@%d,%d" % (key, p[2], p[3], p[0], p[1]))
            out("(diag) clic %s en %d,%d | SOUS LA SOURIS : %s" % (verdict, gx, gy, " ; ".join(under) or "rien"))
            out("(diag)    tous : %s" % " ; ".join(parts))

        self.sh.on_click = diag

        def inside(a, b):
            return a[0] >= b[0] - 2 and a[1] >= b[1] - 2 and a[0] + a[2] <= b[0] + b[2] + 2 and a[1] + a[3] <= b[1] + b[3] + 2

        # --- fil 1 : fenetre du jeu + rectangles des boutons pour l'interception (100 fois par seconde)
        def updater():
            while not st["stop"]:
                time.sleep(0.01)
                try:
                    self.sh.win = game_fg()
                    rects = []
                    if st["night"]:
                        pos = [(key, live(o)) for key, o in st["btn"]]
                        b116 = [p for key, p in pos if key == "AUDIO" and p]
                        for key, p in pos:
                            if p is None:
                                continue
                            if key == "AUDIO" and not any(abs(q[0] - p[0]) <= 6 and 50 <= q[1] - p[1] <= 110 for q in b116):
                                continue        # pas de Map Toggle juste en dessous : ce n'est pas Play Audio
                            m_ = 0 if key == "NOSE" else MARGIN
                            r = (key, (p[0] - m_, p[1] - m_, p[0] + p[2] + m_, p[1] + p[3] + m_))
                            if r not in rects:
                                rects.append(r)
                        rects.append(("MAP", MAP_ZONE))
                    self.sh.rects = rects[:MAX_RECTS]
                except Exception:
                    pass

        # --- fil 2 : animations des fantomes et de Springtrap (environ 35 lectures par seconde)
        def js_watch():
            while not st["stop"]:
                blk = js["blk"]
                if not st["night"] or blk is None:
                    time.sleep(0.05); continue
                raw, ok = rd_block(*blk)
                t = time.time()
                if ok:
                    for o in anim_records(raw):
                        if o < 8 or o + 124 > len(raw):
                            continue
                        mk = struct.unpack_from("<i", raw, o - 8)[0]
                        if mk in (3, 5):
                            js["frames"].append((t, mk, struct.unpack_from("<i", raw, o + 120)[0]))
                    js["tick"] += 1
                    if js["tick"] % 5 == 0:
                        key = classify([s for s in js["frames"] if t - s[0] <= 3], js["sent"])
                        if key:
                            js["sent"].add(key)
                            extra_event(key, "pendant le jumpscare")
                time.sleep(0.005)

        def extra_event(key, why):
            out("%s (%s)." % (EXTRA_LABELS[key], why))
            beep(2200, 70, 2)
            self.sh.events.put(("extra", key))

        threading.Thread(target=updater, daemon=True).start()
        threading.Thread(target=js_watch, daemon=True).start()

        markers = []                 # objets du bureau dont la disparition = fin de nuit
        night = None; night_t = 0.0; save_before = {}; end_t = None; last_check = 0.0; last_scan = 0.0
        killed = False; last_hot = 0.0; hours_sent = set(); paused = None; night_fast = False
        known = load_known(); hot = None

        def still_there(o):
            return rd(o["addr"] + 16) == o["w"] and rd(o["addr"] + 20) == o["h"]

        def setup_night(objs):
            nonlocal markers
            sz = lambda o: (o["w"], o["h"])
            markers = [o for o in objs if sz(o) in NIGHT_SIZES]
            btn = [("MON", o) for o in objs if sz(o) == MON_BTN]
            btn += [(ROWS[sz(o)], o) for o in objs if sz(o) in ROWS]
            btn += [("AUDIO", o) for o in objs if sz(o) == BTN_116]
            btn += [("NOSE", o) for o in objs if sz(o) == NOSE]
            st["btn"] = btn
            st["audio_txt"] = [o for o in objs if sz(o) == AUDIO_TXT]
            st["map_txt"] = [o for o in objs if sz(o) == (96, 48)]
            bar = [o for o in markers if sz(o) == PANEL_BAR][0]
            near = [o["addr"] for o in objs if abs(o["addr"] - bar["addr"]) < 0x80000]
            js["blk"] = (min(near) - 0x100000, max(near) + 0x100000)
            js["frames"].clear(); js["sent"] = set()
            found = Counter(k_ for k_, _o in btn)
            out("(boutons trouves : %s)" % ", ".join("%s x%d" % (k_, n) for k_, n in sorted(found.items())))

        def finish(kind, extra_txt=""):
            nonlocal end_t
            if kind == "win":
                for h in range(1, 6):
                    if h not in hours_sent:
                        hours_sent.add(h)
                        self.sh.events.put(("hour", night, h))
                out("VICTOIRE : nuit %s gagnee !%s (nuit finie %.1f s apres son debut)" % (night, extra_txt, end_t - night_t))
                beep(2000, 100, 3, keep=True)
                self.sh.events.put(("win", night))
            elif kind == "death":
                out("Mort pendant la nuit %s%s." % (night, extra_txt))
                self.sh.events.put(("death", night))
            end_t = None
            self.sh.game_state = "menu"

        cake_st = {"t": 0.0, "mt": None, "sent": set(), "old": None}

        def cakes_poll(t):
            """Gateaux des mini-jeux : une cle de la sauvegarde passe a 1 (en nuit ou pendant un mini-jeu)."""
            if t - cake_st["t"] < 1.0:
                return
            cake_st["t"] = t
            m = mtime()
            if m is None or m == cake_st["mt"]:
                return
            cake_st["mt"] = m
            d = read_save(save)
            if cake_st["old"] is None:
                cake_st["old"] = {k_ for k_ in CAKE_KEYS if d.get(k_) == 1}
                if cake_st["old"]:
                    out("ATTENTION : la sauvegarde contient deja %d mini-jeu(x) reussi(s) d'une ancienne partie : "
                        "ils ne comptent pas. Fais New Game dans FNAF 3 pour repartir de zero." % len(cake_st["old"]))
            cake_st["old"] -= {k_ for k_ in CAKE_KEYS if d.get(k_) != 1}       # remis a 0 (New Game)
            for k_, key in CAKE_KEYS.items():
                if d.get(k_) == 1 and key not in cake_st["sent"] and k_ not in cake_st["old"]:
                    cake_st["sent"].add(key)
                    out("%s (sauvegarde : %s=1)." % (EXTRA_LABELS[key], k_))
                    beep(2200, 70, 2)
                    self.sh.events.put(("extra", key))

        try:
            while alive():
                time.sleep(0.01)
                t = time.time()
                cakes_poll(t)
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
                    h = int((t - night_t - HOUR_MARGIN) // seconds_per_hour(night, night_fast))
                    if 1 <= h <= 5 and h not in hours_sent:
                        for hh in range(1, h + 1):
                            if hh not in hours_sent:
                                hours_sent.add(hh)
                                out("%d AM atteint (nuit %s)." % (hh, night))
                                self.sh.events.put(("hour", night, hh))
                    if t - last_check > 0.25:
                        last_check = t
                        if not all(still_there(o) for o in markers):
                            st["night"] = False; self.sh.rects = []
                            end_t = t
                            self.sh.game_state = "fin de nuit %s" % night
                            continue
                elif end_t is not None:
                    if t - last_scan < 0.4:
                        continue
                    last_scan = t
                    if "springtrap" in js["sent"]:
                        finish("death", " (Springtrap)"); continue
                    if mtime() != save_before.get("_mt"):
                        after = read_save(save)
                        won = [k_ for k_ in ("level", "beatgame", "beat6", "beat7")
                               if after.get(k_, 0) > save_before.get(k_, 0)]
                        if won:
                            finish("win", "" if "level" in won else " (%s)" % ", ".join(won))
                            continue
                        # sauvegarde ecrite sans victoire (gateau d'un mini-jeu...) : on continue d'attendre
                        save_before = dict(after); save_before["_mt"] = mtime()
                    if t - end_t > 1.5 and hot:
                        objs = scan_objects(Window(be, *hot))
                        if is_night(objs):
                            setup_night(objs); st["night"] = True; end_t = None; last_check = t
                            out("Bureau retrouve : la nuit %s continue, verrous remis." % night)
                            self.sh.game_state = "nuit %s" % night
                            continue
                    if t - end_t > END_WATCH:
                        out("Nuit %s terminee sans victoire ni mort detectee (mini-jeu ou retour au menu ?)." % night)
                        paused = (night, end_t - night_t, set(hours_sent), t)   # pour reprendre l'horloge
                        end_t = None; self.sh.game_state = "menu"
                else:
                    res = None
                    if (hot or known) and t - last_hot > 0.1:
                        last_hot = t; t0 = time.time()
                        wins = [hot] if hot else []
                        wins += [(a - HOT_MARGIN, a + HOT_MARGIN) for a in known if not hot or not (hot[0] <= a < hot[1])]
                        for w in wins[:3]:
                            objs = scan_objects(Window(be, *w))
                            if is_night(objs):
                                res = ("rapide", objs, time.time() - t0)
                                break
                    self.scan_ctl.value = 1
                    while not self.scan_q.empty():
                        t0s, durs, near = self.scan_q.get()
                        if res is None:
                            res = ("complete", near, durs)
                    if res is not None:
                        kind, objs, dur = res
                        if not all(still_there(o) for o in objs if (o["w"], o["h"]) in NIGHT_SIZES):
                            continue        # resultat perime
                        save_before = read_save(save); save_before["_mt"] = mtime()
                        night = max(1, min(save_before.get("level", 1), 6))
                        night_fast = save_before.get("fast", 0) == 1
                        setup_night(objs); st["night"] = True; night_t = t; last_check = t
                        hours_sent = set()
                        if paused and paused[0] == night and t - paused[3] < 600:
                            # retour au bureau apres un mini-jeu secret : la nuit reprend ou elle en etait
                            night_t = t - paused[1]; hours_sent = set(paused[2])
                            out("(nuit %s reprise a %d s : heures deja envoyees %s)"
                                % (night, paused[1], sorted(hours_sent) or "aucune"))
                        paused = None
                        ad = [o["addr"] for o in markers]
                        hot = (min(ad) - HOT_MARGIN, max(ad) + HOT_MARGIN)
                        known = save_known(ad[0], known)
                        out("Debut de nuit (nuit %s d'apres la sauvegarde%s%s). [recherche %s : %.2f s]"
                            % (night, ", Nightmare" if night == 6 else "",
                               ", triche nuits rapides" if night_fast else "", kind, dur))
                        self.sh.game_state = "nuit %s" % night
                        beep(1500)
        finally:
            st["stop"] = True
            self.scan_ctl.value = 0; self.scan_pid.value = 0
            self.sh.rects = []; self.sh.win = None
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
        self.location_names = {night_location_id(n): "FNAF 3: Night %d Complete" % n for n in range(1, 7)}
        self.location_names.update({EXTRA_IDS[k]: v[1] for k, v in EXTRA.items()})
        self.location_names.update({hour_location_id(n, h): "FNAF 3: Night %d - %d AM" % (n, h)
                                    for n in range(1, 7) for h in range(1, 6)})
        self.seed = ""
        self.connected = False
        self.goal_sent = False
        self.progress = {}

    async def send(self, *msgs):
        await self.transport.send(json.dumps(list(msgs)))

    # ------------------------------------------------ progression locale (pieges deja appliques, boucliers)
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
        lines = ["Archipelago FNAF 3 - client %s - %s" % (CLIENT_VERSION, ts()),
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
                out("ATTENTION : FNAF 3 n'est pas active dans ce slot.")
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
                self.show_checks()          # jumpscare ou nuit gagnee : tableau mis a jour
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
        js = [k for k in EXTRA if k != "honk" and not k.startswith(("cake", "balloon"))
              and (EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing)]
        bonus = [k for k in EXTRA if (k == "honk" or k.startswith(("cake", "balloon")))
                 and (EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing)]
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
            out("   %s  %s" % (mark(EXTRA_IDS[k]), EXTRA_LABELS[k]))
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
                elif ev[0] == "death" and self.slot_data.get("death_link"):
                    await self.send({"cmd": "Bounce", "tags": ["DeathLink"],
                                     "data": {"time": time.time(), "source": self.slot,
                                              "cause": "%s n'a pas survecu a la nuit %s de FNAF 3." % (self.slot, ev[1])}})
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
    # 0.4.0 : lance par la fenetre Archipelago (bouton "FNAF 3 Client") -> pas de questions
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
    """Mode test sans serveur. Touches : F9 = tout bloquer / tout debloquer."""
    out("=" * 60)
    out("MODE HORS LIGNE (test). F9 = tout bloquer / debloquer. Ctrl + C pour arreter.")
    if "--tout-debloque" in sys.argv:
        shared.unlocked = set(ORDER)
    out("Capacites : %s" % ("TOUT DEBLOQUE" if shared.unlocked else "TOUT BLOQUE"))
    shared.block_cheat = "--triche" not in sys.argv
    if not shared.block_cheat:
        out("Triche C + D + '+' AUTORISEE (test).")
    test_dl = "--test-deathlink" in sys.argv
    night_seen = None; dl_done = False; f9 = False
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
                if ev[0] == "hour":
                    out("(hors ligne) CHECK HORAIRE : nuit %d - %d AM" % (ev[1], ev[2]))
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
        out("MOTEUR du client FNAF 3 (lance par la fenetre Archipelago). Laisse cette fenetre ouverte (reduite).")
    out("=" * 60)
    out("Client FNAF 3 %s demarre. Tout est verrouille tant que rien n'est recu." % CLIENT_VERSION)
    try:
        asyncio.run(connect_loop(shared, server, slot, password))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
