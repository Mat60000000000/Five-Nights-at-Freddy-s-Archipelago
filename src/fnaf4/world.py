from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from BaseClasses import Location, LocationProgressType, Region
from Options import OptionError
from worlds.AutoWorld import World
from worlds.generic.Rules import set_rule

from . import items as fnaf_items
from .data import (THIS_GAME, ABILITIES, ABILITY_NAME_TO_ID, CAKE_GROUP, PLUSH_GROUP, PROG_TOOLS, EXTRA, FIRST_NIGHT, NIGHT1_DANGER, survive_any_of, GAME_NAME, GOLDEN_GROUP, HONK_GROUP, HONK666_GROUP, HOURS, JUMPSCARE_GROUP, LOGIC_LEVELS,
                   all_location_name_to_id, location_name, night_rule)
from .options import FnafOptions
from .web_world import FnafWebWorld

WORLD_VERSION = "0.10.1"


class FnafLocation(Location):
    game = GAME_NAME


class FnafWorld(World):
    """
    Five Nights at Freddy's 4: survive the night shifts at Freddy Fazbear's Pizza.
    In this randomizer your abilities (doors, lights, cameras...) are items scattered around the multiworld.
    You cannot use a door or a light until you receive the matching item, and the block is applied inside the game.
    """
    game = GAME_NAME
    web = FnafWebWorld()
    options_dataclass = FnafOptions
    options: FnafOptions
    topology_present = False

    item_name_to_id = fnaf_items.ITEM_NAME_TO_ID
    location_name_to_id = all_location_name_to_id()
    item_name_groups = fnaf_items.ITEM_NAME_GROUPS

    # ------------------------------------------------------------------ helpers
    def enabled_games(self) -> list[str]:
        return [THIS_GAME]

    def last_night(self, game: str) -> int:
        return self.options.last_night.value

    def logic_level(self) -> str:
        return LOGIC_LEVELS[self.options.logic_difficulty.value]

    def hours(self) -> tuple[int, ...]:
        return HOURS if self.options.hour_checks else ()

    def extra_groups(self) -> set[str]:
        groups = set()
        if self.options.jumpscare_checks:
            groups.add(JUMPSCARE_GROUP)
        if getattr(self.options, "golden_freddy_check", 0):
            groups.add(GOLDEN_GROUP)
        if getattr(self.options, "honk_check", 0):
            groups.add(HONK_GROUP)
        if getattr(self.options, "honk666_check", 0):
            groups.add(HONK666_GROUP)
        if getattr(self.options, "cake_checks", 0):
            groups.add(CAKE_GROUP)
        if getattr(self.options, "plushtrap_check", 0):
            groups.add(PLUSH_GROUP)
        return groups

    def extras(self, game: str) -> list[tuple[str, tuple[str, ...], str]]:
        """(location name, abilities needed, key) of the enabled extra checks of `game`."""
        groups = self.extra_groups()
        return [(name, req, key) for key, (name, _off, grp, req) in EXTRA.get(game, {}).items() if grp in groups]

    def custom(self, game: str) -> dict[str, int]:
        """Option custom_logic (0.10) : capacite -> premiere nuit ou elle est exigee (0 = jamais)."""
        raw = dict(getattr(getattr(self.options, "custom_logic", None), "value", None) or {})
        names = {n for n, _o in ABILITIES.get(game, {}).values()}
        res = {}
        for k, v in raw.items():
            if k in names:
                try:
                    res[k] = max(0, min(8, int(v)))
                except (TypeError, ValueError):
                    pass
        # 0.10.1 : une option par capacite (Options Creator). preset = 0, never = LOGIC_NEVER, sinon la nuit.
        from .options import LOGIC_FIELDS, LOGIC_NEVER
        for k, field in LOGIC_FIELDS.items():
            opt = getattr(self.options, field, None)
            v = int(getattr(opt, "value", 0) or 0)
            if k in names and v:
                res[k] = 0 if v >= LOGIC_NEVER else max(1, min(8, v))
        return res

    def required_for(self, game: str, night: int, hour: int) -> tuple[tuple[str, ...], int]:
        """(pool, count). Early hours of a night only need what the previous night needed."""
        level = self.logic_level()
        gradual = not self.options.hour_checks
        eff = night - 1 if hour in (1, 2) and night > 1 else night
        pool, count = night_rule(game, level, eff, gradual)
        cus = self.custom(game)
        if not cus:
            return pool, count
        if gradual:
            pool = tuple(a for a in pool if a not in cus or (cus[a] and eff >= cus[a]))
            return pool, min(count, len(pool))
        need = [a for a in pool if a not in cus or (cus[a] and eff >= cus[a])]
        need += [a for a, n in sorted(cus.items()) if n >= 2 and eff >= n and a not in need]
        return tuple(need), len(need)

    def progressive(self, game: str) -> bool:
        """0.9.2 : outils de la nuit 1 places sur les heures de la nuit 1 (option progressive_tools)."""
        return (game in PROG_TOOLS and bool(getattr(self.options, "progressive_tools", 0))
                and bool(self.options.hour_checks) and self.logic_level() != "reckless")

    def any_of(self, game: str, night: int, hour: int) -> tuple[tuple[str, ...], ...]:
        groups = survive_any_of(game, self.logic_level(), night, hour, self.progressive(game))
        cus = self.custom(game)
        if not cus:
            return groups
        # custom_logic : un groupe ne compte que si une de ses capacites est exigee a cette nuit
        groups = tuple(g for g in groups if any(a not in cus or (cus[a] and night >= cus[a]) for a in g))
        if night == 1 and (hour == 0 or hour >= 2):
            groups += tuple((a,) for a, n in sorted(cus.items()) if n == 1 and (a,) not in groups)
        return groups

    def set_night_rule(self, loc, rule: tuple[tuple[str, ...], int], any_of: tuple[tuple[str, ...], ...] = (),
                       also: tuple[str, ...] = ()) -> None:
        """rule = (pool, count) ; any_of = au moins un objet de chaque groupe ; also = tous ces objets."""
        pool, count = rule
        if count <= 0 and not any_of and not also:
            return

        def ok(state, p=pool, c=count, a=any_of, al=also):
            if al and not state.has_all(al, self.player):
                return False
            for grp in a:
                if not state.has_any(grp, self.player):
                    return False
            if c <= 0:
                return True
            return state.has_all(p, self.player) if c >= len(p) else state.has_from_list(p, self.player, c)
        set_rule(loc, ok)

    # --------------------------------------------------------------- generation
    def generate_early(self) -> None:
        # checks exclus (animatronique qui n'arrive qu'apres la derniere nuit) : ne comptent pas
        n_locations = sum((self.last_night(g)) * (1 + len(self.hours()))
                          + sum(1 for _n, _r, k in self.extras(g)
                                if FIRST_NIGHT.get(g, {}).get(k, 1) <= self.last_night(g))
                          for g in self.enabled_games())
        n_items = sum(len(ABILITIES[g]) for g in self.enabled_games()) - self.options.starting_abilities.value
        if n_items > n_locations:
            raise OptionError(
                f"{self.player_name}: only {n_locations} checks for {n_items} abilities. "
                "Enable 'hour_checks' or the extra checks, raise the last night, or raise 'starting_abilities'."
            )
        # 0.4.1 : un objet qui protege de la nuit 1 (porte gauche ou moniteur / masque) doit arriver TOT,
        # dans un check faisable sans rien. S'il n'y en a aucun, il est donne au depart.
        self.forced_start: list[str] = []
        # 0.7.4 : FNAF 3 - presque tout (nuit 2, gateaux) demande la tablette : elle arrive tot (sphere 1)
        if "FNAF 3" in self.enabled_games() and not self.options.starting_abilities.value:
            tab = ABILITIES["FNAF 3"]["monitor"][0]
            self.multiworld.local_early_items[self.player][tab] = \
                self.multiworld.local_early_items[self.player].get(tab, 0) + 1
        for g in self.enabled_games():
            if not survive_any_of(g, self.logic_level(), 1, 0) or self.progressive(g):
                continue
            used = 0
            first_hour = min(h for h, _a in NIGHT1_DANGER[g])      # checks faisables sans rien (sphere 1)
            free = (len([h for h in self.hours() if h < first_hour])
                    + sum(1 for _n, r, k in self.extras(g) if not r and FIRST_NIGHT.get(g, {}).get(k, 1) <= 1))
            for _from_hour, any_of in sorted(NIGHT1_DANGER[g]):
                pick = self.random.choice(any_of)
                if free - used <= 0:
                    self.forced_start.append(pick)
                else:
                    used += 1
                    self.multiworld.local_early_items[self.player][pick] = \
                        self.multiworld.local_early_items[self.player].get(pick, 0) + 1
        # 0.10 : custom_logic = 1 (exigee des la nuit 1) -> objet tot, ou donne au depart s'il n'y a pas de place
        for g in self.enabled_games():
            want = [a for a, n in sorted(self.custom(g).items()) if n == 1]
            if not want:
                continue
            early = self.multiworld.local_early_items[self.player]
            free = (len([h for h in self.hours() if h < 2])
                    + sum(1 for _n, r, k in self.extras(g) if not r and FIRST_NIGHT.get(g, {}).get(k, 1) <= 1))
            free -= sum(n for name, n in early.items() if name in {x for x, _o in ABILITIES[g].values()})
            for a in want:
                if a in early or a in self.forced_start:
                    continue
                if free > 0:
                    early[a] = 1; free -= 1
                else:
                    self.forced_start.append(a)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        for game in self.enabled_games():
            region = Region(game, self.player, self.multiworld)
            self.multiworld.regions.append(region)
            menu.connect(region, f"Menu to {game}")
            for night in range(1, self.last_night(game) + 1):
                for hour in (*self.hours(), 0):
                    name = location_name(game, night, hour)
                    loc = FnafLocation(self.player, name, self.location_name_to_id[name], region)
                    self.set_night_rule(loc, self.required_for(game, night, hour), self.any_of(game, night, hour))
                    region.locations.append(loc)
            for name, req, key in self.extras(game):
                loc = FnafLocation(self.player, name, self.location_name_to_id[name], region)
                first = FIRST_NIGHT.get(game, {}).get(key, 1)
                if first > 1:      # il faut pouvoir finir la nuit d'avant
                    self.set_night_rule(loc, self.required_for(game, first - 1, 0), self.any_of(game, first - 1, 0), req)
                else:
                    self.set_night_rule(loc, ((), 0), (), req)
                if first > self.last_night(game):
                    loc.progress_type = LocationProgressType.EXCLUDED     # animatronique trop tardif
                region.locations.append(loc)
            # Event location used for the goal of this game.
            goal_loc = FnafLocation(self.player, f"{game}: Final Night Cleared", None, region)
            self.set_night_rule(goal_loc, self.required_for(game, self.last_night(game), 0),
                                self.any_of(game, self.last_night(game), 0))
            goal_loc.place_locked_item(fnaf_items.FnafItem(f"{game} Cleared", fnaf_items.ItemClassification.progression,
                                                           None, self.player))
            region.locations.append(goal_loc)

    def create_items(self) -> None:
        fnaf_items.create_all_items(self)
        for game in self.enabled_games():
            if self.progressive(game):
                self.lock_progressive_tools(game)
        if getattr(self.options, "jumpscare_abilities", 0) and self.options.jumpscare_checks:
            self.lock_jumpscare_abilities()

    def lock_progressive_tools(self, game: str) -> None:
        """Nuit 1 : lampe a 1 AM, porte gauche a 2 AM, porte droite a 3 AM, fermer a 4 AM (si pas deja recus au depart)."""
        for hour, name in PROG_TOOLS[game]:
            it = next((i for i in self.multiworld.itempool if i.player == self.player and i.name == name), None)
            if it is None:
                continue                      # capacite de depart
            loc = self.multiworld.get_location(location_name(game, 1, hour), self.player)
            self.multiworld.itempool.remove(it)
            loc.place_locked_item(it)

    def lock_jumpscare_abilities(self) -> None:
        """Option (idee de M, 9/12) : chaque check de jumpscare contient une capacite (autant que possible).
        Tirage au hasard, verifie : une capacite n'est jamais cachee derriere elle-meme (directement ou en chaine)."""
        class _Have:
            def __init__(self, have): self.h = have
            def has(self, it, _p, n=1): return it in self.h
            def has_all(self, its, _p): return all(i in self.h for i in its)
            def has_any(self, its, _p): return any(i in self.h for i in its)
            def has_from_list(self, its, _p, n): return sum(1 for i in its if i in self.h) >= n
        js_names = {name for g in self.enabled_games() for name, _o, grp, _r in EXTRA.get(g, {}).values()
                    if grp == JUMPSCARE_GROUP}
        locs = [l for r in self.multiworld.regions for l in r.locations
                if l.player == self.player and l.name in js_names and l.item is None
                and l.progress_type != LocationProgressType.EXCLUDED]
        early = set(self.multiworld.local_early_items[self.player])
        pool = [i for i in self.multiworld.itempool if i.player == self.player
                and i.name in ABILITY_NAME_TO_ID and i.name not in early]
        pre = {i.name for i in getattr(self.multiworld, "precollected_items", {}).get(self.player, [])}
        # les objets "tot" (local_early_items) ont besoin de checks faisables sans rien : on leur en laisse assez
        reserve = sum(self.multiworld.local_early_items[self.player].values())
        free0 = [l for r in self.multiworld.regions for l in r.locations if l.player == self.player
                 and l.address is not None and l.item is None and l.access_rule(_Have(set(pre)))]
        max0 = max(0, len(free0) - reserve)
        n = min(len(locs), len(pool))
        for _attempt in range(200):
            self.random.shuffle(locs); self.random.shuffle(pool)
            chosen, used0 = [], 0
            for l in locs:
                if len(chosen) == n:
                    break
                if l in free0:
                    if used0 >= max0:
                        continue
                    used0 += 1
                chosen.append(l)
            pairs = list(zip(chosen, pool[:len(chosen)]))
            locked = {it.name for _l, it in pairs}
            have = pre | {i.name for i in self.multiworld.itempool if i.player == self.player
                          and i.name in ABILITY_NAME_TO_ID and i.name not in locked}
            todo = list(pairs); grow = True
            while todo and grow:
                grow = False
                for l, it in list(todo):
                    if l.access_rule(_Have(have)):
                        have.add(it.name); todo.remove((l, it)); grow = True
            if not todo:
                for l, it in pairs:
                    self.multiworld.itempool.remove(it)
                    l.place_locked_item(it)
                return
            n = max(0, n - (1 if _attempt % 20 == 19 else 0))      # trop serre : une capacite de moins

    def set_rules(self) -> None:
        cleared = tuple(f"{g} Cleared" for g in self.enabled_games())
        self.multiworld.completion_condition[self.player] = lambda state: state.has_all(cleared, self.player)

    def create_item(self, name: str) -> fnaf_items.FnafItem:
        return fnaf_items.FnafItem(name, fnaf_items.classification_of(name), self.item_name_to_id[name], self.player)

    def get_filler_item_name(self) -> str:
        return fnaf_items.random_filler_name(self)

    def fill_slot_data(self) -> Mapping[str, Any]:
        return {
            "world_version": WORLD_VERSION,
            "seed_name": self.multiworld.seed_name,
            "enabled_games": self.enabled_games(),
            "last_night": {g: self.last_night(g) for g in self.enabled_games()},
            "hour_checks": bool(self.options.hour_checks),
            "jumpscare_checks": bool(self.options.jumpscare_checks),
            "golden_freddy_check": bool(getattr(self.options, "golden_freddy_check", 0)),
            "honk_check": bool(getattr(self.options, "honk_check", 0)),
            "honk666_check": bool(getattr(self.options, "honk666_check", 0)),
            "logic_difficulty": self.logic_level(),
            "death_link": bool(self.options.death_link),
            "enabled_traps": sorted(self.options.enabled_traps.value),
            "battery_packs": bool(self.options.battery_packs),
            "trap_duration": {0: 0.5, 1: 1.0, 2: 2.0}.get(
                getattr(getattr(self.options, "trap_duration", None), "value", 1), 1.0),
        }
