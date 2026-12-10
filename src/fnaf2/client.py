"""Client FNAF dans la fenetre d'Archipelago (bouton "FNAF 1 Client", "FNAF 2 Client", "FNAF 3 Client"... du Launcher).

- Fenetre Archipelago classique : connexion, chat, onglet Hints.
- Onglet "Tracker" : nuits, capacites, jumpscares et bonus en images (gris = pas encore, couleur = fait).
- Le "moteur" (verrous dans le jeu, nuits, jumpscares, pieges) est le client habituel du jeu. Cette fenetre
  l'extrait dans le dossier d'Archipelago et le lance EN ADMINISTRATEUR (Windows le demande), reduit.
  Il faut toujours Python (avec numpy et websockets) installe sur le PC pour le moteur.
"""
from __future__ import annotations

import asyncio
import io
import os
import pkgutil
import sys

from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, handle_url_arg, \
    logger, server_loop

from .data import BASE_ID, GAME_NAME

B = BASE_ID


def _nights(gi):
    return [("night%d" % n, "Nuit %d" % n, ("loc", B + gi * 1000 + n * 10)) for n in range(1, 7)]


# (titre, colonnes, [(image, texte, ("item"|"loc", id))])
GAMES = {
    "Five Nights at Freddy's": dict(
        short="FNAF 1", folder="fnaf1_moteur", script="fnaf_ap_client.py",
        files=("fnaf_ap_client.py", "fnaf_scanner.py", "fnaf_move_test.py", "fnaf_night_watch.py", "fnaf1_lock.py"),
        sections=[
            ("Nuits", 7, _nights(1)),
            ("Capacites", 7, [("door_l", "Porte G", ("item", B + 101)), ("door_r", "Porte D", ("item", B + 102)),
                              ("light_l", "Lumiere G", ("item", B + 103)), ("light_r", "Lumiere D", ("item", B + 104)),
                              ("monitor", "Moniteur", ("item", B + 105))]),
            ("Jumpscares", 7, [("bonnie", "Bonnie", ("loc", B + 1901)), ("chica", "Chica", ("loc", B + 1902)),
                               ("foxy", "Foxy", ("loc", B + 1903)), ("freddy", "Freddy", ("loc", B + 1904)),
                               ("freddy_power", "Freddy (courant)", ("loc", B + 1905))]),
            ("Bonus", 7, [("golden", "Golden Freddy", ("loc", B + 1906)), ("honk", "Honk", ("loc", B + 1911))]),
        ]),
    "Five Nights at Freddy's 2": dict(
        short="FNAF 2", folder="fnaf2_moteur", script="fnaf2_ap_client.py",
        files=("fnaf2_ap_client.py", "fnaf_scanner.py", "fnaf_move_test.py"),
        sections=[
            ("Nuits", 7, _nights(2)),
            ("Capacites", 7, [("mask", "Masque", ("item", B + 201)), ("monitor", "Moniteur", ("item", B + 202)),
                              ("torch", "Lampe", ("item", B + 203)), ("light_l", "Lumiere G", ("item", B + 204)),
                              ("light_r", "Lumiere D", ("item", B + 205)), ("music", "Music Box", ("item", B + 206))]),
            ("Jumpscares", 5, [("toy_freddy", "Toy Freddy", ("loc", B + 2905)), ("toy_bonnie", "Toy Bonnie", ("loc", B + 2906)),
                               ("toy_chica", "Toy Chica", ("loc", B + 2907)), ("mangle", "Mangle", ("loc", B + 2908)),
                               ("puppet", "Marionnette", ("loc", B + 2911)),
                               ("freddy", "Freddy", ("loc", B + 2901)), ("bonnie", "Bonnie", ("loc", B + 2902)),
                               ("chica", "Chica", ("loc", B + 2903)), ("foxy", "Foxy", ("loc", B + 2904)),
                               ("golden", "Golden Freddy", ("loc", B + 2909))]),
            ("Bonus", 7, [("honk", "Honk", ("loc", B + 2912)), ("honk666", "666 Honks", ("loc", B + 2913))]),
        ]),
    "Five Nights at Freddy's 3": dict(
        short="FNAF 3", folder="fnaf3_moteur", script="fnaf3_ap_client.py",
        files=("fnaf3_ap_client.py", "fnaf_scanner.py", "fnaf_move_test.py"),
        sections=[
            ("Nuits", 7, _nights(3)[:5] + [("night6", "Nightmare", ("loc", B + 3060))]),
            ("Capacites", 7, [("monitor", "Tablette", ("item", B + 301)), ("audio", "Play Audio", ("item", B + 302)),
                              ("vent", "Conduits", ("item", B + 303)), ("reboot_audio", "Reboot Audio", ("item", B + 304)),
                              ("reboot_cams", "Reboot Cameras", ("item", B + 305)),
                              ("reboot_vent", "Reboot Ventil.", ("item", B + 306)),
                              ("reboot_all", "Reboot All", ("all", (B + 304, B + 305, B + 306)))]),
            ("Jumpscares", 5, [("springtrap", "Springtrap", ("loc", B + 3901)),
                               ("phantom_freddy", "Phantom Freddy", ("loc", B + 3902)),
                               ("phantom_chica", "Phantom Chica", ("loc", B + 3903)),
                               ("phantom_foxy", "Phantom Foxy", ("loc", B + 3904)),
                               ("phantom_bb", "Phantom BB", ("loc", B + 3905))]),
            ("Mini-jeux", 6, [("balloon_bb", "Ballon BB", ("loc", B + 3926)), ("cake_mangle", "Mangle", ("loc", B + 3921)), ("cake_chica", "Chica", ("loc", B + 3923)),
                            ("cake_bb", "Balloon Boy", ("loc", B + 3922)), ("cake_fredbear", "Fredbear", ("loc", B + 3924)),
                            ("cake_shadow", "Shadow Bonnie", ("loc", B + 3925))]),
            ("Bonus", 7, [("honk", "Honk", ("loc", B + 3911))]),
        ]),
    "Five Nights at Freddy's 4": dict(
        short="FNAF 4", folder="fnaf4_moteur", script="fnaf4_ap_client.py",
        files=("fnaf4_ap_client.py", "fnaf_scanner.py", "fnaf_move_test.py"),
        sections=[
            ("Nuits", 7, _nights(4)[:5] + [("night6", "Nuit 6", ("loc", B + 4060)),
                                          ("night7", "Nightmare", ("loc", B + 4070))]),
            ("Capacites", 5, [("door_l", "Porte G", ("item", B + 401)), ("door_r", "Porte D", ("item", B + 402)),
                              ("closet", "Placard", ("item", B + 403)), ("close", "Fermer", ("item", B + 404)),
                              ("torch", "Lampe", ("item", B + 405))]),
            ("Jumpscares", 4, [("freddy", "Freddy", ("loc", B + 4901)), ("bonnie", "Bonnie", ("loc", B + 4902)),
                               ("chica", "Chica", ("loc", B + 4903)), ("foxy", "Foxy", ("loc", B + 4904)),
                               ("cupcake", "Cupcake", ("loc", B + 4905)), ("fredbear", "Fredbear", ("loc", B + 4906)),
                               ("nightmare", "Nightmare", ("loc", B + 4907)), ("plushtrap", "Plushtrap", ("loc", B + 4908))]),
            ("Bonus", 7, [("plushtrap_win", "Plushtrap gagne", ("loc", B + 4921)), ("honk", "Honk", ("loc", B + 4911))]),
        ]),
}
G = GAMES[GAME_NAME]
SHORT = G["short"]


