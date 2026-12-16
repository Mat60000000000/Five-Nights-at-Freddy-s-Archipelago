# -*- coding: utf-8 -*-
"""
fnaf4_ap_client.py - client Archipelago pour Five Nights at Freddy's 4 (version 0.1.20).
0.1.20 : reconnait aussi les exe modifies (ex. FiveNightsatFreddys4_FR.exe).
0.1.19 : option trap_duration (APWorld 0.10) : duree des pieges x0,5 / x1 / x2 (slot_data).
0.1.18 : partie de M (10/12) : un clic sur l'AUTRE ecran pendant que le jeu est au premier plan etait traite comme
        un clic dans le jeu (et refuse en debut de nuit) : seuls les clics DANS la fenetre du jeu sont controles.
0.1.17 : partie de M (9/12) : jumpscare de Plushtrap entre deux nuits compte comme "rate" (aucun check) : le compte
        d'objets ne suffit pas a separer rate et mort. Maintenant, tout mini-jeu PERDU (texte 308x47) envoie le check
        "Jumpscared by Plushtrap" ; gagne (pas de texte) = "Fun with Plushtrap".
0.1.16 : test 15 de M (rate, gagne, mort) : 308x47 vu = rate OU mort ; pas de 308x47 = gagne. Rate : 5 objets
        apres la fin ; mort : 11 objets (jumpscare) -> mort si 8 objets ou plus.
0.1.15 : test 14 de M : le texte 308x47 apparait quand on RATE (et pas quand on gagne). Nouvelle regle a verifier :
        308x47 vu = rate (aucun check) ; sinon peu d'objets a la fin (ecran du jumpscare) = mort ; sinon gagne.
        Le mini-jeu est suivi par une recherche complete toutes les 0,25 s (fil a part), resume dans le journal.
0.1.14 : mini-jeu de Plushtrap (reperage de M, 9/12) : ecran = grille de 50x50 + texte 238x47 ; gagne = texte
        308x47 ; perdu = l'ecran disparait sans ce texte. Checks "Fun with Plushtrap" (gagne) et "Jumpscared by
        Plushtrap" (perdu). Gagne entre deux nuits : la nuit suivante commence a 2 AM (1 AM et 2 AM envoyes).
        Pendant le mini-jeu, les clics ne sont plus refuses.
0.1.13 : reperage du mini-jeu de Plushtrap (--diag) : F6 = photo de l'ecran (objets apparus / disparus depuis la
        photo precedente, et image des grandes animations).
0.1.12 : victoire aussi reconnue si la nuit a dure ses 6 heures (6 x 60 s) sans jumpscare : utile quand la
        sauvegarde ne change pas (beat5 a beat8 deja a 1, nuits 6 et 7 lancees du menu).
0.1.11 : test de M : un clic sur le jeu quand il n'est PAS au premier plan (apres la touche Windows) passait
        sans controle (triches, mais aussi portes) : le client regarde maintenant la fenetre SOUS la souris.
0.1.10 : test 10 de M : les triches marchaient encore (le texte CHEATS et la liste de droite n'etaient pas dans le bloc
        d'objets retenu). CHEATS choisi = clic dans sa ligne (x < 460, y 280 a 312), et les textes des triches
        sont cherches dans tout le jeu ; tant que CHEATS est choisi, toute la liste de droite est bloquee.
0.1.9 : test 9 de M : ecran EXTRA reconnu (clics autorises) ; triches (House Map, Fast Nights, Danger Indicator)
        bloquees (elles s'enlevent au redemarrage du jeu : jamais actives) ; 6TH NIGHT = nuit 6, NIGHTMARE (extras) =
        nuit 7 ; nuit 7 et 8 : fin de nuit sans jumpscare reconnu apres 4 AM = Nightmare (image fixe, pas d'animation).
0.1.8 : reperage des autres ecrans (Extra, Nightmare, Challenges, Cheats...) : le journal decrit chaque nouvel
        ecran (textes) et les objets sous la souris a chaque clic hors de la chambre.
0.1.7 : test de M (9/12) : Fredbear (nuit 5) = images 106 a 118 (nouveau check). Nightmare pas trouve :
        le journal note maintenant les images de TOUS les marqueurs avant une fin de nuit, et les options du menu cliquees.
0.1.6 : test de M (9/12, nuit 2) : Chica, Bonnie et Foxy reconnus ; Freddy = images 193 a 215 (S avait 269 a 295,
        garde aussi) ; Cupcake = images 216 a 240 (nouveau check "Jumpscared by Cupcake").
0.1.5 : honk = clic sur le nez de Freddy (objet 11x11, sur la peluche face au placard, reperage de M le 9/12) ;
        le clic sur le nez passe meme si le placard est verrouille (il ne fait pas courir au placard).
        Checks horaires envoyes pendant la nuit : nuit 1 gagnee en 358,8 s, soit 60 s par heure.
        Victoire = la cle "night" de la sauvegarde augmente (nuit 1 gagnee : night 0 -> 2).
0.1.4 : test de M : des clics passaient au bord de l'ecran (x = 0 pour la porte gauche, x = 1009 a 1022 pour la
        porte droite, hors des zones 262x538) : zone gauche elargie de 40 vers la gauche, droite de 40 vers la droite ;
        si une lecture des zones rate un instant (vue qui tourne), les dernieres positions servent encore 1 s.
0.1.3 : en se retournant vers le lit, les objets de la chambre sont recrees : au retour, un clic rapide passait
        avant que le client les retrouve (test de M, porte gauche). Entre-temps, les zones restent bloquees a leur
        position de retour (vue de face) ; la chambre est recherchee toutes les 0,05 s au lieu de 0,4 s.
        Journal : recherche complete des objets sous la souris quand on n'est pas dans la chambre (nez de Freddy).
0.1.2 : au tout debut de la nuit, un clic passait avant que le client trouve la chambre (test de M) :
        comme FNAF 2, des que le menu (ou l'ecran de mort) disparait, et apres une nuit gagnee, les clics dans
        le jeu sont refuses jusqu'a ce que la chambre soit trouvee (si une des 3 zones est verrouillee).
0.1.1 : test de M (9/12) : le placard s'ouvrait par le texte "Click here..." (objet 401x188 au centre),
        hors de la zone 262x538 : ce texte est maintenant bloque aussi avec le placard.
0.1.0 : premiere version (reperage de M le 9/12) :
        - courir a la porte gauche / au placard / a la porte droite = clic sur les 3 zones de la chambre
          (objets 262x538, qui bougent avec la vue : positions relues 100 fois par seconde) ;
        - Shift (fermer porte ou placard) et Ctrl (lampe) bloques au clavier ;
        - se retourner vers le lit reste libre.
        Journal de test (--diag) : objets sous la souris a chaque clic de nuit (pour trouver le nez de Freddy),
        changements de la sauvegarde fn4, debut / fin de nuit, animations de jumpscare.

Lancement : par la fenetre Archipelago (bouton "FNAF 4 Client"), ou EN ADMINISTRATEUR : py fnaf4_ap_client.py
Test sans serveur (tout bloque) :             py fnaf4_ap_client.py --hors-ligne --diag
  En test : F9 = tout bloquer / tout debloquer.
Fichiers necessaires : fnaf_scanner.py, fnaf_move_test.py. Paquets : numpy, websockets.
Journal : fnaf4_ap_log.txt
"""
import asyncio, ctypes, json, os, queue, random, struct, sys, threading, time, uuid
if "--bip-refus" in sys.argv or "--tous-les-bips" in sys.argv:
    os.environ["FNAF4_BIP_REFUS"] = "1"
