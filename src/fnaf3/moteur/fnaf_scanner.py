# -*- coding: utf-8 -*-
"""
fnaf_scanner.py (version avec F5 = surveillance en direct)

Recherche de variables dans la memoire d'un jeu, SANS quitter le plein ecran.
Tout se pilote avec des raccourcis clavier globaux. Chaque action fait un BIP.
Tout ce qui s'affiche est aussi ecrit dans fnaf_scanner_log.txt (meme dossier).

  F6  = nouvelle recherche (photo de la memoire)
  F7  = garder ce qui a CHANGE
  F8  = garder ce qui n'a PAS change
  F9  = garder ce qui a AUGMENTE
  F10 = garder ce qui a DIMINUE
  F11 = afficher les candidats restants
  F12 = sauvegarder les candidats dans un .json
  F5  = surveillance en direct (marche / arret) : affiche chaque changement
        des candidats avec l'heure (max 300 candidats)

Usage :  py fnaf_scanner.py --type i32
         py fnaf_scanner.py --type f64 --range 0 100
"""
import argparse
import json
import sys
import threading
import time
from datetime import datetime

import numpy as np

CHUNK = 16 * 1024 * 1024
MAX_MONITOR = 300
DTYPES = {
    "i32": "<i4", "u32": "<u4", "f32": "<f4", "f64": "<f8",
    "i16": "<i2", "u8": "u1",
}
LOGFILE = "fnaf_scanner_log.txt"


def out(msg=""):
    print(msg, flush=True)
    try:
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except OSError:
        pass


# --------------------------------------------------------------------------
# Backend Windows
# --------------------------------------------------------------------------
def exe_matches(exe, name):
    """Nom officiel, ou une version modifiee qui le prolonge sans chiffre :
    FiveNightsatFreddys_SousTitresFR.exe compte pour FNAF 1, mais FiveNightsatFreddys2.exe non."""
    e, n = exe.lower(), name.lower()
    if e == n:
        return True
    if not (e.endswith(".exe") and n.endswith(".exe")):
        return False
    e, n = e[:-4], n[:-4]
    return e.startswith(n) and len(e) > len(n) and not e[len(n)].isdigit()


_NOT_GAME = ("chrome", "firefox", "edge", "opera", "brave", "youtube", "discord", "obs", "twitch",
             "explorer", "archipelago", "client", "tracker", "notepad", "visual studio",
             "sister", "pizzeria", "world", "ultimate", "help wanted", "security breach", "ruin")


def title_matches(title, name):
    """Titre de fenetre du jeu (« Five Nights at Freddy's 4 »), quel que soit le nom du .exe.
    name = nom officiel du .exe (FiveNightsatFreddysN.exe)."""
    t = (title or "").lower().replace("\u2019", "'").strip()
    num = name.lower()[len("fivenightsatfreddys"):-4]
    for base in ("five nights at freddy's", "five nights at freddys", "fnaf"):
        off = base + (" " + num if num else "")
        if t == off:
            return True
        rest = t[len(off):].lstrip(" _-:")
        if t.startswith(off) and not t[len(off)].isalnum() and not (rest[:1].isdigit()) \
                and not any(w in t for w in _NOT_GAME):
            return True
    return False


def find_pid_by_title(name):
    """pid d'une fenetre visible dont le titre est celui du jeu (exe renomme), sinon None."""
    import ctypes
    from ctypes import wintypes
    u = ctypes.WinDLL("user32")
    found = []
    PROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd, _l):
        if u.IsWindowVisible(hwnd):
            n = u.GetWindowTextLengthW(hwnd)
            if n:
                buf = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, buf, n + 1)
                if title_matches(buf.value, name):
                    pid = wintypes.DWORD(0)
                    u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    found.append(pid.value)
        return True
    u.EnumWindows(PROC(cb), 0)
    return found[0] if found else None


