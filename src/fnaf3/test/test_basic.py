from test.bases import WorldTestBase

from ..data import GAME_NAME


class TestDefault(WorldTestBase):
    game = GAME_NAME


class TestEverything(WorldTestBase):
    game = GAME_NAME
    options = {"hour_checks": True, "last_night": 6, "trap_percentage": 50}


class TestShort(WorldTestBase):
    game = GAME_NAME
    options = {"last_night": 2, "jumpscare_checks": True, "hour_checks": True}
