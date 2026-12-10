from dataclasses import dataclass

from Options import Choice, DeathLink, OptionDict, OptionGroup, OptionSet, PerGameCommonOptions, Range, Toggle

from .data import LOGIC_LEVELS, THIS_GAME, TRAPS
from .data import ABILITY_NAME_TO_ID as _ABILITY_IDS

ABILITY_NAMES = sorted(_ABILITY_IDS)


class LastNight(Range):
    """
    Last night that counts as a check. Finishing it is your goal.
    5 = the normal game, 6 = also include the Nightmare night.
    """
    display_name = "Last Night"
    range_start = 2
    range_end = 6
    default = 5


class HourChecks(Toggle):
    """
    Adds a check for every hour survived (1 AM to 5 AM) in addition to the "night complete" check.
    Needs client 0.2.1 or newer (older clients cannot send them).
    """
    display_name = "Hour Checks"
    default = 0


class JumpscareChecks(Toggle):
    """
    Adds a check for being jumpscared by each animatronic. Dying on purpose is allowed!
    FNAF 1: Bonnie, Chica, Foxy, Freddy, and Freddy after a power outage (5 checks).
    FNAF 2: the 4 withered ones, the 3 toys, Mangle, Golden Freddy and the Puppet (10 checks).
    FNAF 3: Springtrap, Phantom Freddy, Phantom Chica, Phantom Foxy and Phantom BB (5 checks).
    FNAF 4: Nightmare Freddy, Bonnie, Chica, Foxy, Cupcake, Fredbear (night 5), Nightmare (night 7, 4 AM) and Plushtrap (lose the minigame).
    Tip: the Custom Night makes it quick.
    """
    display_name = "Jumpscare Checks"
    default = 1


class GoldenFreddyCheck(Toggle):
    """
    Adds a check for the secret Golden Freddy of the FNAF 1 Custom Night (set the AI levels to 1/9/8/7 and press Ready).
    The game closes by itself right after: this is how the client recognises it.
    Off by default because the Custom Night must already be unlocked in your save.
    """
    display_name = "Golden Freddy (1987) Check"
    default = 0


class HonkCheck(Toggle):
    """Adds a check for honking Freddy's nose (the poster in the FNAF 1 office, the plush nose in FNAF 2, the poster in the FNAF 3 office, the Freddy plush on the bed in FNAF 4 - needs the Flashlight)."""
    display_name = "Honk Check"
    default = 1


class CakeChecks(Toggle):
    """
    FNAF 3: adds a check for the balloon of BB's Air Adventure (night 1) and for each secret minigame
    cake given to a child (6 checks): Mangle's Quest, BB's Air Adventure, Chica's Party, Stage 01 and Shadow Bonnie.
    The client reads them from the game's save, in any order.
    """
    display_name = "Cake Checks"
    default = 1


class PlushtrapCheck(Toggle):
    """
    FNAF 4: adds a check for winning the Plushtrap minigame ("Fun with Plushtrap"), between two nights
    or from the Extra menu. Needs the Flashlight.
    """
    display_name = "Plushtrap Minigame Check"
    default = 1


class ProgressiveTools(Toggle):
    """
    FNAF 4 (normal mode, on by default): during night 1 your tools arrive with the hours:
    1 AM = Flashlight, 2 AM = Left Door, 3 AM = Right Door, 4 AM = Close Doors. Needs hour_checks.
    Turn it off for the hard mode: these tools can be anywhere, you may have to die (jumpscare checks) to get them.
    """
    display_name = "Night 1 Tools Over Time"
    default = 1


class JumpscareAbilities(Toggle):
    """
    Easier game (off by default): each jumpscare check holds one of your abilities (as many as possible),
    so getting caught on purpose always gives you something useful. Needs 'jumpscare_checks'.
    """
    display_name = "Jumpscare Abilities"
    default = 0


class Honk666Check(Toggle):
    """
    HARDCORE CHALLENGE (off by default): adds a check for honking Freddy's nose 666 times in FNAF 2.
    The client counts every honk, even across several sessions.
    """
    display_name = "FNAF 2: 666 Honks (hardcore)"
    default = 0


class LogicDifficulty(Choice):
    """
    How many abilities the generator assumes you need to survive each night.
    strict:   every ability is required from Night 2 (safest).
    normal:   doors from Night 2, camera from Night 3, everything from Night 4.
    reckless: you accept to play with few tools; the generator expects fewer items before each night.
    Without hour checks, night N only asks for N-1 abilities, and ANY of them will do
    (the first ability you get is not always the same one).
    """
    display_name = "Logic Difficulty"
    option_strict = 0
    option_normal = 1
    option_reckless = 2
    default = option_normal


class StartingAbilities(Range):
    """Number of randomly chosen abilities you start with (so the first nights are less frustrating)."""
    display_name = "Starting Abilities"
    range_start = 0
    range_end = 6
    default = 0


