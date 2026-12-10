from .world import FnafWorld as FnafWorld


def launch_client(*args: str) -> None:
    from worlds.LauncherComponents import launch
    from .client import launch as client_launch
    launch(client_launch, name="FNAF 2 Client", args=args)


try:
    from worlds.LauncherComponents import Component, Type, components

    components.append(Component("FNAF 2 Client", func=launch_client, component_type=Type.CLIENT,
                                game_name="Five Nights at Freddy's 2", supports_uri=True,
                                description="Rejoindre une partie FNAF 2 : chat, onglet Tracker et verrous dans le jeu."))
except Exception:      # generation sans Launcher (serveur, tests)
    pass