class FnafCommandProcessor(ClientCommandProcessor):
    def _cmd_moteur(self) -> bool:
        """Relance le moteur (verrous dans le jeu) en administrateur."""
        if isinstance(self.ctx, FnafContext):
            self.ctx.engine_started = False
            self.ctx.start_engine()
        return True


class FnafContext(CommonContext):
    game = GAME_NAME
    items_handling = 0b111
    command_processor = FnafCommandProcessor
    tags = {"AP", "Tracker"}          # la fenetre suit la partie ; c'est le moteur qui envoie les checks

    def __init__(self, server_address, password):
        super().__init__(server_address, password)
        self.engine_started = False
        self.slot_data: dict = {}

    async def server_auth(self, password_requested: bool = False):
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict):
        if cmd == "Connected":
            self.slot_data = args.get("slot_data") or {}
            self.start_engine()
            if self.ui is not None and getattr(self.ui, "tracker", None) is not None:
                from kivy.clock import Clock
                Clock.schedule_once(lambda _dt: self.ui.tracker.rebuild(), 0)
        if cmd in ("Connected", "ReceivedItems", "RoomUpdate"):
            self.refresh_tracker()

    # ------------------------------------------------------------ tracker
    def done(self, kind: str, ident: int) -> bool:
        if kind == "item":
            return any(it.item == ident for it in self.items_received)
        if kind == "all":          # case allumee quand TOUS ces objets sont recus (Reboot All)
            return all(self.done("item", i) for i in ident)
        return ident in self.checked_locations

    def shown(self, kind: str, ident: int) -> bool:
        """Case affichee ? Les checks absents de la partie (option desactivee, nuit apres l'objectif) sont caches."""
        if kind in ("item", "all"):
            return True
        every = set(self.missing_locations) | set(self.checked_locations)
        return not every or ident in every

    def refresh_tracker(self):
        ui = getattr(self, "ui", None)
        if ui is not None and getattr(ui, "tracker", None) is not None:
            from kivy.clock import Clock
            Clock.schedule_once(lambda _dt: ui.tracker.refresh(), 0)

    # ------------------------------------------------------------ moteur
    def start_engine(self):
        if self.engine_started:
            return
        if sys.platform != "win32":
            logger.info("Le moteur %s ne marche que sous Windows." % SHORT)
            return
        import Utils
        folder = Utils.user_path(G["folder"])
        os.makedirs(folder, exist_ok=True)
        for name in G["files"]:
            data = pkgutil.get_data(__name__, "moteur/" + name)
            with open(os.path.join(folder, name), "wb") as f:
                f.write(data)
        address = (self.server_address or "").split("://")[-1].split("@")[-1]
        params = '"%s" --serveur "%s" --slot "%s" --mdp "%s" --parent %d' % (
            G["script"], address, self.auth or "", self.password or "", os.getpid())
        if run_as_admin("py", params, folder):
            self.engine_started = True
            logger.info("Moteur %s lance en administrateur (fenetre reduite dans la barre des taches). " % SHORT +
                        "Il bloque les capacites dans le jeu et envoie les checks.")
        else:
            logger.info("Le moteur %s n'a pas pu etre lance (refus de Windows, ou Python absent). " % SHORT +
                        "Tape /moteur pour reessayer.")

    # ------------------------------------------------------------ fenetre
    def make_gui(self):
        from kvui import GameManager
        from kivy.core.image import Image as CoreImage
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.gridlayout import GridLayout
        from kivy.uix.image import Image
        from kivy.uix.label import Label
        from kivy.uix.scrollview import ScrollView

        ctx = self

        def texture(name):
            data = pkgutil.get_data(__name__, "tracker/%s.png" % name)
            return CoreImage(io.BytesIO(data), ext="png").texture

        class Cell(BoxLayout):
            def __init__(self, img, text, what):
                super().__init__(orientation="vertical", size_hint=(None, None), size=(110, 130), padding=4)
                self.what = what
                self.pic = Image(texture=texture(img), fit_mode="contain")
                self.lab = Label(text=text, size_hint_y=None, height=20, font_size="12sp")
                self.add_widget(self.pic)
                self.add_widget(self.lab)

            def refresh(self):
                on = ctx.done(*self.what)
                self.pic.color = (1, 1, 1, 1) if on else (0.28, 0.28, 0.32, 1)
                self.lab.color = (1, 0.9, 0.3, 1) if on else (0.55, 0.55, 0.6, 1)

        class TrackerPanel(ScrollView):
            def __init__(self):
                super().__init__(do_scroll_x=False)
                self.box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=6, padding=8)
                self.box.bind(minimum_height=self.box.setter("height"))
                self.add_widget(self.box)
                self.cells = []
                self.rebuild()

            def rebuild(self):
                """Recree les sections avec seulement les cases qui existent dans la partie."""
                self.box.clear_widgets()
                self.cells = []
                for title, cols, entries in G["sections"]:
                    entries = [e for e in entries if ctx.shown(*e[2])]
                    if not entries:
                        continue
                    self.box.add_widget(Label(text="[b]%s[/b]" % title, markup=True, size_hint_y=None, height=28))
                    grid = GridLayout(cols=cols, size_hint=(None, None), spacing=4)
                    grid.bind(minimum_height=grid.setter("height"), minimum_width=grid.setter("width"))
                    for img, text, what in entries:
                        c = Cell(img, text, what)
                        self.cells.append(c)
                        grid.add_widget(c)
                    self.box.add_widget(grid)
                self.refresh()

            def refresh(self):
                for c in self.cells:
                    c.refresh()

        class FnafManager(GameManager):
            logging_pairs = [("Client", "Archipelago")]
            base_title = "%s Client | Archipelago" % SHORT

            def build(self):
                container = super().build()
                self.tracker = TrackerPanel()
                self.add_client_tab("Tracker", self.tracker)
                return container

        return FnafManager


