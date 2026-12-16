# -*- coding: utf-8 -*-
"""
fnaf_ap_client.py - client Archipelago pour Five Nights at Freddy's 1 (version 0.4.7).
0.4.7 : reconnait les exe modifies / renommes (titre de fenetre) ; Honk : teste tous les objets 8x8.

Ce que fait le client :
  - se connecte au serveur Archipelago (adresse, nom du slot, mot de passe) ;
  - VERROUILLE dans le jeu chaque capacite pas encore recue (portes, lumieres, moniteur) ;
  - detecte les nuits gagnees (ecran 6 AM) et envoie les checks tout seul ;
  - applique les traps Door Jam, Blackout et Static Burst (blocage temporaire), Power Drain (tout bloque 10 s) ;
    Battery Pack = bouclier qui annule le prochain piege ;
  - checks horaires (1 AM a 5 AM) si l'option hour_checks est active ;
  - checks de jumpscare (Bonnie, Chica, Foxy, Freddy, Freddy coupure de courant), Golden Freddy (1987)
    et Honk (nez de Freddy), si ces options sont actives dans ton YAML ;
  - DeathLink : envoie ta mort aux autres joueurs ; une mort recue pendant une nuit FERME le jeu
    (comme une mort : la nuit est a refaire). Recue hors d'une nuit, elle est ignoree.
  - la Custom Night (nuit 7) ne compte jamais comme une nuit de l'histoire.

Lancement (invite de commandes EN ADMINISTRATEUR, dans le dossier du client) :
    py fnaf_ap_client.py
Test sans serveur (les 5 capacites restent bloquees) :
    py fnaf_ap_client.py --hors-ligne
Test sans serveur, tout debloque (pour mourir et verifier les jumpscares) :
    py fnaf_ap_client.py --hors-ligne --tout-debloque
  Bips : par defaut seulement capacite recue, nuit gagnee et Battery Pack (--tous-les-bips : tous).
  La triche C + D + '+' (qui passe la nuit) est bloquee ; --triche pour l'autoriser en test.
Le client demande l'adresse du serveur, le nom du slot et le mot de passe, puis les garde
dans fnaf_ap_config.txt pour la fois suivante. Le jeu peut etre lance avant ou apres.

Fichiers necessaires dans le meme dossier : fnaf_scanner.py, fnaf_move_test.py, fnaf1_lock.py,
fnaf_night_watch.py. Paquets : numpy, websockets.
Journal : fnaf_ap_log.txt     Etat lisible a tout moment : fnaf_ap_status.txt
"""
import asyncio, ctypes, json, os, queue, struct, sys, threading, time, uuid
from collections import Counter, deque
from datetime import datetime

