# Five Nights at Freddy's – Archipelago

*[Version française](README_FR.md)*

[Archipelago](https://archipelago.gg) worlds and clients for **Five Nights at Freddy's 1, 2, 3 and 4** (Steam versions).

Your abilities (doors, lights, cameras, mask…) are shuffled into the multiworld. Until you receive one, the
client **blocks it inside the game**. There is no mod and no game file is changed: the client reads the game's memory and filters
your mouse and keyboard. Checks (nights, hours, jumpscares, extras) are sent automatically.

## Games

| Game | APWorld | Abilities (items) | Extra checks (options) | `last_night` |
|---|---|---|---|---|
| FNAF 1 | `fnaf1.apworld` | Left Door, Right Door, Left Light, Right Light, Camera Monitor | jumpscares (Bonnie, Chica, Foxy, Freddy, Freddy after a power outage), Golden Freddy (Custom Night 1/9/8/7), honking Freddy's nose on the office poster | 2 to 6 (6 = Night 6) |
| FNAF 2 | `fnaf2.apworld` | Freddy Mask, Camera Monitor, Flashlight, Left Vent Light, Right Vent Light, Music Box | the 10 jumpscares (4 withered, 3 toys, Mangle, Golden Freddy, the Puppet), honking the nose, and the hardcore 666 honks | 2 to 6 (6 = Night 6) |
| FNAF 3 | `fnaf3.apworld` | Camera Monitor, Audio Lure, Vent Seal, Reboot Audio, Reboot Cameras, Reboot Ventilation | jumpscares (Springtrap and the 4 phantoms), honking the nose, the minigame balloon and the 5 cakes | 2 to 6 (6 = the Nightmare night) |
| FNAF 4 | `fnaf4.apworld` | Left Door, Right Door, Closet, Close Doors (Shift), Flashlight (Ctrl) | jumpscares (Nightmare Freddy, Bonnie, Chica, Foxy, Cupcake, Fredbear, Nightmare, Plushtrap), honking Freddy's nose, winning Fun with Plushtrap | 2 to 7 (6 = Night 6, 7 = Nightmare) |

- **FNAF 1**: The Custom Night never counts as a story night.
- **FNAF 2**: Extra traps: Music Box Jam, Dead Flashlight, Mask Malfunction. The C + D + "+" cheat is blocked.
- **FNAF 4**: Option progressive_tools: on Night 1 your tools arrive hour by hour. The cheats menu is blocked.

Sister Location is **not supported** (yet).

## Requirements

- Windows
- The **Steam** versions of the games (you must own them; they are not included here)
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6 or newer
- [Python](https://www.python.org/downloads/) (tick "Add to PATH"), then: `py -m pip install numpy websockets`

## Installation

1. Download the `.apworld` files from the [Releases](../../releases) page.
2. Double-click each one, or copy them into the `custom_worlds` folder of Archipelago.
3. Create your YAML: Archipelago Launcher → **Options Creator**, or start from the files in [`yamls/`](yamls).
4. Generate the game locally (custom worlds are generated locally). You can then host it on archipelago.gg.

## Playing

1. Archipelago Launcher → **FNAF N Client** → connect to the room.
2. Windows asks to run the engine **as administrator**. Accept: it needs this to read the game and block inputs.
3. Launch the game and play. The client window has a **Tracker** tab.
4. If the engine did not start, type `/moteur` in the client.

## Options

- `last_night`, `hour_checks`, `jumpscare_checks`, `honk_check` and the game-specific extras.
- `logic_difficulty`: `strict` / `normal` / `reckless`. Sets how many abilities the logic expects for each night.
- `starting_abilities`: abilities you get at the start.
- **Custom Logic (advanced)**: one option per ability. `preset` follows `logic_difficulty`, `night_N` means it is required from night N, and `never` means it is never required.
- Traps: `trap_percentage`, `enabled_traps`, **Trap Weights (advanced)**, and `trap_duration` (`short`/`normal`/`long`).
  - Battery Pack: cancels your next trap. Controlled by `battery_packs` and `battery_pack_percentage`.
- `death_link`.

Very hard custom settings (few checks, many abilities required early) can make generation fail. Archipelago
will then show an error.

## Good to know

- **Antivirus**: the engine reads another program's memory and hooks the mouse and keyboard, and it runs as
  administrator. Some antivirus programs may flag it. The full source is in [`src/`](src).
- Cheats and secret shortcuts that would bypass a lock are blocked.
- Clicks outside the game window (second screen, other apps) are never blocked.
- Bugs and suggestions: open an [issue](../../issues) with the log file (`*_ap_log.txt`, in the `fnafN_moteur` folder of Archipelago).

## Credits

Made by Mat60, with help from Claude (Anthropic). Thanks to the testers!
Five Nights at Freddy's is © Scott Cawthon. This is a fan project, not affiliated with him.