class WindowsBackend:
    def __init__(self, process_name):
        import ctypes
        from ctypes import wintypes
        self.ct = ctypes
        self.wt = wintypes
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        self.k = k
        k.OpenProcess.restype = wintypes.HANDLE
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.ReadProcessMemory.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        k.ReadProcessMemory.restype = wintypes.BOOL
        k.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t]
        k.VirtualQueryEx.restype = ctypes.c_size_t
        k.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.CloseHandle.argtypes = [wintypes.HANDLE]

        class MBI(ctypes.Structure):
            _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                        ("AllocationProtect", wintypes.DWORD), ("PartitionId", wintypes.WORD),
                        ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                        ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]
        self.MBI = MBI

        class PE32(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                        ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                        ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                        ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]
        self.PE32 = PE32

        class ME32(ctypes.Structure):
            _fields_ = [("dwSize", wintypes.DWORD), ("th32ModuleID", wintypes.DWORD),
                        ("th32ProcessID", wintypes.DWORD), ("GlblcntUsage", wintypes.DWORD),
                        ("ProccntUsage", wintypes.DWORD), ("modBaseAddr", ctypes.c_void_p),
                        ("modBaseSize", wintypes.DWORD), ("hModule", wintypes.HMODULE),
                        ("szModule", ctypes.c_wchar * 256), ("szExePath", ctypes.c_wchar * 260)]
        self.ME32 = ME32

        self.pid = self._find_pid(process_name)
        if self.pid is None:
            raise RuntimeError("Processus '%s' introuvable. Lance le jeu d'abord." % process_name)
        self.h = k.OpenProcess(0x0410, False, self.pid)  # VM_READ | QUERY_INFORMATION
        if not self.h:
            raise RuntimeError("OpenProcess a echoue (code %d). Lance l'invite de commandes EN ADMINISTRATEUR."
                               % ctypes.get_last_error())
        self._modules = self.modules()

    def _find_pid(self, name):
        ct = self.ct
        snap = self.k.CreateToolhelp32Snapshot(0x2, 0)
        pe = self.PE32()
        pe.dwSize = ct.sizeof(pe)
        pid = None
        ok = self.k.Process32FirstW(snap, ct.byref(pe))
        while ok:
            if exe_matches(pe.szExeFile, name):
                pid = pe.th32ProcessID
                break
            ok = self.k.Process32NextW(snap, ct.byref(pe))
        self.k.CloseHandle(snap)
        if pid is None:     # exe renomme (lol.exe…) : on cherche la fenetre par son titre
            try:
                pid = find_pid_by_title(name)
            except Exception:
                pid = None
        return pid

    def modules(self):
        ct = self.ct
        snap = self.k.CreateToolhelp32Snapshot(0x8 | 0x10, self.pid)
        res = []
        if snap in (None, -1, 0xFFFFFFFF, ct.c_void_p(-1).value):
            return res
        me = self.ME32()
        me.dwSize = ct.sizeof(me)
        ok = self.k.Module32FirstW(snap, ct.byref(me))
        while ok:
            res.append((me.szModule, me.modBaseAddr or 0, me.modBaseSize))
            ok = self.k.Module32NextW(snap, ct.byref(me))
        self.k.CloseHandle(snap)
        return res

    def regions(self):
        ct = self.ct
        res = []
        addr = 0
        mbi = self.MBI()
        while addr < 0xFFFFFFFF:
            r = self.k.VirtualQueryEx(self.h, ct.c_void_p(addr), ct.byref(mbi), ct.sizeof(mbi))
            if r == 0:
                break
            base = mbi.BaseAddress or 0
            size = mbi.RegionSize
            if (mbi.State == 0x1000 and (mbi.Protect & (0x04 | 0x08 | 0x40 | 0x80))
                    and not (mbi.Protect & 0x101)):
                res.append((base, size))
            nxt = base + size
            if nxt <= addr:
                break
            addr = nxt
        return res

    def read(self, addr, size):
        ct = self.ct
        buf = ct.create_string_buffer(size)
        got = ct.c_size_t(0)
        ok = self.k.ReadProcessMemory(self.h, ct.c_void_p(addr), buf, size, ct.byref(got))
        if not ok or got.value != size:
            return None
        return buf.raw