GAME = "Five Nights at Freddy's"
CLIENT_VERSION = "0.4.7"
WORLD_VERSION = "0.2.1"      # version de l'APWorld dont les numeros sont recopies ici
COMPATIBLE_WORLDS = ("0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "0.10")
AP_VERSION = {"major": 0, "minor": 6, "build": 8, "class": "Version"}
LOG = "fnaf_ap_log.txt"
STATUS = "fnaf_ap_status.txt"
CONFIG = "fnaf_ap_config.txt"
PROGRESS = "fnaf_ap_progress.json"

# --- identifiants : copies EXACTES de data.py de l'APWorld 0.1.0 (ne jamais les changer) ---
BASE_ID = 7_460_000
FNAF1_INDEX = 1
ABILITY_IDS = {           # id -> (cle de verrou, nom)
    BASE_ID + 100 * FNAF1_INDEX + 1: ("DG", "Porte gauche"),
    BASE_ID + 100 * FNAF1_INDEX + 2: ("DD", "Porte droite"),
    BASE_ID + 100 * FNAF1_INDEX + 3: ("LG", "Lumiere gauche"),
    BASE_ID + 100 * FNAF1_INDEX + 4: ("LD", "Lumiere droite"),
    BASE_ID + 100 * FNAF1_INDEX + 5: ("MON", "Moniteur"),
}
ID_BATTERY, ID_CUPCAKE = BASE_ID + 1, BASE_ID + 2
ID_POWER_DRAIN, ID_DOOR_JAM, ID_BLACKOUT, ID_STATIC = BASE_ID + 11, BASE_ID + 12, BASE_ID + 13, BASE_ID + 14


def night_location_id(night):
    """Check 'FNAF 1: Night N Complete' (heure 0)."""
    return BASE_ID + FNAF1_INDEX * 1000 + night * 10


# checks supplementaires (APWorld 0.2.0) : base + 1000 + 900 + decalage
EXTRA_IDS = {"bonnie": BASE_ID + 1900 + 1, "chica": BASE_ID + 1900 + 2, "foxy": BASE_ID + 1900 + 3,
             "freddy": BASE_ID + 1900 + 4, "freddy_power": BASE_ID + 1900 + 5, "golden": BASE_ID + 1900 + 6,
             "honk": BASE_ID + 1900 + 11}
EXTRA_LABELS = {"bonnie": "Jumpscare de Bonnie", "chica": "Jumpscare de Chica", "foxy": "Jumpscare de Foxy",
                "freddy": "Jumpscare de Freddy", "freddy_power": "Jumpscare de Freddy (coupure de courant)",
                "golden": "Golden Freddy (1987)", "honk": "Honk (nez de Freddy)"}
EXTRA_APNAMES = {"bonnie": "FNAF 1: Jumpscared by Bonnie", "chica": "FNAF 1: Jumpscared by Chica",
                 "foxy": "FNAF 1: Jumpscared by Foxy", "freddy": "FNAF 1: Jumpscared by Freddy",
                 "freddy_power": "FNAF 1: Jumpscared by Freddy (Power Outage)",
                 "golden": "FNAF 1: Golden Freddy (1987)", "honk": "FNAF 1: Honk Freddy's Nose"}
# numero d'image affiche a la place du bureau (40 en nuit normale), mesure le 7/12 :
JUMPSCARE_RANGES = {"bonnie": (291, 303), "chica": (228, 239), "foxy": (363, 380)}
FREDDY_HOLD = {454: "freddy", 304: "freddy_power"}   # derniere image, tenue jusqu'a la fin
HOLD_ALSO = {304: (304, 305)}   # coupure de courant : le visage de Freddy clignote entre 304 et 305 (0.4.2)
ANCHOR_SIZES = ((137, 196), (138, 196))               # l'image du bureau est a (cet objet) - 72 octets
ANCHOR_OFFSET = -72
NOSE = (8, 8)                                          # zone du nez de Freddy sur l'affiche
NOSE_TOL = 8
DIAG_NOSE = False                                      # 0.4.7 : journal des clics pour regler le nez
CUSTOM_PORTRAIT = (200, 200)                           # 4 portraits de l'ecran de la Custom Night
GOLDEN_WINDOW = 15.0                                   # jeu ferme moins de 15 s apres cet ecran = 1987
CUSTOM_TO_NIGHT = 30.0       # une nuit qui commence moins de 30 s apres l'ecran de la Custom Night = nuit 7
CUSTOM_NIGHT = 7
# heure atteinte (secondes depuis le debut de la nuit) : 12 AM dure 90 s, les suivantes 89 s (PC).
# +2 s de marge : le check n'est jamais envoye AVANT que l'heure s'affiche. Victoire = toutes les heures.
HOUR_AT = {h: 90 + 89 * (h - 1) + 2 for h in range(1, 6)}
POWER_DRAIN_SECONDS = 10
TEST_DL_AFTER = 100         # --test-deathlink : secondes apres le debut de la nuit


def hour_location_id(night, hour):
    """Check 'FNAF 1: Night N - H AM'."""
    return night_location_id(night) + hour


def classify_jumpscare(samples):
    """samples : [(t, valeur)] des 1,5 dernieres secondes. Bonnie / Chica / Foxy si au moins 6 images
    DIFFERENTES de leur plage sont passees (une image isolee, ex. Chica a la fenetre, ne suffit pas)."""
    for key, (lo, hi) in JUMPSCARE_RANGES.items():
        if len({v for _t, v in samples if v is not None and lo <= v <= hi}) >= 6:
            return key
    return None


def held_freddy(samples):
    """samples : [(t, valeur)] des 2 dernieres secondes avant la fin de la nuit."""
    vals = [v for _t, v in samples if v is not None]
    if len(vals) < 20:
        return None
    for v, key in FREDDY_HOLD.items():
        if sum(1 for x in vals if x in HOLD_ALSO.get(v, (v,))) >= 0.8 * len(vals):
            return key
    return None


KEY_NAMES = {"DG": "Porte gauche", "DD": "Porte droite", "LG": "Lumiere gauche",
             "LD": "Lumiere droite", "MON": "Moniteur"}
EMOJI = {'DG': '🚪', 'DD': '🚪', 'LG': '💡', 'LD': '💡', 'MON': '📺'}
ORDER = ["DG", "DD", "LG", "LD", "MON"]
TRAP_SECONDS = {ID_DOOR_JAM: 20, ID_BLACKOUT: 20, ID_STATIC: 15}

# --- reglages mesures sur le jeu (voir RECAP) ---
SHIFT = 5000
SIX_AM = (158, 118)           # objet de l'ecran 6 AM (x4)
DEATH = (30, 38)              # objet de l'ecran apres une mort (x2)
NIGHT6_WRITE = (1.5, 8.0)     # la nuit 6 re-ecrit la sauvegarde 2,5 a 6,1 s apres son debut
END_WATCH = 12.0              # secondes d'observation apres la fin d'une nuit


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


# ============================================================================
# Etat partage entre le jeu et le serveur
# ============================================================================
class Shared:
    def __init__(self):
        self.lock = threading.Lock()
        self.unlocked = set()        # cles de capacites recues
        self.trap_until = {}         # cle -> heure de fin du blocage temporaire
        self.events = queue.Queue()  # jeu -> serveur : ("win", n) / ("death",)
        self.game_state = "jeu non lance"
        self.kill_request = 0.0      # DeathLink recu : heure de la demande (0 = rien)

    def locked(self, key, now=None):
        now = now or time.time()
        with self.lock:
            return key not in self.unlocked or self.trap_until.get(key, 0) > now


HOT_EVERY = 0.08     # recherche rapide : toutes les 0,08 s (une recherche prend 0,04-0,05 s, mesure)
FULL_EVERY = 2.5     # recherche complete : toutes les 2,5 s
HOT_MARGIN = 24 * 1024 * 1024
LIKELY_LO, LIKELY_HI = 0x4B000000, 0x4F000000


def hot_ranges(be, addrs, margin=None):
    """Parties de la memoire du jeu entre min(addrs) - marge et max(addrs) + marge."""
    m = HOT_MARGIN if margin is None else margin
    lo, hi = min(addrs) - m, max(addrs) + m
    res = []
    for base, size in be.regions():
        a, b = max(base, lo), min(base + size, hi)
        if a < b:
            res.append((a, b - a))
    return res


class HotBackend:
    """Ne lit que la fenetre [lo, hi[ de la memoire, recalculee a CHAQUE recherche
    (le jeu reserve de la memoire neuve pour chaque nuit)."""
    def __init__(self, be, window):
        self.be, self.window = be, window

    def regions(self):
        return hot_ranges(self.be, self.window, margin=0)

    def read(self, a, n):
        return self.be.read(a, n)


# ============================================================================
# Cote jeu (Windows) : verrous + detection des nuits
# ============================================================================
class GameLink(threading.Thread):
    def __init__(self, shared):
        super().__init__(daemon=True)
        self.sh = shared

    def run(self):
        while True:
            try:
                self.session()
            except Exception as e:
                out("Erreur cote jeu : %r (nouvel essai dans 3 s)" % (e,))
            time.sleep(3)

    def session(self):
        from fnaf_scanner import WindowsBackend
        from fnaf_move_test import scan_objects
        from fnaf1_lock import classify
        from fnaf_night_watch import text
        try:
            be = WindowsBackend("FiveNightsatFreddys.exe")
        except RuntimeError:
            self.sh.game_state = "jeu non lance"
            return
        k = be.k
        hp = k.OpenProcess(0x0439, False, be.pid)   # + droit de fermer le jeu (DeathLink)
        if not hp:
            hp = k.OpenProcess(0x0438, False, be.pid)
            if hp:
                out("Le client ne pourra pas fermer le jeu : un DeathLink recu sera ignore.")
        if not hp:
            out("Impossible d'ecrire dans le jeu : lance l'invite de commandes EN ADMINISTRATEUR.")
            time.sleep(10)
            return
        for fn in (k.WriteProcessMemory, k.ReadProcessMemory):
            fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                           ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
            fn.restype = ctypes.c_int
        k.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        k.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]

        def alive():
            c = ctypes.c_ulong(0)
            return bool(k.GetExitCodeProcess(hp, ctypes.byref(c))) and c.value == 259

        def rd(a):
            b = ctypes.create_string_buffer(4); g = ctypes.c_size_t(0)
            if not k.ReadProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)) or g.value != 4:
                return None
            return struct.unpack("<i", b.raw)[0]

        def wr(a, v):
            b = ctypes.create_string_buffer(struct.pack("<i", v), 4); g = ctypes.c_size_t(0)
            return bool(k.WriteProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)))

        save_dir = os.path.join(os.environ.get("APPDATA", ""), "MMFApplications")
        save = os.path.join(save_dir, "freddy")

        def save_mtime():
            try:
                return os.path.getmtime(save)
            except OSError:
                return None

        def save_level():
            try:
                with open(save, "rb") as f:
                    for line in text(f.read()).splitlines():
                        if line.strip().lower().startswith("level="):
                            return int(line.split("=", 1)[1])
            except (OSError, ValueError):
                pass
            return None

        out("Jeu detecte (processus %d)." % be.pid)
        self.sh.game_state = "menu"
        zones, forced, written = {}, {}, {}
        in_night = False; night = None; night_start = 0.0; mt_start = None
        last_scan = 0.0; last_check = 0.0; end_t = None; last_end_scan = 0.0
        # zone memoire surveillee en priorite : au depart, la plage ou les boutons ont TOUJOURS ete trouves
        # (0x4B.. a 0x4E.. dans 9 sessions mesurees), ensuite +/- 8 Mo autour des boutons de la nuit precedente
        hot = [LIKELY_LO, LIKELY_HI]; last_hot = 0.0     # fenetre surveillee (adresses), pas une liste figee
        stats = {"rapide": (0, 0.0), "complete": (0, 0.0)}
        full_res = {"z": None, "dur": 0.0, "busy": False, "objs": None, "custom": 0.0}
        ex = {"anchor": None, "nose": None, "js_sent": False, "pending": None, "last_custom": 0.0,
              "mouse": False, "hours": 0, "killed": False, "xbusy": False, "xlast": 0.0}
        frames = deque(maxlen=1500)          # (t, numero d'image du bureau), 15 s a 100 mesures/s
        try:
            u32 = ctypes.WinDLL("user32")
            u32.GetAsyncKeyState.argtypes = [ctypes.c_int]

            class _PT(ctypes.Structure):
                _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        except Exception:
            u32 = None

        def is_custom_screen(objs):
            n = 0
            for o in objs:
                if (o["w"], o["h"]) == CUSTOM_PORTRAIT:
                    T = rd(o["ft"])
                    if T is not None and 150 <= T <= 230:
                        n += 1
            return n >= 4

        def set_extras(objs):
            fan = [o for o in objs if (o["w"], o["h"]) in ANCHOR_SIZES]
            ex["anchor"] = (min(o["addr"] for o in fan) + ANCHOR_OFFSET) if fan else None
            nose = [o for o in objs if (o["w"], o["h"]) == NOSE]
            ex["nose"] = nose or None

        def new_night_extras(objs):
            set_extras(objs); frames.clear(); ex["js_sent"] = False; ex["pending"] = None; ex["hours"] = 0

        def send_hours(upto):
            while ex["hours"] < upto:
                ex["hours"] += 1
                if night is not None and 1 <= night <= 6:
                    self.sh.events.put(("hour", night, ex["hours"]))

        def won():
            if night == CUSTOM_NIGHT:
                out("Custom Night gagnee (ce n'est pas une nuit de l'histoire : aucun check).")
                beep(2000, 100, 3, keep=True)
                return
            out("VICTOIRE : nuit %s gagnee !" % night)
            beep(2000, 100, 3, keep=True)
            send_hours(5)
            self.sh.events.put(("win", night))

        def died(why):
            out("Mort pendant la nuit %s (%s)." % (night, why))
            self.sh.events.put(("death", night))

        said = set()

        def extra_event(key, why):
            # un seul message par check et par lancement (cliquer 20 fois sur le nez n'ecrit plus 20 lignes)
            if key not in said:
                said.add(key)
                out("%s (%s)." % (EXTRA_LABELS[key], why))
                beep(2200, 70, 2)
            self.sh.events.put(("extra", key))

        def full_scan():
            try:
                t0 = time.time()
                objs = scan_objects(be)
                if is_custom_screen(objs):
                    full_res["custom"] = time.time()
                z = classify(objs, rd)
                if len(z) == 5:
                    full_res["dur"] = time.time() - t0
                    full_res["objs"] = objs
                    full_res["z"] = z
            except Exception:
                pass
            finally:
                full_res["busy"] = False

        def extras_scan():
            # le nez / l'image du bureau peuvent etre hors de la zone de la recherche rapide : recherche complete
            try:
                objs = scan_objects(be)
                if ex["nose"] is None:
                    nose = [o for o in objs if (o["w"], o["h"]) == NOSE]
                    if nose:
                        ex["nose"] = nose
                        out("(nez de Freddy repere : %d objet(s) 8x8)" % len(nose))
                if ex["anchor"] is None:
                    fan = [o for o in objs if (o["w"], o["h"]) in ANCHOR_SIZES]
                    if fan:
                        ex["anchor"] = min(o["addr"] for o in fan) + ANCHOR_OFFSET
            except Exception:
                pass
            finally:
                ex["xbusy"] = False

        def game_point(px, py):
            # position du curseur -> coordonnees du jeu (1280x720), d'apres la fenetre du jeu au premier plan
            try:
                hw = u32.GetForegroundWindow()
                pid = ctypes.c_ulong(0)
                u32.GetWindowThreadProcessId(ctypes.c_void_p(hw), ctypes.byref(pid))
                if pid.value != be.pid:
                    return None
                class _RC(ctypes.Structure):
                    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]
                rc = _RC(); u32.GetClientRect(ctypes.c_void_p(hw), ctypes.byref(rc))
                o = _PT(); u32.ClientToScreen(ctypes.c_void_p(hw), ctypes.byref(o))
                w, h = max(rc.r, 1), max(rc.b, 1)
                sc = min(w / 1280.0, h / 720.0)           # bandes noires eventuelles
                ox, oy = o.x + (w - 1280 * sc) / 2, o.y + (h - 720 * sc) / 2
                return (px - ox) / sc, (py - oy) / sc
            except Exception:
                sw, sh_ = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
                return px * 1280 / max(sw, 1), py * 720 / max(sh_, 1)

        def still_there(o):
            return rd(o["addr"] + 16) == o["w"] and rd(o["addr"] + 20) == o["h"]

        def release(key):
            f = forced.pop(key, None)
            if f and all(still_there(o) for o in zones.get(key, [])):
                for a, v in f.items():
                    wr(a, v)
            for a in (f or {}):
                written.pop(a, None)

        def grab(key):
            f = {}
            for o in zones[key]:
                for a in (o["fx"], o["fl"], o["fr"]):
                    v = rd(a)
                    if v is not None:
                        f[a] = v
            forced[key] = f

        while alive():
            time.sleep(0.01)
            t = time.time()
            if self.sh.kill_request:
                req = self.sh.kill_request; self.sh.kill_request = 0.0
                if in_night and t - req < 5:
                    out("DeathLink : fermeture du jeu (la nuit %s est perdue, comme une mort)." % night)
                    beep(300, 600)
                    ex["killed"] = True
                    k.TerminateProcess(hp, 0)
                    time.sleep(1)
                    continue
                out("DeathLink ignore : tu n'es pas en pleine nuit.")
            if not in_night and end_t is None and not full_res["busy"] and t - last_scan > FULL_EVERY:
                last_scan = t; full_res["busy"] = True
                threading.Thread(target=full_scan, daemon=True).start()
            if in_night:
                full_res["z"] = None   # un resultat arrive en retard ne sert plus
                # 1) objets toujours la ?
                if t - last_check > 0.2:
                    last_check = t
                    if not all(still_there(o) for z in zones.values() for o in z):
                        # le jeu recree parfois ses boutons AILLEURS en pleine nuit : on les cherche tout de suite
                        objs2 = scan_objects(HotBackend(be, hot))
                        z2 = classify(objs2, rd)
                        if len(z2) == 5:
                            zones = z2; forced = {}; written = {}; set_extras(objs2)
                            ad = [o["addr"] for zz in z2.values() for o in zz]
                            hot = [min(ad) - HOT_MARGIN, max(ad) + HOT_MARGIN]
                            out("Le jeu a deplace ses boutons en pleine nuit : verrous remis.")
                            continue
                        in_night = False; zones = {}; forced = {}; written = {}
                        end_t = t; last_end_scan = 0.0
                        self.sh.game_state = "fin de nuit %s" % night
                        recent = [(tt, v) for tt, v in frames if t - tt <= 2.0]
                        ex["pending"] = None if ex["js_sent"] else held_freddy(recent)
                        seen = sorted({v for tt, v in frames if t - tt <= 12 and v not in (None, 0, 40)})
                        if seen:
                            out("(images du bureau avant la fin de nuit : %s)" % seen[:40])
                        continue
                # 1 bis) jumpscare de Bonnie / Chica / Foxy (image du bureau), honk
                if ex["anchor"] is not None:
                    frames.append((t, rd(ex["anchor"])))
                    ex["n"] = ex.get("n", 0) + 1
                    if not ex["js_sent"] and ex["n"] % 10 == 0:
                        key = classify_jumpscare([(tt, v) for tt, v in frames if t - tt <= 1.5])
                        if key:
                            ex["js_sent"] = True
                            extra_event(key, "images %d a %d" % JUMPSCARE_RANGES[key])
                if (ex["nose"] is None or ex["anchor"] is None) and not ex["xbusy"] and t - ex["xlast"] > 3:
                    ex["xbusy"] = True; ex["xlast"] = t
                    threading.Thread(target=extras_scan, daemon=True).start()
                if u32 is not None and ex["nose"] is None and DIAG_NOSE and not ex.get("nose_warned") \
                        and u32.GetAsyncKeyState(0x01) & 0x8000:
                    ex["nose_warned"] = True
                    out("(clic, mais le nez de Freddy n'est pas encore repere en memoire)")
                if u32 is not None and ex["nose"] is not None:
                    md = bool(u32.GetAsyncKeyState(0x01) & 0x8000)
                    if md and not ex["mouse"]:
                        p = _PT(); u32.GetCursorPos(ctypes.byref(p))
                        gp = game_point(p.x, p.y)
                        gx, gy = gp if gp else (-999, -999)
                        # plusieurs objets 8x8 possibles (versions modifiees, ex. sous-titres) : on les teste tous
                        for n in ex["nose"]:
                            L, T = rd(n["fl"]), rd(n["ft"])
                            if (L, T) == (0, 0):      # objets 8x8 inactifs (coin de l'ecran) : jamais le nez
                                continue
                            if L is not None and T is not None and \
                                    L - NOSE_TOL <= gx <= L + n["w"] + NOSE_TOL and T - NOSE_TOL <= gy <= T + n["h"] + NOSE_TOL:
                                extra_event("honk", "clic sur le nez")
                                break
                        else:
                            if gp and DIAG_NOSE:
                                out("(clic a %d,%d ; nez a %s)" % (gx, gy, [(rd(n["fl"]), rd(n["ft"])) for n in ex["nose"]]))
                    ex["mouse"] = md
                # 1 ter) checks horaires (au temps ecoule ; la victoire envoie de toute facon toutes les heures)
                el = t - night_start
                if ex["hours"] < 5 and el >= HOUR_AT[ex["hours"] + 1]:
                    send_hours(ex["hours"] + 1)
                # 2) nuit 6 ? (sauvegarde re-ecrite peu apres le debut)
                if night is not None and night not in (6, CUSTOM_NIGHT) and NIGHT6_WRITE[0] <= t - night_start <= NIGHT6_WRITE[1]:
                    if save_mtime() != mt_start:
                        night = 6; mt_start = save_mtime()
                        out("C'est la nuit 6.")
                        self.sh.game_state = "nuit 6"
                # 3) verrous voulus
                for key in ORDER:
                    want = self.sh.locked(key, t)
                    if want and key not in forced and key in zones:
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
                # ecran apres la nuit : 6 AM (victoire) ou Game Over (mort) ?
                # les boutons sont-ils revenus (nuit qui continue, ou nuit suivante) ?
                if t - last_hot > HOT_EVERY:
                    last_hot = t
                    objs = scan_objects(HotBackend(be, hot))
                    six = sum(1 for o in objs if (o["w"], o["h"]) == SIX_AM)
                    z2 = classify(objs, rd) if six < 4 else {}
                    if six >= 4:
                        won()
                        end_t = None; self.sh.game_state = "menu"; last_scan = t; ex["pending"] = None
                        continue
                    if len(z2) == 5:
                        zones = z2; forced = {}; written = {}; in_night = True; end_t = None
                        set_extras(objs); ex["pending"] = None
                        ad = [o["addr"] for zz in z2.values() for o in zz]
                        hot = [min(ad) - HOT_MARGIN, max(ad) + HOT_MARGIN]
                        last_check = t
                        out("Boutons retrouves : la nuit %s continue, verrous remis." % night)
                        self.sh.game_state = "nuit %s" % night
                        continue
                if t - end_t > END_WATCH:
                    if ex["js_sent"] or ex["pending"]:
                        # un jumpscare a ete vu : c'est une mort, meme si l'ecran Game Over n'a pas ete reconnu
                        died("jumpscare vu juste avant")
                    else:
                        out("Nuit %s terminee sans victoire detectee (retour au menu ?)." % night)
                    if ex["pending"]:
                        extra_event(ex["pending"], "derniere image %s" % {v: k for k, v in FREDDY_HOLD.items()}[ex["pending"]])
                        ex["pending"] = None
                    end_t = None; self.sh.game_state = "menu"
                elif t - last_end_scan > 0.7:
                    last_end_scan = t
                    sizes = Counter((o["w"], o["h"]) for o in scan_objects(be)
                                    if not (rd(o["fl"]) == 0 and rd(o["ft"]) == 0))
                    if sizes[SIX_AM] >= 4:
                        won()
                        end_t = None; self.sh.game_state = "menu"; ex["pending"] = None
                        last_scan = t   # laisse passer l'ecran 6 AM
                    elif sizes and set(sizes) == {DEATH}:
                        died("ecran Game Over")
                        if ex["pending"]:
                            extra_event(ex["pending"], "derniere image %s" % {v: k for k, v in FREDDY_HOLD.items()}[ex["pending"]])
                            ex["pending"] = None
                        end_t = None; self.sh.game_state = "menu"
            elif (hot and t - last_hot > HOT_EVERY) or (full_res["z"] is not None):
                # la recherche complete tourne dans un fil a part : la recherche rapide ne s'arrete jamais
                if full_res["z"] is not None:
                    kind, z, dur, objs = "complete", full_res["z"], full_res["dur"], full_res["objs"]
                    full_res["z"] = None
                else:
                    kind = "rapide"; last_hot = t; t0 = time.time()
                    objs = scan_objects(HotBackend(be, hot))
                    z = classify(objs, rd)
                    dur = time.time() - t0
                    if is_custom_screen(objs):
                        ex["last_custom"] = t
                if full_res["custom"] > ex["last_custom"]:
                    ex["last_custom"] = full_res["custom"]
                stats[kind] = (stats[kind][0] + 1, max(stats[kind][1], dur))
                if len(z) == 5:
                    out("(trouve par la recherche %s, qui a pris %.2f s ; plus longues : rapide %.2f s, complete %.2f s)"
                        % (kind, dur, stats["rapide"][1], stats["complete"][1]))
                    ad = [o["addr"] for zz in z.values() for o in zz]
                    hot = [min(ad) - HOT_MARGIN, max(ad) + HOT_MARGIN]
                    zones = z; in_night = True; night_start = time.time(); last_check = night_start
                    new_night_extras(objs)
                    night = save_level(); mt_start = save_mtime()
                    if full_res["custom"] > ex["last_custom"]:
                        ex["last_custom"] = full_res["custom"]
                    if time.time() - ex["last_custom"] < CUSTOM_TO_NIGHT:
                        night = CUSTOM_NIGHT
                        out("Debut de la Custom Night (nuit 7 : pas de check de nuit, jumpscares et DeathLink comptent).")
                    else:
                        out("Debut de nuit (nuit %s d'apres la sauvegarde ; la nuit 6 est reconnue apres quelques secondes)."
                            % night)
                    self.sh.game_state = "nuit %s" % night
                    beep(1500)
        self.sh.game_state = "jeu non lance"
        if full_res["custom"] > ex["last_custom"]:
            ex["last_custom"] = full_res["custom"]
        if not ex["killed"] and time.time() - ex["last_custom"] < GOLDEN_WINDOW:
            extra_event("golden", "le jeu s'est ferme %.0f s apres l'ecran de la Custom Night" % (time.time() - ex["last_custom"]))
        out("Le jeu est ferme.")


