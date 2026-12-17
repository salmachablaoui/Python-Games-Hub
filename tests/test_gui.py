import tempfile
import tkinter as tk
import unittest

from gui.main_window import GAMES, MainWindow
from gui.scoreboard_page import ScoreboardPage
from gui.statistics_page import StatisticsPage


class GuiSmokeTest(unittest.TestCase):
    def test_every_screen_opens(self):
        folder = tempfile.TemporaryDirectory()  # never touch real data
        self.addCleanup(folder.cleanup)
        try:
            app = MainWindow(data_dir=folder.name)
        except tk.TclError:
            self.skipTest("No display available")
        app.withdraw()
        try:
            app.set_player("Test")
            for key in GAMES:
                app.open_game(key)
                app.update()
            app.show(ScoreboardPage)
            app.show(StatisticsPage)
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
