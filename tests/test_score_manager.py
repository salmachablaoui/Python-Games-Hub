import tempfile
import unittest
from pathlib import Path

from core.player import Player
from data.profile_store import load_player, save_player
from data.score_manager import COLUMNS, ScoreManager


def record(score=10):
    row = dict.fromkeys(COLUMNS, "")
    row.update(game_id="1", player_name="Salma", game="Snake", score=score,
               result="game_over", duration_seconds=2.5)
    return row


class PersistenceTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.scores = ScoreManager(self.folder / "scores.csv")

    def test_missing_files(self):
        self.assertEqual(self.scores.load(), [])
        self.assertIsNone(load_player(self.folder / "player.json"))

    def test_save_and_load(self):
        self.scores.save_session(record(10))
        self.scores.save_session(record(20))
        self.assertEqual([r["score"] for r in self.scores.load()], [10, 20])

    def test_bad_row_is_skipped(self):
        self.scores.save_session(record())
        with open(self.scores.path, "a", encoding="utf-8") as file:
            file.write("broken,row\n")
        self.assertEqual(len(self.scores.load()), 1)

    def test_damaged_file_is_backed_up(self):
        self.scores.path.write_bytes(b"\xff\xfe not a csv")
        self.assertEqual(self.scores.load(), [])
        self.assertTrue(self.scores.save_session(record()))
        self.assertTrue((self.folder / "scores.csv.bak").exists())

    def test_profile(self):
        path = self.folder / "player.json"
        save_player(path, Player("Salma"))
        self.assertEqual(load_player(path).name, "Salma")
        path.write_text("{bad", encoding="utf-8")
        self.assertIsNone(load_player(path))