# --------------------------------------------------------------------------
# Coeur du scanner (independant de Windows, donc testable)
# --------------------------------------------------------------------------
class Scanner:
    def __init__(self, backend, vtype, vrange=None, modules=None):
        self.b = backend
        self.dt = np.dtype(DTYPES[vtype])
        self.size = self.dt.itemsize
        self.step = min(self.size, 4)
        self.is_float = self.dt.kind == "f"
        self.vrange = vrange
        self.modules = modules or []
        self.snap = None
        self.addrs = None
        self.vals = None

    def _view(self, data):
        n = (len(data) - self.size) // self.step + 1
        if n <= 0:
            return None
        return np.ndarray((n,), dtype=self.dt, buffer=data, offset=0, strides=(self.step,))

    def _read_all(self):
        res = {}
        for base, size in self.b.regions():
            off = 0
            while off < size:
                n = min(CHUNK, size - off)
                d = self.b.read(base + off, n)
                if d is not None:
                    res[base + off] = d
                off += n
        return res

    def _cmp(self, mode, old, new):
        if mode == "changed":
            m = new != old
        elif mode == "unchanged":
            m = new == old
        elif mode == "increased":
            m = new > old
        else:
            m = new < old
        if self.is_float:
            m &= np.isfinite(new) & np.isfinite(old)
        return m

    def start(self):
        self.snap = self._read_all()
        self.addrs = None
        self.vals = None
        return len(self.snap)

    def filter(self, mode):
        """Retourne le nombre de candidats, ou -1 si pas de photo."""
        new = self._read_all()
        if self.addrs is None:
            if self.snap is None:
                return -1
            A, V = [], []
            for key, odata in self.snap.items():
                ndata = new.get(key)
                if ndata is None or len(ndata) != len(odata):
                    continue
                ov, nv = self._view(odata), self._view(ndata)
                if ov is None:
                    continue
                m = self._cmp(mode, ov, nv)
                if self.vrange is not None:
                    m &= (nv >= self.vrange[0]) & (nv <= self.vrange[1])
                idx = np.nonzero(m)[0]
                if idx.size:
                    A.append(key + idx.astype(np.int64) * self.step)
                    V.append(nv[idx])
            self.snap = None
            self.addrs = np.concatenate(A) if A else np.zeros(0, np.int64)
            self.vals = np.concatenate(V) if V else np.zeros(0, self.dt)
        else:
            now, valid = self._values_at(self.addrs, new)
            m = valid.copy()
            m[valid] = self._cmp(mode, self.vals[valid], now[valid])
            self.addrs, self.vals = self.addrs[m], now[m]
        return len(self.addrs)

    def _values_at(self, addrs, new):
        keys = np.array(sorted(new), dtype=np.int64)
        out_ = np.zeros(len(addrs), self.dt)
        valid = np.zeros(len(addrs), bool)
        if len(keys) == 0 or len(addrs) == 0:
            return out_, valid
        idx = np.searchsorted(keys, addrs, side="right") - 1
        for i in np.unique(idx[idx >= 0]):
            sel = np.nonzero(idx == i)[0]
            v = self._view(new[int(keys[i])])
            if v is None:
                continue
            off = (addrs[sel] - keys[i]) // self.step
            ok = off < len(v)
            out_[sel[ok]] = v[off[ok]]
            valid[sel[ok]] = True
        return out_, valid

    def read_one(self, addr):
        d = self.b.read(int(addr), self.size)
        if d is None:
            return None
        return np.frombuffer(d, dtype=self.dt)[0].item()

    def label(self, addr):
        for name, base, size in self.modules:
            if base <= addr < base + size:
                return "%s+0x%X" % (name, addr - base)
        return "memoire du jeu / tas"

    def count(self):
        return 0 if self.addrs is None else len(self.addrs)


# --------------------------------------------------------------------------
# Programme principal (Windows)
# --------------------------------------------------------------------------
def beep(freq, dur=80):
    try:
        import winsound
        threading.Thread(target=winsound.Beep, args=(freq, dur), daemon=True).start()
    except Exception:
        pass