# ============================================================================
# Cote serveur Archipelago
# ============================================================================
class APClient:
    def __init__(self, shared, server, slot, password, transport=None):
        self.sh = shared
        self.server, self.slot, self.password = server, slot, password
        self.transport = transport          # pour les tests : objet avec send(str) / recv() -> str
        self.slot_data = {}
        self.checked = set()
        self.missing = set()
        self.items = []                     # tous les items recus, dans l'ordre du serveur
        self.player_names = {}
        self.game_items = {}; self.game_locs = {}; self.slot_games = {}      # noms par jeu (DataPackage)
        self._dup_said = set()
        self.item_names = {iid: "FNAF 1: " + {"DG": "Left Door", "DD": "Right Door", "LG": "Left Light",
                                              "LD": "Right Light", "MON": "Camera Monitor"}[k]
                           for iid, (k, _n) in ABILITY_IDS.items()}
        self.item_names.update({ID_BATTERY: "Battery Pack", ID_CUPCAKE: "Mr. Cupcake", ID_POWER_DRAIN: "Power Drain",
                                ID_DOOR_JAM: "Door Jam", ID_BLACKOUT: "Blackout", ID_STATIC: "Static Burst"})
        self.location_names = {night_location_id(n): "FNAF 1: Night %d Complete" % n for n in range(1, 7)}
        self.location_names.update({hour_location_id(n, h): "FNAF 1: Night %d - %d AM" % (n, h)
                                    for n in range(1, 7) for h in range(1, 6)})
        self.location_names.update({EXTRA_IDS[k]: v for k, v in EXTRA_APNAMES.items()})
        self.seed = ""
        self.team = 0
        self.slot_id = None
        self.connected = False
        self.goal_sent = False
        self.progress = {}

    # ---------------------------------------------------------------- outils
    async def send(self, *msgs):
        await self.transport.send(json.dumps(list(msgs)))

    def load_progress(self):
        try:
            with open(PROGRESS, "r", encoding="utf-8") as f:
                self.progress = json.load(f)
        except (OSError, ValueError):
            self.progress = {}

    def progress_key(self):
        return "%s|%s" % (self.seed, self.slot)

    def shields(self):
        return self.progress.get(self.progress_key() + "|bouclier", 0)

    def set_shields(self, n):
        self.progress[self.progress_key() + "|bouclier"] = n
        self.save_progress()

    def save_progress(self):
        try:
            with open(PROGRESS, "w", encoding="utf-8") as f:
                json.dump(self.progress, f)
        except OSError:
            pass

    def traps_applied(self):
        return self.progress.get(self.progress_key(), 0)

    def set_traps_applied(self, n):
        self.progress[self.progress_key()] = n
        self.save_progress()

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
        last = (self.slot_data.get("last_night") or {}).get("FNAF 1", 5)
        nights = [n for n in range(1, 7) if night_location_id(n) in self.checked or night_location_id(n) in self.missing]
        ex = [k for k in EXTRA_IDS if EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing]
        js = [k for k in ex if k not in ("honk", "golden")]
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
        for k in ex:
            if k not in js:
                out("   %s  %s" % (mark(EXTRA_IDS[k]), EXTRA_LABELS[k]))
        out("=" * 34)

    def write_status(self):
        last = (self.slot_data.get("last_night") or {}).get("FNAF 1", "?")
        lines = ["Archipelago FNAF 1 - client %s - %s" % (CLIENT_VERSION, ts()),
                 "Serveur : %s   Slot : %s   %s" % (self.server, self.slot,
                                                     "CONNECTE" if self.connected else "deconnecte"),
                 "Jeu : %s" % self.sh.game_state, "", "Capacites :"]
        for key in ORDER:
            lines.append("  %-15s %s" % (KEY_NAMES[key], "DEBLOQUEE" if key in self.sh.unlocked else "verrouillee"))
        lines.append("")
        lines.append("Nuits (derniere nuit a gagner : %s) :" % last)
        for n in range(1, 7):
            lid = night_location_id(n)
            if lid in self.checked:
                lines.append("  Nuit %d : check envoye" % n)
            elif lid in self.missing:
                lines.append("  Nuit %d : a faire" % n)
        hours = [hour_location_id(n, h) for n in range(1, 7) for h in range(1, 6)]
        hours = [l for l in hours if l in self.checked or l in self.missing]
        if hours:
            lines.append("  Checks horaires : %d / %d envoyes" % (sum(1 for l in hours if l in self.checked), len(hours)))
        extra = [k for k in EXTRA_IDS if EXTRA_IDS[k] in self.checked or EXTRA_IDS[k] in self.missing]
        if extra:
            lines.append("")
            lines.append("Checks bonus :")
            for k in extra:
                lines.append("  %-42s %s" % (EXTRA_LABELS[k], "check envoye" if EXTRA_IDS[k] in self.checked else "a faire"))
        lines.append("")
        lines.append("Objectif : %s" % ("ATTEINT" if self.goal_sent else "pas encore"))
        try:
            with open(STATUS, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except OSError:
            pass

    # ----------------------------------------------------------- messages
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
                out("Le serveur ne connait pas le slot '%s'. Le plus souvent : ta salle archipelago.gg s'est mise en pause" % self.slot)
                out("et a redemarre sur un AUTRE PORT. Ouvre la page de la salle, lis '/connect archipelago.gg:XXXXX',")
                out("puis relance le client et tape n pour donner la nouvelle adresse.")
            elif "InvalidPassword" in errs:
                out("Mot de passe incorrect. Relance le client et tape n pour le corriger.")
            else:
                out("Verifie le nom du slot et le mot de passe (fichier %s)." % CONFIG)
            raise SystemExit(1)
        elif cmd == "Connected":
            self.connected = True
            self.team = msg.get("team", 0); self.slot_id = msg.get("slot")
            self.slot_data = msg.get("slot_data") or {}
            self.trap_mult = float(self.slot_data.get("trap_duration", 1.0) or 1.0)      # option trap_duration (0.10)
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
                out("ATTENTION : APWorld %s, client prevu pour %s. Les numeros peuvent differer." % (v, WORLD_VERSION))
            if self.slot_data.get("hour_checks"):
                out("Checks horaires actifs : 1 AM a 5 AM de chaque nuit.")
            if "FNAF 1" not in (self.slot_data.get("enabled_games") or ["FNAF 1"]):
                out("ATTENTION : FNAF 1 n'est pas active dans ce slot.")
            if self.slot_data.get("death_link"):
                await self.send({"cmd": "ConnectUpdate", "items_handling": 0b111, "tags": ["DeathLink"]})
                out("DeathLink actif : ta mort est envoyee aux autres ; la leur ferme ton jeu si tu es en pleine nuit.")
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
        done = self.traps_applied()
        unlocked = set()
        for i, it in enumerate(self.items):
            iid = it.get("item")
            if iid in ABILITY_IDS:
                unlocked.add(ABILITY_IDS[iid][0])
            elif i >= done:
                self.apply_consumable(iid)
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
            self.set_traps_applied(len(self.items))

    def apply_consumable(self, iid):
        now = time.time()
        if iid in TRAP_SECONDS or iid == ID_POWER_DRAIN:
            if self.goal_sent:
                out("PIEGE %s ignore : objectif deja atteint." % self.item_names.get(iid, iid))
                return
            if self.shields() > 0:
                self.set_shields(self.shields() - 1)
                out("PIEGE %s annule par un Battery Pack." % self.item_names.get(iid, iid))
                beep(1200, 80, 2)
                return
        if iid == ID_POWER_DRAIN:
            with self.sh.lock:
                for key in ORDER:
                    self.sh.trap_until[key] = max(self.sh.trap_until.get(key, 0), now) + POWER_DRAIN_SECONDS * getattr(self, "trap_mult", 1.0)
            out("PIEGE Power Drain : tout est bloque %d s." % (POWER_DRAIN_SECONDS * getattr(self, "trap_mult", 1.0)))
            beep(400, 300, 2)
        elif iid in TRAP_SECONDS:
            keys = {ID_DOOR_JAM: ["DG", "DD"], ID_BLACKOUT: ["LG", "LD"], ID_STATIC: ["MON"]}[iid]
            if iid == ID_DOOR_JAM:
                import random
                keys = [random.choice(keys)]
            with self.sh.lock:
                for key in keys:
                    self.sh.trap_until[key] = max(self.sh.trap_until.get(key, 0), now) + TRAP_SECONDS[iid] * getattr(self, "trap_mult", 1.0)
            out("PIEGE : %s bloque(e) %d s." % (" + ".join(KEY_NAMES[k] for k in keys), TRAP_SECONDS[iid] * getattr(self, "trap_mult", 1.0)))
            beep(400, 300)
        elif iid == ID_BATTERY:
            self.set_shields(self.shields() + 1)
            out("BONUS Battery Pack : le prochain piege sera annule (%d en reserve)." % self.shields())
            beep(1600, 80, 2, keep=True)
        elif iid == ID_CUPCAKE:
            out("Mr. Cupcake recu (objet decoratif).")

    async def game_events(self):
        while True:
            await asyncio.sleep(0.2)
            # tant qu'on n'est pas connecte, les evenements restent en attente (rien n'est perdu)
            while self.connected and not self.sh.events.empty():
                ev = self.sh.events.get()
                if ev[0] == "win" and ev[1]:
                    n = ev[1]
                    lid = night_location_id(n)
                    last = (self.slot_data.get("last_night") or {}).get("FNAF 1", 5)
                    if 1 <= n <= 6 and (lid in self.missing or lid in self.checked):
                        await self.send({"cmd": "LocationChecks", "locations": [lid]})
                        self.checked.add(lid); self.missing.discard(lid)
                        out("CHECK ENVOYE : Nuit %d gagnee." % n)
                        self.show_checks()
                    if last <= n <= 6 and not self.goal_sent:
                        await self.send({"cmd": "StatusUpdate", "status": 30})
                        self.goal_sent = True
                        out("OBJECTIF ATTEINT : derniere nuit (%d) gagnee !" % last)
                        beep(2500, 150, 4, keep=True)
                    self.write_status()
                elif ev[0] == "hour":
                    n, h = ev[1], ev[2]; lid = hour_location_id(n, h)
                    if lid in self.missing:
                        await self.send({"cmd": "LocationChecks", "locations": [lid]})
                        self.checked.add(lid); self.missing.discard(lid)
                        out("CHECK ENVOYE : Nuit %d - %d AM." % (n, h))
                elif ev[0] == "extra":
                    key = ev[1]; lid = EXTRA_IDS[key]
                    if lid in self.missing:
                        await self.send({"cmd": "LocationChecks", "locations": [lid]})
                        self.checked.add(lid); self.missing.discard(lid)
                        out("CHECK ENVOYE : %s." % EXTRA_LABELS[key])
                        beep(2500, 80, 3)
                        self.show_checks()
                    elif lid in self.checked:
                        if key not in self._dup_said:
                            self._dup_said.add(key)
                            out("(%s : check deja envoye.)" % EXTRA_LABELS[key])
                    else:
                        out("(%s : ce n'est pas un check dans cette partie.)" % EXTRA_LABELS[key])
                    self.write_status()
                elif ev[0] == "death" and self.slot_data.get("death_link"):
                    await self.send({"cmd": "Bounce", "tags": ["DeathLink"],
                                     "data": {"time": time.time(), "source": self.slot,
                                              "cause": "%s n'a pas survecu a la nuit %s." % (self.slot, ev[1])}})
                    out("DeathLink envoye.")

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


async def connect_loop(shared, server, slot, password):
    import websockets
    addr = server if "://" in server else None
    while True:
        tried = [addr] if addr else ["wss://" + server, "ws://" + server]
        for url in tried:
            try:
                out("Connexion a %s ..." % url)
                async with websockets.connect(url, max_size=None, ping_interval=20) as ws:
                    client = APClient(shared, server, slot, password, transport=ws)
                    await client.run_once()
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
            for p in mp.active_children():           # blocage de la triche : sinon il resterait actif
                p.terminate()
        except Exception:
            pass
        os._exit(0)
    threading.Thread(target=run, daemon=True).start()


def ask_config():
    # 0.4.0 : lance par la fenetre Archipelago (bouton "FNAF 1 Client") -> pas de questions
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
    server = input("Adresse du serveur (ex. archipelago.gg:38281 ou localhost:38281) : ").strip()
    slot = input("Nom du slot (champ 'name' de ton YAML) : ").strip()
    password = input("Mot de passe (Entree si aucun) : ").strip()
    with open(CONFIG, "w", encoding="utf-8") as f:
        f.write("server=%s\nslot=%s\npassword=%s\n" % (server, slot, password))
    return server, slot, password


def cheat_block_process():
    """Processus a part : bloque la touche '+' quand FNAF 1 est au premier plan
    (la triche C + D + '+' passe la nuit). Desactive avec --triche."""
    from ctypes import wintypes
    u = ctypes.WinDLL("user32"); k = ctypes.WinDLL("kernel32")
    LRESULT = ctypes.c_ssize_t
    HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    class KBLL(ctypes.Structure):
        _fields_ = [("vk", wintypes.DWORD), ("scan", wintypes.DWORD), ("flags", wintypes.DWORD),
                    ("time", wintypes.DWORD), ("extra", ctypes.c_size_t)]
    u.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
    u.SetWindowsHookExW.restype = ctypes.c_void_p
    u.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
    u.CallNextHookEx.restype = LRESULT
    u.GetForegroundWindow.restype = ctypes.c_void_p
    u.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    k.OpenProcess.restype = ctypes.c_void_p
    k.GetModuleHandleW.restype = wintypes.HMODULE
    u.GetMessageW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint]
    k.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_wchar_p, ctypes.c_void_p]
    k.CloseHandle.argtypes = [ctypes.c_void_p]
    names = {}

    def game_in_front():
        pid = ctypes.c_ulong(0)
        u.GetWindowThreadProcessId(ctypes.c_void_p(u.GetForegroundWindow()), ctypes.byref(pid))
        if pid.value not in names:
            name = ""
            h = k.OpenProcess(0x1000, False, pid.value)
            if h:
                buf = ctypes.create_unicode_buffer(520); n = wintypes.DWORD(520)
                if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                    name = os.path.basename(buf.value).lower()
                k.CloseHandle(h)
            names[pid.value] = name
        from fnaf_scanner import exe_matches, title_matches
        if exe_matches(names[pid.value], "FiveNightsatFreddys.exe"):
            return True
        buf = ctypes.create_unicode_buffer(256)        # exe renomme : titre de la fenetre
        u.GetWindowTextW(ctypes.c_void_p(u.GetForegroundWindow()), buf, 256)
        return title_matches(buf.value, "FiveNightsatFreddys.exe")

    hooks = {}

    @HOOKPROC
    def key_proc(n, wp, lp):
        try:
            if n == 0:
                kb = ctypes.cast(lp, ctypes.POINTER(KBLL)).contents
                if kb.vk in (0x6B, 0xBB) and game_in_front():
                    return 1
        except Exception:
            pass
        return u.CallNextHookEx(hooks.get("k"), n, wp, lp)

    hooks["k"] = u.SetWindowsHookExW(13, key_proc, k.GetModuleHandleW(None), 0)
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
        u.TranslateMessage(ctypes.byref(msg)); u.DispatchMessageW(ctypes.byref(msg))