from collections import Counter, deque
from ctypes import wintypes
from datetime import datetime

GAME = "Five Nights at Freddy's 4"
GAME_TAG = "FNAF 4"
CLIENT_VERSION = "0.1.20"
COMPATIBLE_WORLDS = ("0.9", "0.10")
AP_VERSION = {"major": 0, "minor": 6, "build": 8, "class": "Version"}
EXE = "FiveNightsatFreddys4.exe"
LOG = "fnaf4_ap_log.txt"
STATUS = "fnaf4_ap_status.txt"
CONFIG = "fnaf4_ap_config.txt"
PROGRESS = "fnaf4_ap_progress.json"
SAVE_NAME = "fn4"

BASE_ID = 7_460_000
GI = 4                                   # index de FNAF 4
ABILITIES = [                            # (cle, nom affiche, nom Archipelago, decalage)
    ("LEFT", "Porte gauche", "FNAF 4: Left Door", 1),
    ("RIGHT", "Porte droite", "FNAF 4: Right Door", 2),
    ("CLOSET", "Placard", "FNAF 4: Closet", 3),
    ("CLOSE", "Fermer (Shift)", "FNAF 4: Close Doors", 4),
    ("LIGHT", "Lampe (Ctrl)", "FNAF 4: Flashlight", 5),
]
EMOJI = {'LEFT': '🚪', 'RIGHT': '🚪', 'CLOSET': '🚪', 'CLOSE': '✋', 'LIGHT': '🔦'}
ORDER = [a[0] for a in ABILITIES]
KEY_NAMES = {a[0]: a[1] for a in ABILITIES}
ABILITY_IDS = {BASE_ID + 100 * GI + a[3]: (a[0], a[2]) for a in ABILITIES}

ID_BATTERY, ID_CUPCAKE = BASE_ID + 1, BASE_ID + 2
ID_POWER_DRAIN, ID_DOOR_JAM, ID_BLACKOUT, ID_STATIC = BASE_ID + 11, BASE_ID + 12, BASE_ID + 13, BASE_ID + 14
TRAPS = {   # id -> (nom, cles bloquees, secondes)
    ID_POWER_DRAIN: ("Power Drain", ORDER, 10),
    ID_DOOR_JAM: ("Door Jam", ["CLOSE"], 15),
    ID_BLACKOUT: ("Blackout", ["LIGHT"], 15),
    ID_STATIC: ("Static Burst", ["LEFT", "RIGHT", "CLOSET"], 15),
}
NIGHTS = 8


def night_location_id(night):
    return BASE_ID + GI * 1000 + night * 10


def hour_location_id(night, hour):
    return night_location_id(night) + hour


EXTRA = {   # cle -> (decalage, nom Archipelago, libelle)
    "freddy": (1, "FNAF 4: Jumpscared by Nightmare Freddy", "Jumpscare de Nightmare Freddy"),
    "bonnie": (2, "FNAF 4: Jumpscared by Nightmare Bonnie", "Jumpscare de Nightmare Bonnie"),
    "chica": (3, "FNAF 4: Jumpscared by Nightmare Chica", "Jumpscare de Nightmare Chica"),
    "foxy": (4, "FNAF 4: Jumpscared by Nightmare Foxy", "Jumpscare de Nightmare Foxy"),
    "cupcake": (5, "FNAF 4: Jumpscared by Cupcake", "Jumpscare du Cupcake"),
    "fredbear": (6, "FNAF 4: Jumpscared by Nightmare Fredbear", "Jumpscare de Nightmare Fredbear"),
    "nightmare": (7, "FNAF 4: Jumpscared by Nightmare", "Jumpscare de Nightmare"),
    "plushtrap": (8, "FNAF 4: Jumpscared by Plushtrap", "Jumpscare de Plushtrap (mini-jeu perdu)"),
    "plushtrap_win": (21, "FNAF 4: Fun with Plushtrap", "Mini-jeu de Plushtrap gagne"),
    "honk": (11, "FNAF 4: Honk Freddy's Nose", "Honk (nez de Freddy)"),
}
EXTRA_IDS = {k: BASE_ID + GI * 1000 + 900 + v[0] for k, v in EXTRA.items()}
EXTRA_LABELS = {k: v[2] for k, v in EXTRA.items()}