def now_str():
    return datetime.now().strftime("%H:%M:%S.%f")[:-3]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--process", default="FiveNightsatFreddys.exe")
    ap.add_argument("--type", default="i32", choices=list(DTYPES))
    ap.add_argument("--range", nargs=2, type=float, default=None)
    args = ap.parse_args()

    try:
        backend = WindowsBackend(args.process)
    except RuntimeError as e:
        print(e)
        return 1
    mods = backend.modules()
    sc = Scanner(backend, args.type, tuple(args.range) if args.range else None, mods)
    out("Connecte a %s (pid %d), type %s. Modules vus : %d" % (args.process, backend.pid, args.type, len(mods)))
    out(__doc__)
    out("Journal ecrit dans : " + LOGFILE)

    import ctypes
    user32 = ctypes.WinDLL("user32")
    user32.GetAsyncKeyState.argtypes = [ctypes.c_int]
    keys = {0x74: "F5", 0x75: "F6", 0x76: "F7", 0x77: "F8", 0x78: "F9",
            0x79: "F10", 0x7A: "F11", 0x7B: "F12"}
    last = {k: 0.0 for k in keys}
    monitoring = False
    mon_vals = {}

    def show(limit=60):
        for a, v in list(zip(sc.addrs, sc.vals))[:limit]:
            out("  0x%08X  %s   (%s)" % (a, v, sc.label(int(a))))
        out("  (%d candidats au total)" % sc.count())

    def do_filter(tag, mode):
        n = sc.filter(mode)
        if n < 0:
            out("[%s] Fais d'abord F6." % tag)
            beep(300, 200)
            return
        out("[%s] %-9s -> %d candidats" % (tag, mode, n))
        beep(1500 if n <= 10 else 900, 80)
        if 0 < n <= 10:
            time.sleep(0.12)
            beep(1800, 80)

    while True:
        time.sleep(0.02)
        t = time.time()
        for vk, name in keys.items():
            if user32.GetAsyncKeyState(vk) & 0x8000 and t - last[vk] > 0.5:
                last[vk] = t
                try:
                    if name == "F6":
                        monitoring = False
                        out("[F6] photo de la memoire en cours...")
                        t0 = time.time()
                        nb = sc.start()
                        out("[F6] OK (%d blocs, %.1fs). Fais l'action dans le jeu puis F7..F10." % (nb, time.time() - t0))
                        beep(1000)
                    elif name == "F7":
                        do_filter("F7", "changed")
                    elif name == "F8":
                        do_filter("F8", "unchanged")
                    elif name == "F9":
                        do_filter("F9", "increased")
                    elif name == "F10":
                        do_filter("F10", "decreased")
                    elif name == "F11":
                        show()
                        beep(700)
                    elif name == "F12":
                        fn = "candidats_%s.json" % datetime.now().strftime("%H%M%S")
                        with open(fn, "w", encoding="utf-8") as f:
                            json.dump([{"addr": int(a), "val": v.item()} for a, v in zip(sc.addrs, sc.vals)], f)
                        out("[F12] sauvegarde dans " + fn)
                        beep(700)
                    elif name == "F5":
                        if monitoring:
                            monitoring = False
                            out("[F5] surveillance ARRETEE (%s)" % now_str())
                            beep(500, 200)
                        elif sc.addrs is None or sc.count() == 0:
                            out("[F5] Aucun candidat. Fais F6 puis F7/F8 d'abord.")
                            beep(300, 300)
                        elif sc.count() > MAX_MONITOR:
                            out("[F5] Trop de candidats (%d, max %d). Continue F7/F8 d'abord." % (sc.count(), MAX_MONITOR))
                            beep(300, 300)
                        else:
                            mon_vals = {int(a): sc.read_one(a) for a in sc.addrs}
                            monitoring = True
                            out("[F5] surveillance DEMARREE (%s) sur %d candidats :" % (now_str(), len(mon_vals)))
                            for a, v in mon_vals.items():
                                out("  0x%08X  valeur de depart = %s" % (a, v))
                            beep(2200, 150)
                except Exception as e:  # ne jamais planter en pleine partie
                    out("[%s] ERREUR : %r" % (name, e))
                    beep(250, 400)
        if monitoring:
            for a in list(mon_vals):
                v = sc.read_one(a)
                if v is not None and v != mon_vals[a]:
                    out("[%s] 0x%08X  %s -> %s" % (now_str(), a, mon_vals[a], v))
                    mon_vals[a] = v


if __name__ == "__main__":
    sys.exit(main())
