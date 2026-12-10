from __future__ import annotations

from typing import TYPE_CHECKING

from BaseClasses import Item, ItemClassification

from .data import (ABILITIES, ABILITY_NAME_TO_ID, BONUS_BATTERY, FILLER_CUPCAKE, GAME_NAME,
                   SHARED_ITEM_NAME_TO_ID, TRAP_ONLY_FOR, TRAPS)

if TYPE_CHECKING:
    from .world import FnafWorld

ITEM_NAME_TO_ID: dict[str, int] = {**ABILITY_NAME_TO_ID, **SHARED_ITEM_NAME_TO_ID}

ITEM_NAME_GROUPS: dict[str, set[str]] = {
    "Abilities": set(ABILITY_NAME_TO_ID),
    "Traps": set(TRAPS),
    **{f"{game} abilities": {n for n, _o in ab.values()} for game, ab in ABILITIES.items()},
}


class FnafItem(Item):
    game = GAME_NAME


def classification_of(name: str) -> ItemClassification:
    if name in ABILITY_NAME_TO_ID:
        return ItemClassification.progression
    if name in TRAPS:
        return ItemClassification.trap
    if name == BONUS_BATTERY:
        return ItemClassification.useful
    return ItemClassification.filler


def random_filler_name(world: FnafWorld) -> str:
    games = set(world.enabled_games())
    traps = sorted(t for t in world.options.enabled_traps.value if TRAP_ONLY_FOR.get(t, None) in (None, *games))
    tw = dict(getattr(getattr(world.options, "trap_weights", None), "value", None) or {})
    from .options import WEIGHT_FIELDS
    for t, field in WEIGHT_FIELDS.items():   # 0.10.1 : une option par piege (Options Creator)
        opt = getattr(world.options, field, None)
        if opt is not None and t not in tw:
            tw[t] = int(getattr(opt, "value", 50))
    weights = [max(0, min(100, int(tw.get(t, 50)))) for t in traps]
    if traps and sum(weights) > 0 and world.random.randint(1, 100) <= world.options.trap_percentage.value:
        return world.random.choices(traps, weights=weights)[0]
    if not world.options.battery_packs:
        return FILLER_CUPCAKE
    pct = getattr(getattr(world.options, "battery_pack_percentage", None), "value", 70)
    pct = max(0, min(100, int(pct)))
    if pct <= 0:
        return FILLER_CUPCAKE
    return world.random.choices([BONUS_BATTERY, FILLER_CUPCAKE], weights=[pct, 100 - pct])[0]


def create_all_items(world: FnafWorld) -> None:
    pool: list[Item] = []
    abilities = [n for g in world.enabled_games() for n, _o in ABILITIES[g].values()]

    # Starting abilities: moved into the starting inventory instead of the pool.
    forced = list(getattr(world, "forced_start", []))
    rest = [a for a in abilities if a not in forced]
    n_start = min(world.options.starting_abilities.value, len(rest))
    starting = forced + world.random.sample(rest, n_start)
    for name in starting:
        world.push_precollected(world.create_item(name))
    pool += [world.create_item(n) for n in abilities if n not in starting]

    n_locations = len(world.multiworld.get_unfilled_locations(world.player))
    pool += [world.create_filler() for _ in range(n_locations - len(pool))]
    world.multiworld.itempool += pool