class TrapPercentage(Range):
    """Percentage of filler items that are replaced by traps."""
    display_name = "Trap Percentage"
    range_start = 0
    range_end = 100
    default = 20


class BatteryPacks(Toggle):
    """Battery Packs (bonus: cancels your next trap) can appear. Off = the filler is only Mr. Cupcake."""
    display_name = "Battery Packs"
    default = 1


class EnabledTraps(OptionSet):
    """
    Which traps can appear. Remove one from the list to disable it.
    Music Box Jam, Dead Flashlight and Mask Malfunction only appear if FNAF 2 is enabled.
    """
    display_name = "Enabled Traps"
    valid_keys = frozenset(TRAPS)
    default = frozenset(TRAPS)


class CustomLogic(OptionDict):
    """
    Custom logic (advanced): for each ability, the first night from which the generator expects you to have it.
    It replaces the Logic Difficulty preset for the abilities you list; the others follow the preset.
    0 = never required (you will play without it if needed). 1 = needed to finish Night 1.
    Example:
      custom_logic:
        "FNAF 4: Closet": 5
        "FNAF 4: Close Doors": 3
    Use the exact ability names (see the item list of the game).
    """
    display_name = "Custom Logic"
    valid_keys = frozenset(ABILITY_NAMES)
    default = {}


class TrapWeights(OptionDict):
    """
    Relative weight of each trap (0 = never). Traps not listed keep a weight of 50.
    Only the traps of "Enabled Traps" can appear. Example:
      trap_weights:
        Power Drain: 10
        Door Jam: 80
    """
    display_name = "Trap Weights"
    valid_keys = frozenset(TRAPS)
    default = {}


# 0.10.1 : versions "Options Creator" de custom_logic / trap_weights (une option par capacite / piege).
# Remplies par l'APWorld d'un seul jeu : nom de capacite/piege -> nom du champ d'option.
LOGIC_FIELDS: dict[str, str] = {}
WEIGHT_FIELDS: dict[str, str] = {}
LOGIC_NEVER = 9   # valeur "never" des options logic_* (0 = preset)


class TrapDuration(Choice):
    """How long traps block your abilities. short = half, long = double."""
    display_name = "Trap Duration"
    option_short = 0
    option_normal = 1
    option_long = 2
    default = option_normal


class BatteryPackPercentage(Range):
    """Percentage of non-trap filler that are Battery Packs (the rest is Mr. Cupcake). Needs Battery Packs on."""
    display_name = "Battery Pack Percentage"
    range_start = 0
    range_end = 100
    default = 70



# ---- 0.10.1 : generees par build_split ----
class LogicCameraMonitor(Choice):
    """
    Custom logic for Camera Monitor: from which night the generator expects you to have it.
    preset = follow Logic Difficulty. never = never required. night_1 = needed to finish Night 1
    (it will come early, or be given at the start).
    """
    display_name = "Logic: Camera Monitor"
    option_preset = 0
    option_night_1 = 1
    option_night_2 = 2
    option_night_3 = 3
    option_night_4 = 4
    option_night_5 = 5
    option_night_6 = 6
    option_never = 9
    default = 0

LOGIC_FIELDS['FNAF 3: Camera Monitor'] = "logic_camera_monitor"

class LogicAudioLure(Choice):
    """
    Custom logic for Audio Lure: from which night the generator expects you to have it.
    preset = follow Logic Difficulty. never = never required. night_1 = needed to finish Night 1
    (it will come early, or be given at the start).
    """
    display_name = "Logic: Audio Lure"
    option_preset = 0
    option_night_1 = 1
    option_night_2 = 2
    option_night_3 = 3
    option_night_4 = 4
    option_night_5 = 5
    option_night_6 = 6
    option_never = 9
    default = 0

LOGIC_FIELDS['FNAF 3: Audio Lure'] = "logic_audio_lure"

class LogicVentSeal(Choice):
    """
    Custom logic for Vent Seal: from which night the generator expects you to have it.
    preset = follow Logic Difficulty. never = never required. night_1 = needed to finish Night 1
    (it will come early, or be given at the start).
    """
    display_name = "Logic: Vent Seal"
    option_preset = 0
    option_night_1 = 1
    option_night_2 = 2
    option_night_3 = 3
    option_night_4 = 4
    option_night_5 = 5
    option_night_6 = 6
    option_never = 9
    default = 0

LOGIC_FIELDS['FNAF 3: Vent Seal'] = "logic_vent_seal"

class LogicRebootAudio(Choice):
    """
    Custom logic for Reboot Audio: from which night the generator expects you to have it.
    preset = follow Logic Difficulty. never = never required. night_1 = needed to finish Night 1
    (it will come early, or be given at the start).
    """
    display_name = "Logic: Reboot Audio"
    option_preset = 0
    option_night_1 = 1
    option_night_2 = 2
    option_night_3 = 3
    option_night_4 = 4
    option_night_5 = 5
    option_night_6 = 6
    option_never = 9
    default = 0

