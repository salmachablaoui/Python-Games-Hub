import unittest

from core.game import Game
from core.game_manager import GameManager
from core.player import Player


class DummyGame(Game):
    name = "Dummy"

    def play(self, value=None):
        return value

    def calculate_score(self):
        return 10


class FakeScores:
    def __init__(self):
        self.saved = []

    def save_session(self, record):
        self.saved.append(record)


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.scores = FakeScores()
        self.manager = GameManager(Player("Salma"), self.scores)
        self.manager.register("dummy", DummyGame)

    def test_player_name_is_cleaned(self):
        self.assertEqual(Player("  Salma ").name, "Salma")

    def test_invalid_names(self):
        for name in ("", "   ", None, "x" * 31):
            with self.assertRaises(ValueError):
                Player(name)

    def test_profile_round_trip(self):
        self.assertEqual(Player.from_dict(Player("Salma").to_dict()).name, "Salma")

    def test_finish_saves_one_record(self):
        self.manager.start("dummy")
        record = self.manager.finish("win")
        self.assertEqual(self.scores.saved, [record])
        self.assertEqual((record["score"], record["result"]), (10, "win"))
        self.assertEqual(record["attempts"], "")

    def test_cannot_finish_twice(self):
        self.manager.start("dummy")
        self.manager.finish("win")
        with self.assertRaises(RuntimeError):
            self.manager.finish("win")

    def test_unknown_game(self):
        with self.assertRaises(KeyError):
            self.manager.start("chess")


if __name__ == "__main__":
    unittest.main()
