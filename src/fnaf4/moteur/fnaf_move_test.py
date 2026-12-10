# -*- coding: utf-8 -*-
"""
fnaf_move_test.py (v2) - piste 1 : sortir de l'ecran l'objet sur lequel tu cliques
(le bouton de la porte gauche) et voir si le clic ferme encore la porte.

  F5 = chercher (en pleine nuit, porte gauche OUVERTE)
  ensuite : clique 1 fois sur le bouton DOOR de gauche (la porte se ferme, normal),
            puis re-clique pour la rouvrir. Le script note quel objet etait sous la souris.
  F6 = deplacer hors ecran le plus petit objet qui etait sous ton clic (marche / arret)
  F8 = tout arreter et remettre les positions d'origine

  Bips : 1 aigu = trouve / actif ; 2 graves = rien trouve ou arrete ;
         1 bip court tres aigu = la porte gauche vient de se FERMER (mesure auto).
Journal : fnaf_move_log.txt     Usage : py fnaf_move_test.py
Doit etre dans le meme dossier que fnaf_scanner.py et fnaf_door_test.py.
"""
import ctypes, struct, sys, threading, time
from datetime import datetime
import numpy as np

LOG = "fnaf_move_log.txt"
SHIFT = 5000
GAME_W, GAME_H = 1280, 720
MAX_SIZE = 600        # on ne deplace jamais un objet plus grand (fond, murs)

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

def find_positions(v):
    """X, Y, pointX, pointY, largeur, hauteur puis (0..8 mots plus loin) le rectangle
    coherent gauche/haut/droite/bas. Retourne [(index_X, ecart)]."""
    res = []
    n = len(v); m = n - 18
    if m <= 0:
        return res
    w = v[4:4 + m]; h = v[5:5 + m]
    idx = np.flatnonzero((w >= 8) & (w <= 4000) & (h >= 8) & (h <= 3000))
    if idx.size == 0:
        return res
    vv = v.astype(np.int64)
    x = vv[idx]; y = vv[idx + 1]; hx = vv[idx + 2]; hy = vv[idx + 3]
    W = vv[idx + 4]; H = vv[idx + 5]
    keep = (x > -3000) & (x < 12000) & (y > -3000) & (y < 6000) \
         & (np.abs(hx) <= 4000) & (np.abs(hy) <= 4000) & ~((x == 0) & (y == 0))
    idx, x, y, hx, hy, W, H = (a[keep] for a in (idx, x, y, hx, hy, W, H))
    for g in range(0, 9):
        r = idx + 6 + g
        ok = (vv[r] == x - hx) & (vv[r + 1] == y - hy) \
           & (vv[r + 2] == x - hx + W) & (vv[r + 3] == y - hy + H)
        for i in idx[ok]:
            res.append((int(i), g))
    return res