LOGIC_FIELDS['FNAF 3: Reboot Audio'] = "logic_reboot_audio"

class LogicRebootCameras(Choice):
    """
    Custom logic for Reboot Cameras: from which night the generator expects you to have it.
    preset = follow Logic Difficulty. never = never required. night_1 = needed to finish Night 1
    (it will come early, or be given at the start).
    """
    display_name = "Logic: Reboot Cameras"
    option_preset = 0
    option_night_1 = 1
    option_night_2 = 2
    option_night_3 = 3
    option_night_4 = 4
    option_night_5 = 5
    option_night_6 = 6
    option_never = 9
    default = 0

LOGIC_FIELDS['FNAF 3: Reboot Cameras'] = "logic_reboot_cameras"

class LogicRebootVentilation(Choice):
    """
    Custom logic for Reboot Ventilation: from which night the generator expects you to have it.
    preset = follow Logic Difficulty. never = never required. night_1 = needed to finish Night 1
    (it will come early, or be given at the start).
    """
    display_name = "Logic: Reboot Ventilation"
    option_preset = 0
    option_night_1 = 1
    option_night_2 = 2
    option_night_3 = 3
    option_night_4 = 4
    option_night_5 = 5
    option_night_6 = 6
    option_never = 9
    default = 0

LOGIC_FIELDS['FNAF 3: Reboot Ventilation'] = "logic_reboot_ventilation"

class WeightPowerDrain(Range):
    """Relative weight of the Power Drain trap (0 = never). Only used if it is in Enabled Traps."""
    display_name = "Weight: Power Drain"
    range_start = 0
    range_end = 100
    default = 50

WEIGHT_FIELDS['Power Drain'] = "weight_power_drain"

class WeightDoorJam(Range):
    """Relative weight of the Door Jam trap (0 = never). Only used if it is in Enabled Traps."""
    display_name = "Weight: Door Jam"
    range_start = 0
    range_end = 100
    default = 50

WEIGHT_FIELDS['Door Jam'] = "weight_door_jam"

class WeightBlackout(Range):
    """Relative weight of the Blackout trap (0 = never). Only used if it is in Enabled Traps."""
    display_name = "Weight: Blackout"
    range_start = 0
    range_end = 100
    default = 50

WEIGHT_FIELDS['Blackout'] = "weight_blackout"

class WeightStaticBurst(Range):
    """Relative weight of the Static Burst trap (0 = never). Only used if it is in Enabled Traps."""
    display_name = "Weight: Static Burst"
    range_start = 0
    range_end = 100
    default = 50

WEIGHT_FIELDS['Static Burst'] = "weight_static_burst"


@dataclass
class FnafOptions(PerGameCommonOptions):
    last_night: LastNight
    hour_checks: HourChecks
    jumpscare_checks: JumpscareChecks
    jumpscare_abilities: JumpscareAbilities
    honk_check: HonkCheck
    cake_checks: CakeChecks
    logic_difficulty: LogicDifficulty
    starting_abilities: StartingAbilities
    trap_percentage: TrapPercentage
    enabled_traps: EnabledTraps
    battery_packs: BatteryPacks
    trap_duration: TrapDuration
    battery_pack_percentage: BatteryPackPercentage
    death_link: DeathLink
    logic_camera_monitor: LogicCameraMonitor
    logic_audio_lure: LogicAudioLure
    logic_vent_seal: LogicVentSeal
    logic_reboot_audio: LogicRebootAudio
    logic_reboot_cameras: LogicRebootCameras
    logic_reboot_ventilation: LogicRebootVentilation
    weight_power_drain: WeightPowerDrain
    weight_door_jam: WeightDoorJam
    weight_blackout: WeightBlackout
    weight_static_burst: WeightStaticBurst


option_groups = [
    OptionGroup("Checks", [LastNight, HourChecks, JumpscareChecks, JumpscareAbilities, HonkCheck, CakeChecks]),
    OptionGroup("Difficulty", [LogicDifficulty, StartingAbilities]),
    OptionGroup("Custom Logic (advanced)", [LogicCameraMonitor, LogicAudioLure, LogicVentSeal, LogicRebootAudio, LogicRebootCameras, LogicRebootVentilation], start_collapsed=True),
    OptionGroup("Traps and DeathLink", [TrapPercentage, EnabledTraps, TrapDuration, BatteryPacks, BatteryPackPercentage, DeathLink]),
    OptionGroup("Trap Weights (advanced)", [WeightPowerDrain, WeightDoorJam, WeightBlackout, WeightStaticBurst], start_collapsed=True),
]

option_presets = {
    "relaxed": {"logic_difficulty": "strict", "starting_abilities": 2, "trap_percentage": 0, "death_link": False},
    "default": {},
    "brutal": {"logic_difficulty": "reckless", "starting_abilities": 0, "trap_percentage": 50, "death_link": True},
}

assert LOGIC_LEVELS == ("strict", "normal", "reckless")