def start_cheat_block():
    if "--triche" in sys.argv:
        out("Triche C + D + '+' AUTORISEE (option --triche).")
        return
    import multiprocessing as mp
    mp.Process(target=cheat_block_process, daemon=True).start()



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
    if "--hors-ligne" in sys.argv:
        # mode test : aucune connexion, les 5 capacites restent bloquees en permanence
        shared = Shared()
        out("=" * 60)
        out("MODE HORS LIGNE (test) : pas de serveur, les 5 capacites restent BLOQUEES. Ctrl + C pour arreter.")
        if "--tout-debloque" in sys.argv:
            shared.unlocked = set(ORDER)
            out("TOUT DEBLOQUE (test) : portes, lumieres et moniteur marchent normalement.")
        test_dl = "--test-deathlink" in sys.argv
        if test_dl:
            out("TEST DEATHLINK : %d s apres le debut d'une nuit, le client fera comme si un autre joueur etait mort." % TEST_DL_AFTER)
        start_cheat_block()
        GameLink(shared).start()
        night_seen = None; dl_done = False
        try:
            while True:
                time.sleep(1)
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
                        beep(2500, 80, 3)
                    else:
                        out("(hors ligne) evenement : %s" % (ev,))
        except KeyboardInterrupt:
            return
    server, slot, password = ask_config()
    if arg_value("--parent"):
        try:
            watch_parent(int(arg_value("--parent")))
        except ValueError:
            pass
        out("MOTEUR du client FNAF 1 (lance par la fenetre Archipelago). Laisse cette fenetre ouverte (reduite).")
    shared = Shared()
    out("=" * 60)
    out("Client FNAF 1 %s demarre. Toutes les capacites sont verrouillees tant qu'elles ne sont pas recues." % CLIENT_VERSION)
    start_cheat_block()
    GameLink(shared).start()
    try:
        asyncio.run(connect_loop(shared, server, slot, password))
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
