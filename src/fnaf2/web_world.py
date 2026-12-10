from BaseClasses import Tutorial
from worlds.AutoWorld import WebWorld

from .data import GAME_NAME
from .options import option_groups, option_presets


class FnafWebWorld(WebWorld):
    game = GAME_NAME
    theme = "dirt"
    setup_en = Tutorial(
        "Multiworld Setup Guide",
        "How to set up Five Nights at Freddy's 2 for Archipelago.",
        "English",
        "setup_en.md",
        "setup/en",
        ["community"],
    )
    setup_fr = Tutorial(
        "Guide d'installation multiworld",
        "Comment configurer Five Nights at Freddy's 2 pour Archipelago.",
        "Français",
        "setup_fr.md",
        "setup/fr",
        ["community"],
    )
    tutorials = [setup_en, setup_fr]
    option_groups = option_groups
    options_presets = option_presets
