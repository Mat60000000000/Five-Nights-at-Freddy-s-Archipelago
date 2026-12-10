# -*- coding: utf-8 -*-
"""
fnaf1_lock.py - verrou PERMANENT des 5 capacites de FNAF 1 (coeur du futur client Archipelago).
Au demarrage, les 5 capacites sont VERROUILLEES. Le script retrouve tout seul les zones
a chaque nouvelle nuit (le jeu recree ses objets) et remet les verrous voulus.

  F6  = DOOR gauche   (verrouiller / deverrouiller)
  F7  = LIGHT gauche
  F9  = DOOR droite
  F10 = LIGHT droite
  F11 = MONITEUR
  F5  = tout verrouiller      F8 = tout deverrouiller

  Bips : 1 aigu = verrous poses sur une nouvelle nuit / capacite verrouillee ;
         2 aigus = capacite deverrouillee ; 2 graves = zones perdues (menu, fin de nuit...).
Journal : fnaf1_lock_log.txt     Usage : py fnaf1_lock.py
Doit etre dans le meme dossier que fnaf_scanner.py et fnaf_move_test.py.
"""
import ctypes, struct, sys, threading, time
from datetime import datetime

LOG = "fnaf1_lock_log.txt"
SHIFT = 5000
BTN = (62, 120)          # zones DOOR / LIGHT
MON = (792, 82)          # zone de survol du moniteur
NAMES = {"DG": "DOOR gauche", "LG": "LIGHT gauche", "DD": "DOOR droite",
         "LD": "LIGHT droite", "MON": "MONITEUR"}
ORDER = ["DG", "LG", "DD", "LD", "MON"]
RESCAN_EVERY = 4.0       # secondes entre deux recherches quand les zones sont perdues

def out(m):
    print(m, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(m + "\n")

def beep(fr, d=120, n=1):
    def run():
        try:
            import winsound
            for _ in range(n):
                winsound.Beep(fr, d); time.sleep(0.05)
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()

def ts():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]

def classify(objs, rd):
    """objs = liste d'objets (scan). Retourne {cle: [enregistrements]} pour les 5 zones."""
    zones = {}
    btn = []
    for o in objs:
        L, T = rd(o["fl"]), rd(o["ft"])
        if L is None or T is None or (L == 0 and T == 0) or L > 3000:
            continue
        if (o["w"], o["h"]) == BTN:
            btn.append((o, L, T))
        elif (o["w"], o["h"]) == MON:
            zones.setdefault("MON", []).append(o)
    if btn:
        xs = [L for _, L, _ in btn]
        xmin, xmax = min(xs), max(xs)
        for side, xref in (("G", xmin), ("D", xmax)):
            if side == "D" and xmax - xmin < 200:
                continue
            col = [(o, L, T) for o, L, T in btn if abs(L - xref) <= 10]
            ymin = min(T for _, _, T in col); ymax = max(T for _, _, T in col)
            if ymax - ymin < 60:
                continue
            zones["D" + side] = [o for o, L, T in col if abs(T - ymin) <= 10]
            zones["L" + side] = [o for o, L, T in col if abs(T - ymax) <= 10]
    return zones