def scan_objects(backend, chunk=16 * 1024 * 1024):
    objs = []
    for base, size in backend.regions():
        off = 0
        while off < size:
            n = min(chunk, size - off)
            d = backend.read(base + off, n)
            start = base + off
            off += n
            if d is None or len(d) < 64:
                continue
            v = np.frombuffer(d, dtype="<i4", count=len(d) // 4)
            for i, g in find_positions(v):
                a = start + i * 4
                objs.append(dict(addr=a, gap=g, w=int(v[i + 4]), h=int(v[i + 5]),
                                 fx=a, fl=a + (6 + g) * 4, ft=a + (7 + g) * 4, fr=a + (8 + g) * 4))
    return objs

def main():
    from fnaf_scanner import WindowsBackend
    from fnaf_door_test import find_door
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

    class PT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

    def rd(a):
        b = ctypes.create_string_buffer(4); g = ctypes.c_size_t(0)
        if not k.ReadProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)) or g.value != 4:
            return None
        return struct.unpack("<i", b.raw)[0]

    def wr(a, val):
        b = ctypes.create_string_buffer(struct.pack("<i", val), 4); g = ctypes.c_size_t(0)
        return bool(k.WriteProcessMemory(hp, ctypes.c_void_p(a), b, 4, ctypes.byref(g)))

    out("\n" + "=" * 70 + "\n" + __doc__)
    st = dict(door=None, objs=[], under=[], forced={}, written={}, last=None, target=None)

    def live(o):
        L, T = rd(o["fl"]), rd(o["ft"])
        if L is None or T is None:
            return None
        return L, T

    def do_find():
        out("[%s] recherche en cours, attends le bip (quelques secondes)..." % ts())
        t0 = time.time()
        doors = find_door(be)
        objs = scan_objects(be)
        st["door"] = doors[0] if doors else None
        st["objs"] = objs; st["under"] = []
        out("[%s] recherche en %.1fs : %d objet(s) porte, %d objet(s) avec position"
            % (ts(), time.time() - t0, len(doors), len(objs)))
        if st["door"] is None:
            out("   Porte introuvable : il faut etre EN NUIT, porte gauche OUVERTE.")
        for o in sorted(objs, key=lambda o: o["addr"])[:400]:
            p = live(o)
            out("   0x%08X ecart=%d  X=%5s  gauche=%5s haut=%5s  L=%4d H=%4d"
                % (o["addr"], o["gap"], rd(o["fx"]), p and p[0], p and p[1], o["w"], o["h"]))
        sw, sh = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        out("   ecran principal : %d x %d" % (sw, sh))
        beep(1500) if (objs and st["door"] is not None) else beep(300, 200, 2)

    def on_click():
        p = PT(); u.GetCursorPos(ctypes.byref(p))
        sw, sh = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        gx = p.x * GAME_W / max(sw, 1); gy = p.y * GAME_H / max(sh, 1)
        under = []
        for o in st["objs"]:
            if (o["fx"] in st["forced"]):
                continue
            q = live(o)
            if q and q[0] <= gx < q[0] + o["w"] and q[1] <= gy < q[1] + o["h"]:
                under.append(o)
        out("[%s] clic souris ecran=(%d,%d) jeu~(%d,%d) : %d objet(s) dessous"
            % (ts(), p.x, p.y, gx, gy, len(under)))
        for o in sorted(under, key=lambda o: o["w"] * o["h"]):
            q = live(o)
            out("      0x%08X  gauche=%d haut=%d  L=%d H=%d" % (o["addr"], q[0], q[1], o["w"], o["h"]))
        small = [o for o in under if o["w"] <= MAX_SIZE and o["h"] <= MAX_SIZE]
        if small and not st["forced"]:
            st["under"] = small

    def stop(say=True):
        for a, orig in st["forced"].items():
            wr(a, orig)
        if st["forced"] and say:
            out("[%s] arret, %d valeur(s) remise(s) a l'origine" % (ts(), len(st["forced"])))
            beep(500, 150, 2)
        st["forced"] = {}; st["written"] = {}

    def start():
        if st["forced"]:
            stop(); return
        if not st["under"]:
            out("[%s] F6 : je ne sais pas encore quel objet viser. Clique d'abord sur le"
                " bouton DOOR de gauche (2 clics : fermer puis rouvrir), puis F6." % ts())
            beep(300, 200, 2); return
        smallest = min(o["w"] * o["h"] for o in st["under"])
        tg = [o for o in st["under"] if o["w"] * o["h"] == smallest]
        for o in tg:
            for a in (o["fx"], o["fl"], o["fr"]):
                v = rd(a)
                if v is not None:
                    st["forced"][a] = v
        out("[%s] F6 ACTIVE : %d enregistrement(s) L=%d H=%d decale(s) de +%d. Clique sur DOOR gauche."
            % (ts(), len(tg), tg[0]["w"], tg[0]["h"], SHIFT))
        beep(2000, 150)

    lastk = {}; mouse_down = False
    while True:
        time.sleep(0.005)
        t = time.time()
        for vk, n in {0x74: "F5", 0x75: "F6", 0x77: "F8"}.items():
            if u.GetAsyncKeyState(vk) & 0x8000 and t - lastk.get(vk, 0) > 0.5:
                lastk[vk] = t
                try:
                    if n == "F5":
                        stop(); do_find()
                    elif n == "F6":
                        start()
                    else:
                        stop()
                except Exception as e:
                    out("ERREUR : %r" % (e,)); beep(250, 400)
        md = bool(u.GetAsyncKeyState(0x01) & 0x8000)
        if md and not mouse_down and st["objs"]:
            try:
                on_click()
            except Exception as e:
                out("ERREUR clic : %r" % (e,))
        mouse_down = md
        # forcage : si le jeu reecrit une valeur (defilement), on prend la nouvelle comme origine
        for a in list(st["forced"]):
            cur = rd(a)
            if cur is None:
                continue
            if cur != st["written"].get(a):
                st["forced"][a] = cur
                wr(a, cur + SHIFT); st["written"][a] = cur + SHIFT
        if st["door"] is not None:
            s = rd(st["door"])
            if s != st["last"]:
                if s == 125:
                    out("[%s] PORTE GAUCHE FERMEE (F6 %s)" % (ts(), "actif" if st["forced"] else "inactif"))
                    beep(3000, 60)
                elif s == 123 and st["last"] == 125:
                    out("[%s] porte gauche rouverte" % ts())
                st["last"] = s

if __name__ == "__main__":
    sys.exit(main())