def _ranges(nums):
    """[1,2,3,7,8] -> '1-3, 7-8'"""
    res = []; st_ = None; pv = None
    for n in nums:
        if st_ is None:
            st_ = pv = n
        elif n == pv + 1:
            pv = n
        else:
            res.append("%d-%d" % (st_, pv) if st_ != pv else str(st_)); st_ = pv = n
    if st_ is not None:
        res.append("%d-%d" % (st_, pv) if st_ != pv else str(st_))
    return ", ".join(res)


def _r(a, b):
    return set(range(a, b + 1))


# animations reperees par S le 7/12 (objet 1024x768 en 0,0, marqueur -8 = 5, numero d'image +120)
JUMPSCARES = {   # cle -> (marqueur -8, images, nombre d'images DIFFERENTES vues en 3 s)
    "freddy": (5, _r(193, 215) | _r(269, 295), 5),
    "cupcake": (5, _r(216, 240), 5),
    "fredbear": (5, _r(106, 118), 5),
    "foxy": (5, _r(75, 105), 5),
    "bonnie": (5, _r(162, 189) | _r(241, 264), 5),
    "chica": (5, _r(140, 161), 5),
}

GAME_W, GAME_H = 1024, 768               # FNAF 4 est ETIRE sur toute la fenetre (reperage 9/12)
ZONE = (262, 538)                        # les 3 zones de la chambre : porte gauche, placard, porte droite
NIGHT_SIZES = (ZONE, (998, 80))          # presents seulement dans la chambre
ZONE_KEYS = ("LEFT", "CLOSET", "RIGHT")  # de gauche a droite
MENU_BAR = (1024, 50)                    # options du menu principal
DEATH_SIZES = ((560, 100), (551, 92))    # ecran apres une mort
PRE_MAX = 20                             # secondes de blocage au plus apres la disparition du menu
EDGE_EXT = 40                            # zones des portes elargies vers le bord de l'ecran
RETURN_RECTS = [("LEFT", (18 - EDGE_EXT, 148, 262 + EDGE_EXT, 538)), ("CLOSET", (576, 130, 262, 538)),
                ("RIGHT", (1020, 132, 262 + EDGE_EXT, 538)), ("CLOSET", (312, 200, 401, 188))]
RETURN_MARGIN = 10
NOSE = (11, 11)                          # nez de Freddy (peluche face au placard) : clic = honk
EXTRAS_SIG = ((109, 17), (182, 17), (177, 17))      # ecran EXTRA : CHEATS, CHALLENGES, NIGHTMARE (textes de gauche)
CHEAT_TXT = ((168, 17), (185, 17), (299, 17))       # HOUSE MAP, FAST NIGHTS, DANGER INDICATOR (liste de droite)
CHEAT_ZONE = (440, 274, 1010, 400)                  # liste de droite quand CHEATS est choisi (coches + textes)
LAUNCH = {(158, 17): "new", (151, 17): "continue", (161, 17): 6, (177, 17): 7}   # bouton du menu -> nuit
PLUSH_TXT, PLUSH_WIN, PLUSH_TILE = (238, 47), (308, 47), (50, 50)   # mini-jeu de Plushtrap
HINT = (401, 188)                        # texte "Click here..." au centre : ouvre aussi le placard
MARGIN = 3
VK_SHIFT = (0x10, 0xA0, 0xA1)
VK_CTRL = (0x11, 0xA2, 0xA3)
END_WATCH = 15.0
HOT_MARGIN = 8 * 1024 * 1024
TEST_DL_AFTER = 60
HOUR_MARGIN = 2.0


def seconds_per_hour(night, fast=False):
    return 60.0                          # nuit 1 gagnee en 358,8 s (M, 9/12)


def ts():
    return datetime.now().strftime("%H:%M:%S")


def out(m):
    line = "[%s] %s" % (ts(), m)
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode("ascii", "replace").decode(), flush=True)
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass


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