def main():
    from fnaf_scanner import WindowsBackend
    from fnaf_move_test import scan_objects
    try:
        be = WindowsBackend("FiveNightsatFreddys.exe")
    except RuntimeError as e:
        print(e); return 1
    k = be.k
    hp = k.OpenProcess(0x0438, False, be.pid)
    if not hp:
        out("OpenProcess ecriture refuse. Lance en ADMINISTRATEUR."); return 1
    for fn in (k.WriteProcessMemory, k.ReadProcessMemory):
        fn.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                       ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        fn.restype = ctypes.c_int
    u = ctypes.WinDLL("user32"); u.GetAsyncKeyState.argtypes = [ctypes.c_int]

    def rd(a):
        b = ctypes.create_string_buffer(4); g = ctypes.c_size_t(0)
        if not k.ReadProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)) or g.value != 4:
            return None
        return struct.unpack("<i", b.raw)[0]

    def wr(a, val):
        b = ctypes.create_string_buffer(struct.pack("<i", val), 4); g = ctypes.c_size_t(0)
        return bool(k.WriteProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)))

    out("\n" + "=" * 70 + "\n" + __doc__)
    want = {key: True for key in ORDER}      # verrous voulus (au debut : tout verrouille)
    st = dict(zones={}, forced={}, written={}, valid=False, last_scan=0.0, waiting_said=False,
              last_check=0.0)

    def still_there(o):
        return rd(o["addr"] + 16) == o["w"] and rd(o["addr"] + 20) == o["h"]

    def release(key):
        """Remet une zone a sa place (seulement si l'objet existe encore)."""
        f = st["forced"].pop(key, None)
        if not f:
            return
        z = st["zones"].get(key, [])
        if z and all(still_there(o) for o in z):
            for a, v in f.items():
                wr(a, v)
        for a in f:
            st["written"].pop(a, None)

    def apply(key):
        if want[key] and key not in st["forced"] and key in st["zones"]:
            f = {}
            for o in st["zones"][key]:
                for a in (o["fx"], o["fl"], o["fr"]):
                    v = rd(a)
                    if v is not None:
                        f[a] = v
            st["forced"][key] = f
        elif not want[key] and key in st["forced"]:
            release(key)

    def scan():
        for key in list(st["forced"]):
            release(key)
        st["last_scan"] = time.time()
        t0 = time.time()
        zones = classify(scan_objects(be), rd)
        st["zones"] = zones
        found = [key for key in ORDER if key in zones]
        if len(found) == 5:
            st["valid"] = True; st["waiting_said"] = False
            for key in ORDER:
                apply(key)
            out("[%s] NUIT DETECTEE (recherche %.1fs) : zones trouvees. Verrous : %s"
                % (ts(), time.time() - t0,
                   ", ".join("%s=%s" % (NAMES[kk], "VERROU" if want[kk] else "libre") for kk in ORDER)))
            beep(1500)
        else:
            st["valid"] = False
            if not st["waiting_said"]:
                out("[%s] en attente d'une nuit (zones trouvees : %s)" % (ts(), ", ".join(found) or "aucune"))
                st["waiting_said"] = True

    def set_want(key, val):
        want[key] = val
        if st["valid"]:
            apply(key)
        out("[%s] %s %s" % (ts(), NAMES[key], "VERROUILLE" if val else "deverrouille"))

    scan()
    keys = {0x75: "DG", 0x76: "LG", 0x78: "DD", 0x79: "LD", 0x7A: "MON", 0x74: "ALL1", 0x77: "ALL0"}
    lastk = {}
    while True:
        time.sleep(0.005)
        t = time.time()
        for vk, n in keys.items():
            if u.GetAsyncKeyState(vk) & 0x8000 and t - lastk.get(vk, 0) > 0.5:
                lastk[vk] = t
                try:
                    if n == "ALL1":
                        for kk in ORDER:
                            set_want(kk, True)
                        beep(2000, 150)
                    elif n == "ALL0":
                        for kk in ORDER:
                            set_want(kk, False)
                        beep(500, 150, 2)
                    else:
                        set_want(n, not want[n])
                        beep(2000, 150) if want[n] else beep(1500, 80, 2)
                except Exception as e:
                    out("ERREUR : %r" % (e,)); beep(250, 400)
        # verifie 5 fois par seconde que les objets existent toujours (nouvelle nuit, menu...)
        if st["valid"] and t - st["last_check"] > 0.2:
            st["last_check"] = t
            if not all(still_there(o) for z in st["zones"].values() for o in z):
                out("[%s] zones perdues (fin de nuit, mort ou menu)" % ts())
                beep(300, 200, 2)
                st["forced"] = {}; st["written"] = {}; st["valid"] = False; st["zones"] = {}
                st["last_scan"] = t - RESCAN_EVERY + 1.0
        if not st["valid"] and t - st["last_scan"] > RESCAN_EVERY:
            try:
                scan()
            except Exception as e:
                out("ERREUR recherche : %r" % (e,)); st["last_scan"] = time.time()
        if st["valid"]:
            for f in list(st["forced"].values()):
                for a in list(f):
                    cur = rd(a)
                    if cur is None:
                        continue
                    if cur != st["written"].get(a):
                        f[a] = cur
                        wr(a, cur + SHIFT); st["written"][a] = cur + SHIFT

if __name__ == "__main__":
    sys.exit(main())
