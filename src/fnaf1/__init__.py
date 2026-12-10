from .world import FnafWorld as FnafWorld


def launch_client(*args: str) -> None:
    from worlds.LauncherComponents import launch
    from .client import launch as client_launch
    launch(client_launch, name="FNAF 1 Client", args=args)


try:
    from worlds.LauncherComponents import Component, Type, components

    components.append(Component("FNAF 1 Client", func=launch_client, component_type=Type.CLIENT,
                                game_name="Five Nights at Freddy's", supports_uri=True,
                                description="Rejoindre une partie FNAF 1 : chat, onglet Tracker et verrous dans le jeu."))
except Exception:      # generation sans Launcher (serveur, tests)
    pass