KNOWN = "fnaf4_ap_memoire.txt"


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
    return c[ZONE] >= 3 and all(c[s] >= 1 for s in NIGHT_SIZES)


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
            z = [o for o in objs if (o["w"], o["h"]) == ZONE][0]
            near = [o for o in objs if abs(o["addr"] - z["addr"]) < 0x80000]
            q.put(("night", t0, time.time() - t0, near))
        else:
            c = Counter((o["w"], o["h"]) for o in objs)
            if c[PLUSH_TXT] >= 1 and c[PLUSH_TILE] >= 8:
                q.put(("plush", t0, time.time() - t0, [o for o in objs if (o["w"], o["h"]) == PLUSH_TXT]))
            elif c[MENU_BAR] >= 2 or all(c[sz] for sz in DEATH_SIZES) or all(c[sz] for sz in EXTRAS_SIG):
                q.put(("menu", t0, time.time() - t0, menu_cluster(objs)))
            elif "--diag" in sys.argv:
                cand = sorted(o["addr"] for o in objs if 8 <= o["w"] <= 1100 and 8 <= o["h"] <= 60)
                if len(cand) >= 3:
                    mid = cand[len(cand) // 2]
                    q.put(("screen", t0, time.time() - t0,
                           [o for o in objs if abs(o["addr"] - mid) < 0x8000 and 8 <= o["w"] <= 1100 and 8 <= o["h"] <= 800][:80]))


def menu_cluster(objs):
    """Objets de l'ecran affiche : le bloc d'adresses contigues autour des objets du menu."""
    ref = [o["addr"] for o in objs if (o["w"], o["h"]) == MENU_BAR or (o["w"], o["h"]) in DEATH_SIZES
           or (o["w"], o["h"]) in EXTRAS_SIG]
    if not ref:
        return []
    mid = sorted(ref)[len(ref) // 2]
    res = [o for o in objs if abs(o["addr"] - mid) < 0x8000 and 8 <= o["w"] <= 1100 and 8 <= o["h"] <= 800][:150]
    keep = set(EXTRAS_SIG) | set(CHEAT_TXT) | set(LAUNCH)
    res += [o for o in objs if (o["w"], o["h"]) in keep and o not in res]
    return res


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
        self.pre_block = False   # une nuit se prepare : clics refuses tant que la chambre n'est pas trouvee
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


SHM_WIN, SHM_PRE, SHM_LOCK, SHM_N, SHM_PID, SHM_R = 0, 5, 6, 7, 8, 10
MAX_RECTS = 16
KEY_CODE = {"LEFT": 1, "CLOSET": 2, "RIGHT": 3, "NOSE": 4, "CHEAT": 5}
LOCK_BIT = {"LEFT": 1, "RIGHT": 2, "CLOSET": 4, "CLOSE": 8, "LIGHT": 16}


def hook_process(shm, q):
    """Processus d'interception : refuse les clics et les touches des capacites verrouillees."""
    refus_bip = os.environ.get("FNAF4_BIP_REFUS") == "1"
    u = ctypes.WinDLL("user32"); k = ctypes.WinDLL("kernel32")
    k.GetModuleHandleW.restype = wintypes.HMODULE
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    u.SetWindowsHookExW.restype = ctypes.c_void_p
    u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    u.CallNextHookEx.restype = LRESULT
    u.GetMessageW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
    hooks = {}
    code_key = {v: k_ for k_, v in KEY_CODE.items()}
    st = {"eat_up": False, "passed": set(), "refused": set()}

    def locked(key):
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
        """Fenetre du jeu : au premier plan, ou sous la souris (clic qui met le jeu au premier plan)."""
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
                if st["eat_up"]:
                    st["eat_up"] = False
                    return 1
            elif n == 0 and wp == 0x201:
                m = ctypes.cast(lp, ctypes.POINTER(MSLL)).contents
                w = game_win(m.x, m.y)
                if w:
                    g = to_game(m.x, m.y, w)
                    if not (0 <= g[0] < GAME_W and 0 <= g[1] < GAME_H):
                        return u.CallNextHookEx(hooks.get("m"), n, wp, lp)   # clic hors du jeu (autre ecran)
                    hit = hits(g)
                    bad = sorted({k_ for k_ in hit if k_ in LOCK_BIT and locked(k_)})
                    if "CHEAT" in hit:
                        bad = ["CHEAT"]              # triches du menu EXTRA : toujours refusees
                    elif "NOSE" in hit:
                        bad = []                     # le nez ne fait pas courir au placard : toujours libre
                        q.put(("nose",))
                    if bad:
                        q.put(("refus", ",".join(bad)))
                        q.put(("clic", g[0], g[1], "refuse"))
                        (refus_bip and beep(400, 80, keep=True))
                        st["eat_up"] = True
                        return 1
                    if shm[SHM_PRE] and any(locked(k_) for k_ in ("LEFT", "RIGHT", "CLOSET")):
                        q.put(("refus", "PRE"))
                        st["eat_up"] = True
                        return 1
                    q.put(("clic", g[0], g[1], "laisse passer"))
        except Exception:
            pass
        return u.CallNextHookEx(hooks.get("m"), n, wp, lp)

    @HOOKPROC
    def key_proc(n, wp, lp):
        try:
            if n == 0:
                kb = ctypes.cast(lp, ctypes.POINTER(KBLL)).contents
                vk = kb.vk
                key = "CLOSE" if vk in VK_SHIFT else "LIGHT" if vk in VK_CTRL else None
                if key:
                    down = wp in (0x100, 0x104)
                    if down:
                        if vk in st["passed"]:
                            pass                        # touche deja enfoncee et acceptee (repetition)
                        elif shm[SHM_WIN] and locked(key):
                            if vk not in st["refused"]:
                                st["refused"].add(vk)
                                q.put(("refus", key))
                                (refus_bip and beep(400, 80, keep=True))
                            return 1
                        else:
                            st["passed"].add(vk)
                    else:
                        if vk in st["refused"]:
                            st["refused"].discard(vk)
                            return 1                    # relachement d'une touche refusee
                        st["passed"].discard(vk)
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
            shm[SHM_PRE] = 1 if sh.pre_block else 0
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
                        if ev[1] == "CHEAT":
                            out("(triche refusee : House Map, Fast Nights et Danger Indicator sont interdites)")
                        elif ev[1] == "PRE":
                            out("(clic refuse : la nuit commence, chambre pas encore trouvee)")
                        else:
                            names = ", ".join(KEY_NAMES.get(x, x) for x in ev[1].split(","))
                            out("(refuse : %s verrouille)" % names)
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
                        sh.events.put(("extra", "honk"))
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
        DIAG = "--diag" in sys.argv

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
        st = {"stop": False, "night": False, "zones": [], "hot": None, "clicks": queue.Queue()}
        js = {"blk": None, "frames": deque(maxlen=30000), "sent": set(), "tick": 0}

        def live(o):
            if rd(o["addr"] + 16) != o["w"] or rd(o["addr"] + 20) != o["h"]:
                return None
            L, T = rd(o["fl"]), rd(o["ft"])
            if L is None or T is None:
                return None
            return (L, T, o["w"], o["h"])

        def zone_rects():
            """[(cle, (L, T, w, h))] des 3 zones, de gauche a droite (doublons enleves)."""
            pos = []
            for o in st["zones"]:
                p = live(o)
                if p and p not in pos:
                    pos.append(p)
            if len(pos) != 3:
                return []
            pos.sort()
            return list(zip(ZONE_KEYS, pos))

        def on_click(gx, gy, verdict):
            if DIAG and (st["night"] or end_t is not None):
                st["clicks"].put((time.time(), gx, gy, verdict, zone_rects()))
            elif st.get("menu_objs"):
                um = []                 # tout de suite : le menu disparait juste apres le clic
                for o in st["menu_objs"]:
                    p = live(o)
                    if p and p[0] <= gx < p[0] + p[2] and p[1] <= gy < p[1] + p[3]:
                        s_ = "%dx%d@%d,%d" % (p[2], p[3], p[0], p[1])
                        if s_ not in um:
                            um.append(s_)
                if st.get("extras_on") and gx < 460 and verdict != "refuse":
                    if 280 <= gy < 312:
                        st["extras_sel"] = "cheats"
                    elif 40 <= gy < 395 or gy >= 700:
                        st["extras_sel"] = None
                for s_ in um:
                    sz_ = tuple(int(x) for x in s_.split("@")[0].split("x"))
                    if sz_ in LAUNCH and verdict != "refuse":
                        st["launch"] = LAUNCH[sz_]
                    if sz_ == (109, 17):
                        st["extras_sel"] = "cheats"
                    elif sz_ in ((182, 17), (177, 17), (227, 17), (214, 17), (278, 17), (179, 17), (323, 17), (366, 17)):
                        st["extras_sel"] = None
                if DIAG:
                    st["clicks"].put((time.time(), gx, gy, verdict, ("MENU", um)))

        self.sh.on_click = on_click

        # --- fil 1 : fenetre du jeu + rectangles des zones pour l'interception (100 fois par seconde)
        def updater():
            while not st["stop"]:
                time.sleep(0.01)
                try:
                    self.sh.win = game_fg()
                    rects = []
                    if not st["night"] and not st.get("between") and "--triche" not in sys.argv:
                        cz = st.get("extras_sel") == "cheats" and st.get("extras_on")
                        for o in st.get("cheat_objs", []):
                            if live(o):
                                cz = True
                        if cz:
                            rects.append(("CHEAT", CHEAT_ZONE))
                    if not st["night"] and st.get("between"):
                        # chambre quittee (lit ?) : au retour, elle reapparait vue de face ; bloque d'avance
                        for key, p in RETURN_RECTS:
                            m_ = RETURN_MARGIN
                            rects.append((key, (p[0] - m_, p[1] - m_, p[0] + p[2] + m_, p[1] + p[3] + m_)))
                    if st["night"]:
                        zr = zone_rects()
                        now_ = time.time()
                        if zr:
                            st["last_zr"] = (now_, list(zr))
                        elif st.get("last_zr") and now_ - st["last_zr"][0] < 1.0:
                            zr = list(st["last_zr"][1])      # lecture ratee un instant : dernieres positions
                        zr = [(k_, (p[0] - EDGE_EXT, p[1], p[2] + EDGE_EXT, p[3])) if k_ == "LEFT" and p[2] == ZONE[0]
                              else (k_, (p[0], p[1], p[2] + EDGE_EXT, p[3])) if k_ == "RIGHT" and p[2] == ZONE[0]
                              else (k_, p) for k_, p in zr]
                        if zr:
                            for o in st.get("hint", []):
                                p = live(o)
                                if p and ("CLOSET", p) not in zr:
                                    zr.append(("CLOSET", p))
                        for o in st.get("nose", []):
                            p = live(o)
                            if p:
                                rects.insert(0, ("NOSE", (p[0] - 1, p[1] - 1, p[0] + p[2] + 1, p[1] + p[3] + 1)))
                        for key, p in zr:
                            r = (key, (p[0] - MARGIN, p[1] - MARGIN, p[0] + p[2] + MARGIN, p[1] + p[3] + MARGIN))
                            if r not in rects:
                                rects.append(r)
                    self.sh.rects = rects
                except Exception:
                    pass

        # --- fil 2 : animations de jumpscare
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
                        if mk == 5 or DIAG:
                            js["frames"].append((t, mk, struct.unpack_from("<i", raw, o + 120)[0]))
                    js["tick"] += 1
                    if js["tick"] % 5 == 0:
                        key = classify([s for s in js["frames"] if t - s[0] <= 3], js["sent"])
                        if key:
                            js["sent"].add(key)
                            out("%s (pendant le jumpscare)." % EXTRA_LABELS[key])
                            self.sh.events.put(("extra", key))
                time.sleep(0.005)

        # --- fil 3 (test --diag) : objets sous la souris a chaque clic (pour trouver le nez de Freddy)
        def click_diag():
            while not st["stop"]:
                try:
                    t, gx, gy, verdict, zr = st["clicks"].get(timeout=0.5)
                except queue.Empty:
                    continue
                if isinstance(zr, tuple):   # clic dans un menu : objets du menu sous la souris
                    um = zr[1]
                    out("(diag) clic dans le menu en %d,%d : %s" % (gx, gy, " | ".join(um) or "rien"))
                    continue
                zs = " ; ".join("%s %d,%d" % (key, p[0], p[1]) for key, p in zr) or "aucune"
                under = []
                if st["hot"]:
                    try:
                        for o in scan_objects(Window(be, *st["hot"])):
                            p = live(o)
                            if p and p[0] <= gx < p[0] + p[2] and p[1] <= gy < p[1] + p[3]:
                                s = "%dx%d@%d,%d" % (p[2], p[3], p[0], p[1])
                                if s not in under:
                                    under.append(s)
                    except Exception:
                        pass
                if not under and not st["night"] and time.time() - st.get("full_diag", 0) > 2:
                    st["full_diag"] = time.time()
                    try:
                        for o in fast_scan(be):
                            if o["w"] > 400 or o["h"] > 400:
                                continue
                            p = live(o)
                            if p and p[0] <= gx < p[0] + p[2] and p[1] <= gy < p[1] + p[3]:
                                s = "%dx%d@%d,%d (complete)" % (p[2], p[3], p[0], p[1])
                                if s not in under:
                                    under.append(s)
                    except Exception:
                        pass
                under.sort(key=lambda s: int(s.split("x")[0]) * int(s.split("x")[1].split("@")[0]))
                out("(diag) clic %s en %d,%d | zones : %s | sous la souris (petit -> grand) : %s"
                    % (verdict, gx, gy, zs, " | ".join(under[:12]) or "rien"))

        threading.Thread(target=updater, daemon=True).start()
        threading.Thread(target=js_watch, daemon=True).start()
        threading.Thread(target=click_diag, daemon=True).start()

        # --- fil 4 (test --diag) : F6 = photo de l'ecran (mini-jeu de Plushtrap)
        def f6_photo():
            uk = ctypes.WinDLL("user32"); uk.GetAsyncKeyState.argtypes = [ctypes.c_int]
            prev = None; n = 0; was = False
            while not st["stop"]:
                time.sleep(0.03)
                d = bool(uk.GetAsyncKeyState(0x75) & 0x8000)
                if not d or was:
                    was = d; continue
                was = True; n += 1; t0 = time.time()
                try:
                    objs = fast_scan(be)
                except Exception as e:
                    out("(F6) erreur %r" % (e,)); continue
                cur = {}
                for o in objs:
                    p = live(o)
                    if p:
                        cur.setdefault("%dx%d@%d,%d" % (p[2], p[3], p[0], p[1]), o)
                out("(F6) PHOTO %d en %.1f s : %d objets" % (n, time.time() - t0, len(cur)))
                if prev is not None:
                    app = sorted(set(cur) - set(prev)); dis = sorted(set(prev) - set(cur))
                    out("(F6)   apparus %d : %s" % (len(app), " | ".join(app[:60])))
                    out("(F6)   disparus %d : %s" % (len(dis), " | ".join(dis[:60])))
                else:
                    txt = sorted(k_ for k_ in cur if 8 <= cur[k_]["h"] <= 60)
                    out("(F6)   textes : %s" % " | ".join(txt[:60]))
                big = []
                for k_, o in cur.items():
                    if o["w"] >= 250 and o["h"] >= 250:
                        big.append("%s m%s i%s" % (k_, rd(o["addr"] - 8), rd(o["addr"] + 120)))
                out("(F6)   grandes : %s" % " | ".join(sorted(big)[:40]))
                prev = cur
                beep(1800, 80, keep=True)

        if DIAG:
            threading.Thread(target=f6_photo, daemon=True).start()

        # --- fil 5 : mini-jeu de Plushtrap (recherche complete toutes les 0,25 s jusqu'a la fin du mini-jeu)
        def plush_watch():
            t0 = time.time(); seen = t0; missed = False; hist = deque(maxlen=12)
            while not st["stop"]:
                time.sleep(0.25)
                try:
                    c_ = Counter((o["w"], o["h"]) for o in fast_scan(be))
                except Exception:
                    continue
                now = time.time()
                n_ = sum(c_.values())
                hist.append((round(now - t0, 1), n_, c_[PLUSH_TILE], c_[PLUSH_WIN]))
                if c_[PLUSH_WIN]:
                    missed = True
                if c_[PLUSH_TILE] >= 8:
                    seen = now
                elif now - seen > 3.0:
                    break
            tail = [h for h in hist if h[0] <= seen - t0 + 3.0]
            low = min((h[1] for h in hist if h[0] > seen - t0), default=999)
            if DIAG:
                out("(diag) fin du mini-jeu : %.0f s ; 308x47 vu = %s ; objets apres la fin (min) = %s ; dernieres photos (s, objets, cases, 308) : %s"
                    % (seen - t0, missed, low, " ".join("%s/%s/%s/%s" % h for h in tail)))
            if missed:                                    # perdu (rate ou mort) : check du jumpscare
                out("%s." % EXTRA_LABELS["plushtrap"])
                self.sh.events.put(("extra", "plushtrap"))
            else:
                out("%s." % EXTRA_LABELS["plushtrap_win"])
                beep(2200, 70, 2)
                self.sh.events.put(("extra", "plushtrap_win"))
                if st.get("after_win"):
                    st["plush_bonus"] = time.time()          # entre deux nuits (pas depuis les extras)
            st["plush"] = None
            if st.get("after_win"):
                self.sh.pre_block = True        # la nuit suivante arrive : clics refuses jusqu'a la chambre

        markers = []
        night = None; night_t = 0.0; save_before = {}; end_t = None; last_check = 0.0; last_scan = 0.0
        killed = False; last_hot = 0.0; hours_sent = set()
        known = load_known(); hot = None
        menu = {"watch": [], "gone": 0.0}; last_mw = 0.0
        sv = {"mt": mtime(), "d": read_save(save), "t": 0.0}
        if DIAG:
            out("(diag) sauvegarde fn4 au lancement : %s" % (sv["d"] or "vide"))

        def still_there(o):
            return rd(o["addr"] + 16) == o["w"] and rd(o["addr"] + 20) == o["h"]

        def save_poll(t):
            if t - sv["t"] < 0.5:
                return
            sv["t"] = t
            m = mtime()
            if m == sv["mt"]:
                return
            sv["mt"] = m
            d = read_save(save)
            if DIAG:
                ch = {k_: (sv["d"].get(k_), v) for k_, v in d.items() if sv["d"].get(k_) != v}
                out("(diag) sauvegarde fn4 modifiee : %s" % (", ".join("%s %s -> %s" % (k_, a, b) for k_, (a, b) in ch.items()) or "rien de change"))
            sv["d"] = d

        def setup_night(objs):
            nonlocal markers
            sz = lambda o: (o["w"], o["h"])
            markers = [o for o in objs if sz(o) in NIGHT_SIZES]
            st["zones"] = [o for o in objs if sz(o) == ZONE]
            st["hint"] = [o for o in objs if sz(o) == HINT]
            st["nose"] = [o for o in objs if sz(o) == NOSE][:4]
            z = st["zones"][0]
            near = [o["addr"] for o in objs if abs(o["addr"] - z["addr"]) < 0x80000]
            js["blk"] = (min(near) - 0x100000, max(near) + 0x100000)
            js["frames"].clear(); js["sent"] = set()
            out("(zones trouvees : %s)" % (" ; ".join("%s %d,%d" % (key, p[0], p[1]) for key, p in zone_rects()) or "PAS 3 ZONES"))

        def finish(kind, extra_txt=""):
            nonlocal end_t
            st["between"] = False
            dur = end_t - night_t
            if kind == "win":
                for h in range(1, 6):
                    if h not in hours_sent:
                        hours_sent.add(h)
                        self.sh.events.put(("hour", night, h))
                self.sh.pre_block = True; st["after_win"] = True    # 6 AM -> (mini-jeu) -> nuit suivante : clics refuses jusqu'a la chambre
                out("VICTOIRE : nuit %s gagnee !%s (nuit finie %.1f s apres son debut)" % (night, extra_txt, dur))
                beep(2000, 100, 3, keep=True)
                self.sh.events.put(("win", night))
            elif kind == "death":
                out("Mort pendant la nuit %s%s (%.1f s apres le debut)." % (night, extra_txt, dur))
                self.sh.events.put(("death", night))
            end_t = None
            self.sh.game_state = "menu"

        WIN_KEYS = ("night", "beat5", "beat6", "beat7", "beat8")
        try:
            while alive():
                time.sleep(0.01)
                t = time.time()
                save_poll(t)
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
                    h = int((t - night_t - HOUR_MARGIN) // seconds_per_hour(night))
                    if 1 <= h <= 5 and h not in hours_sent:
                        for hh in range(1, h + 1):
                            if hh not in hours_sent:
                                hours_sent.add(hh)
                                out("%d AM atteint (nuit %s)." % (hh, night))
                                self.sh.events.put(("hour", night, hh))
                if st["night"]:
                    if t - last_check > 0.25:
                        last_check = t
                        if not all(still_there(o) for o in markers):
                            st["night"] = False; st["between"] = True
                            end_t = t
                            self.sh.game_state = "fin de nuit %s" % night
                            if DIAG:
                                out("(diag) objets de la chambre disparus (%.1f s apres le debut de nuit)" % (t - night_t))
                                for mk_ in sorted({mk for t_, mk, im in js["frames"] if t - t_ <= 6}):
                                    fr = sorted({im for t_, mk, im in js["frames"] if t - t_ <= 6 and mk == mk_})
                                    out("(diag) images d'animation (-8=%s) vues les 6 dernieres s : %s" % (mk_, _ranges(fr)))
                            continue
                elif end_t is not None:
                    if t - last_scan < 0.05:
                        continue
                    last_scan = t
                    if js["sent"] - {"honk"}:
                        finish("death", " (%s)" % ", ".join(EXTRA_LABELS[x] for x in js["sent"])); continue
                    if mtime() != save_before.get("_mt"):
                        after = read_save(save)
                        won = [k_ for k_ in WIN_KEYS if after.get(k_, 0) > save_before.get(k_, 0)]
                        if won:
                            finish("win", " (%s)" % ", ".join("%s %s -> %s" % (k_, save_before.get(k_, 0), after[k_]) for k_ in won))
                            continue
                        save_before = dict(after); save_before["_mt"] = mtime()
                    if hot:
                        objs = scan_objects(Window(be, *hot))
                        if is_night(objs):
                            setup_night(objs); st["night"] = True; st["between"] = False; end_t = None; last_check = t
                            out("Chambre retrouvee : la nuit %s continue, verrous remis." % night)
                            self.sh.game_state = "nuit %s" % night
                            continue
                    if t - end_t > 3.0 and end_t - night_t >= 6 * seconds_per_hour(night) - 5:
                        finish("win", " (nuit complete : %.0f s sans jumpscare)" % (end_t - night_t))
                        continue
                    if t - end_t > END_WATCH and night >= 7 and end_t - night_t >= 4 * seconds_per_hour(night) + HOUR_MARGIN:
                        finish("death", " (Nightmare : fin apres 4 AM sans autre jumpscare)")
                        js["sent"].add("nightmare")
                        out("%s (fin de nuit %s apres 4 AM)." % (EXTRA_LABELS["nightmare"], night))
                        self.sh.events.put(("extra", "nightmare"))
                        continue
                    if t - end_t > END_WATCH:
                        out("Nuit %s terminee sans victoire ni jumpscare reconnu (mort ? retour au menu ?) - %.1f s apres le debut."
                            % (night, end_t - night_t))
                        self.sh.events.put(("end_unknown", night)); st["between"] = False
                        end_t = None; self.sh.game_state = "menu"
                else:
                    res = None
                    if menu["watch"] and not menu["gone"] and t - last_mw > 0.02:
                        last_mw = t
                        if sum(1 for o in menu["watch"] if still_there(o)) <= len(menu["watch"]) // 5:
                            menu["gone"] = t; self.sh.pre_block = True
                            out("(le menu a disparu : clics refuses en attendant la chambre, %d s au plus)" % PRE_MAX)
                    if menu["gone"] and self.sh.pre_block == True and t - menu["gone"] > PRE_MAX and not st.get("after_win"):
                        self.sh.pre_block = False
                        out("(pas de chambre %d s apres le menu (Extras ?) : clics de nouveau autorises)" % PRE_MAX)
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
                        kind_s, t0s, durs, near = self.scan_q.get()
                        if kind_s == "plush":
                            if not st.get("plush") and near and all(still_there(o) for o in near[:1]):
                                a_ = near[0]["addr"]
                                st["plush"] = {"t0": t}
                                self.sh.pre_block = False
                                out("Mini-jeu de Plushtrap.")
                                threading.Thread(target=plush_watch, daemon=True).start()
                            continue
                        if kind_s == "screen":
                            alive_ = [o for o in near if still_there(o)]
                            if alive_:
                                st["menu_objs"] = alive_
                                txt = sorted({(o["w"], o["h"]) for o in alive_ if 8 <= o["h"] <= 60 and o["w"] >= 30})
                                if txt != st.get("last_screen"):
                                    st["last_screen"] = txt
                                    desc = []
                                    for o in alive_:
                                        if (o["w"], o["h"]) in txt:
                                            p_ = live(o)
                                            if p_ and "%dx%d@%d,%d" % (p_[2], p_[3], p_[0], p_[1]) not in desc:
                                                desc.append("%dx%d@%d,%d" % (p_[2], p_[3], p_[0], p_[1]))
                                    out("(diag) nouvel ecran, %d textes : %s" % (len(desc), " | ".join(desc[:30])))
                            continue
                        if kind_s == "menu":
                            if near and (not menu["gone"] or t0s > menu["gone"]) and all(still_there(o) for o in near[:5]):
                                if not menu["watch"] or menu["gone"]:
                                    if self.sh.pre_block:
                                        out("(menu reconnu : clics autorises)")
                                menu["watch"] = near; menu["gone"] = 0.0; self.sh.pre_block = False; st["after_win"] = False
                                st["menu_objs"] = near
                                szs = {(o["w"], o["h"]) for o in near}
                                st["extras_on"] = all(z in szs for z in EXTRAS_SIG)
                                st["cheat_objs"] = [o for o in near if (o["w"], o["h"]) in CHEAT_TXT]
                                if not st["extras_on"]:
                                    st["extras_sel"] = None
                                st["last_screen"] = None
                            continue
                        if res is None:
                            res = ("complete", near, durs)
                    if res is not None:
                        kind, objs, dur = res
                        if not all(still_there(o) for o in objs if (o["w"], o["h"]) in NIGHT_SIZES):
                            continue
                        save_before = read_save(save); save_before["_mt"] = mtime()
                        night = max(1, min(save_before.get("night", 1), NIGHTS))
                        ln = st.pop("launch", None)
                        if isinstance(ln, int):
                            night = ln                  # 6TH NIGHT -> 6, NIGHTMARE (extras) -> 7
                        elif ln == "new":
                            night = 1
                        st["extras_on"] = False; st["cheat_objs"] = []
                        setup_night(objs); st["night"] = True; night_t = t; last_check = t
                        hours_sent = set()
                        if st.get("plush_bonus") and t - st["plush_bonus"] < 180 and 2 <= night <= 5:
                            night_t = t - 2 * seconds_per_hour(night)     # Plushtrap gagne : la nuit commence a 2 AM
                            out("(Plushtrap gagne : la nuit %s commence a 2 AM)" % night)
                        st["plush_bonus"] = None; st["plush"] = None
                        menu["watch"] = []; menu["gone"] = 0.0; self.sh.pre_block = False; st["after_win"] = False
                        ad = [o["addr"] for o in markers]
                        hot = (min(ad) - HOT_MARGIN, max(ad) + HOT_MARGIN); st["hot"] = hot
                        known = save_known(ad[0], known)
                        out("Debut de nuit (nuit %s d'apres la sauvegarde). [recherche %s : %.2f s]" % (night, kind, dur))
                        if DIAG:
                            out("(diag) sauvegarde au debut de nuit : %s" % {k_: v for k_, v in save_before.items() if k_ != "_mt"})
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
        self.location_names = {night_location_id(n): "FNAF 4: Night %d Complete" % n for n in range(1, NIGHTS + 1)}
        self.location_names.update({EXTRA_IDS[k]: v[1] for k, v in EXTRA.items()})
        self.location_names.update({hour_location_id(n, h): "FNAF 4: Night %d - %d AM" % (n, h)
                                    for n in range(1, NIGHTS + 1) for h in range(1, 6)})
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
        lines = ["Archipelago FNAF 4 - client %s - %s" % (CLIENT_VERSION, ts()),
                 "Serveur : %s   Slot : %s   %s" % (self.server, self.slot, "CONNECTE" if self.connected else "deconnecte"),
                 "Jeu : %s" % self.sh.game_state, "", "Capacites :"]
        for key in ORDER:
            lines.append("  %-16s %s" % (KEY_NAMES[key], "DEBLOQUEE" if key in self.sh.unlocked else "verrouillee"))
        lines += ["", "Nuits (derniere nuit a gagner : %s) :" % last]
        for n in range(1, NIGHTS + 1):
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
                out("ATTENTION : FNAF 4 n'est pas active dans ce slot.")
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
        js = [k for k in EXTRA if k not in ("honk", "plushtrap_win")
              and (EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing)]
        bonus = [k for k in EXTRA if k in ("honk", "plushtrap_win")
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
                    if last <= n <= NIGHTS and not self.goal_sent:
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
                                              "cause": "%s n'a pas survecu a la nuit %s de FNAF 4." % (self.slot, ev[1])}})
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
    # 0.4.0 : lance par la fenetre Archipelago (bouton "FNAF 4 Client") -> pas de questions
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
        out("MOTEUR du client FNAF 4 (lance par la fenetre Archipelago). Laisse cette fenetre ouverte (reduite).")
    out("=" * 60)
    out("Client FNAF 4 %s demarre. Tout est verrouille tant que rien n'est recu." % CLIENT_VERSION)
    try:
        asyncio.run(connect_loop(shared, server, slot, password))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
