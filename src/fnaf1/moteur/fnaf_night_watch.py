# -*- coding: utf-8 -*-
"""
fnaf_night_watch.py - observe comment FNAF 1 enregistre la progression des nuits.
Ne bloque RIEN : tu peux jouer normalement.

Il note dans le journal :
  - chaque modification des fichiers de sauvegarde Fusion (dossier AppData\\Roaming\\MMFApplications)
  - le debut et la fin de chaque nuit (apparition / disparition des zones du bureau)

  Bips : 1 aigu = debut de nuit ; 2 graves = fin de nuit ; 3 aigus = fichier de sauvegarde modifie.
Journal : fnaf_night_log.txt     Usage : py fnaf_night_watch.py
Doit etre dans le meme dossier que fnaf_scanner.py, fnaf_move_test.py et fnaf1_lock.py.
"""
import ctypes, os, struct, sys, threading, time
from datetime import datetime

LOG = "fnaf_night_log.txt"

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

def mtimes(d):
    res = {}
    try:
        for name in os.listdir(d):
            try:
                res[name] = os.path.getmtime(os.path.join(d, name))
            except OSError:
                pass
    except OSError:
        pass
    return res

def read_dir(d):
    res = {}
    try:
        for name in os.listdir(d):
            p = os.path.join(d, name)
            if os.path.isfile(p) and os.path.getsize(p) < 200000:
                try:
                    with open(p, "rb") as f:
                        res[name] = f.read()
                except OSError:
                    pass
    except OSError:
        pass
    return res

def text(b):
    # UTF-16 seulement s'il y a la marque BOM ; sinon UTF-8 puis latin-1 (fichiers INI de Fusion)
    if b[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return b.decode("utf-16")
        except Exception:
            pass
    for enc in ("utf-8", "latin-1"):
        try:
            return b.decode(enc)
        except Exception:
            pass
    return repr(b[:400])

def main():
    from fnaf_scanner import WindowsBackend
    from fnaf_move_test import scan_objects
    from fnaf1_lock import classify
    out("\n" + "=" * 70 + "\n" + __doc__)
    d = os.path.expandvars(r"%APPDATA%\MMFApplications")
    out("Dossier surveille : %s (%s)" % (d, "existe" if os.path.isdir(d) else "N'EXISTE PAS"))
    files = read_dir(d); times = mtimes(d)
    for name, b in sorted(files.items()):
        out("--- contenu de depart de '%s' :\n%s" % (name, text(b)))
    try:
        be = WindowsBackend("FiveNightsatFreddys.exe")
    except RuntimeError as e:
        out(str(e)); return 1
    k = be.k
    k.ReadProcessMemory.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
    k.ReadProcessMemory.restype = ctypes.c_int

    def rd(a):
        b = ctypes.create_string_buffer(4); g = ctypes.c_size_t(0)
        if not k.ReadProcessMemory(be.h, ctypes.c_void_p(a), b, 4, ctypes.byref(g)) or g.value != 4:
            return None
        return struct.unpack("<i", b.raw)[0]

    zones = {}; in_night = False; last_scan = 0.0; last_file = 0.0; night_start = 0.0
    out("[%s] pret. Tu peux jouer." % ts())
    while True:
        time.sleep(0.05)
        t = time.time()
        if t - last_file > 0.5:
            last_file = t
            now = read_dir(d)
            for name in sorted(set(now) | set(files)):
                if now.get(name) != files.get(name):
                    old = text(files.get(name, b"")).splitlines()
                    new = text(now.get(name, b"")).splitlines()
                    out("[%s] SAUVEGARDE MODIFIEE : '%s'" % (ts(), name))
                    for line in new:
                        if line not in old:
                            out("      + %s" % line)
                    for line in old:
                        if line not in new:
                            out("      - %s" % line)
                    beep(2500, 60, 3)
            files = now
            nt = mtimes(d)
            for name in sorted(nt):
                if name in times and nt[name] != times[name] and now.get(name) is not None:
                    out("[%s] fichier '%s' re-ecrit (date changee)" % (ts(), name))
            times = nt
        if in_night:
            if not all(rd(o["addr"] + 16) == o["w"] and rd(o["addr"] + 20) == o["h"]
                       for z in zones.values() for o in z):
                out("[%s] FIN DE NUIT (zones disparues) apres %.0f s" % (ts(), t - night_start))
                beep(300, 200, 2)
                in_night = False; zones = {}; last_scan = t - 3
        elif t - last_scan > 4:
            last_scan = t
            try:
                z = classify(scan_objects(be), rd)
            except Exception as e:
                out("ERREUR recherche : %r" % (e,)); continue
            if len(z) == 5:
                zones = z; in_night = True; night_start = time.time()
                out("[%s] DEBUT DE NUIT (bureau detecte)" % ts())
                beep(1500)

if __name__ == "__main__":
    sys.exit(main())