def run_as_admin(exe: str, params: str, cwd: str) -> bool:
    """Lance exe en administrateur (Windows demande l'accord), fenetre reduite."""
    import ctypes
    from ctypes import wintypes

    class SHELLEXECUTEINFOW(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
                    ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
                    ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
                    ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE)]
    info = SHELLEXECUTEINFOW()
    info.cbSize = ctypes.sizeof(info)
    info.fMask = 0x00000040                      # SEE_MASK_NOCLOSEPROCESS
    info.lpVerb = "runas"
    info.lpFile = exe
    info.lpParameters = params
    info.lpDirectory = cwd
    info.nShow = 7                               # SW_SHOWMINNOACTIVE : reduite, sans voler le focus
    try:
        return bool(ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(info)))
    except Exception:
        return False


async def main(args):
    ctx = FnafContext(args.connect, args.password)
    ctx.auth = args.name
    ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
    if gui_enabled:
        ctx.run_gui()
    ctx.run_cli()
    await ctx.exit_event.wait()
    await ctx.shutdown()


def launch(*launch_args: str):
    parser = get_base_parser(description="Client %s pour Archipelago." % SHORT)
    parser.add_argument("--name", default=None, help="Nom du slot.")
    parser.add_argument("url", nargs="?", help="archipelago://nom:motdepasse@serveur:port")
    args = parser.parse_args(launch_args)
    args = handle_url_arg(args, parser=parser)
    asyncio.run(main(args))
