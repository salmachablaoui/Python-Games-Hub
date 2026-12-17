"""Unit tests for the Pandas/NumPy analytics and Matplotlib chart factories."""

import tempfile
import unittest
from pathlib import Path

from analytics.charts import (
    create_participation_chart,
    create_results_chart,
    create_score_by_game_chart,
    create_score_progression_chart,
)
from analytics.data_analyzer import DataAnalyzer
from data.score_manager import COLUMNS


def make_record(game="Guess the Number", score=50, result="win", player="Salma",
                played_at="2026-12-17T10:00:00"):
    row = dict.fromkeys(COLUMNS, "")
    row.update(game_id="id-1", player_name=player, game=game, played_at=played_at,
               score=score, result=result, duration_seconds="12.5")
    return row


def write_csv(path, rows):
    import csv
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


class DataAnalyzerTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.path = self.folder / "scores.csv"

    def test_missing_file_returns_empty_summary(self):
        analyzer = DataAnalyzer(self.path)
        self.assertEqual(analyzer.summary()["total_games"], 0)
        self.assertTrue(analyzer.statistics_by_game().empty)

    def test_empty_csv_returns_empty_data(self):
        self.path.write_text("", encoding="utf-8")
        self.assertTrue(DataAnalyzer(self.path).load_data().empty)

    def test_missing_required_columns_raise_clear_error(self):
        self.path.write_text("game,score\nSnake,10\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            DataAnalyzer(self.path).load_data()

    def test_invalid_rows_are_removed_and_bad_optional_values_become_missing(self):
        rows = [make_record(score="not-a-number"), make_record(score=25)]
        rows[1]["duration_seconds"] = "unknown"
        write_csv(self.path, rows)
        data = DataAnalyzer(self.path).load_data()
        self.assertEqual(len(data), 1)
        self.assertTrue(data.iloc[0]["duration_seconds"] != data.iloc[0]["duration_seconds"])

    def test_player_filter_keeps_only_current_local_player(self):
        write_csv(self.path, [make_record(player="Salma"), make_record(player="Other", score=99)])
        analyzer = DataAnalyzer(self.path, player_name="Salma")
        self.assertEqual(analyzer.summary()["total_games"], 1)
        self.assertEqual(analyzer.summary()["best_score"], 50)

    def test_numpy_summary_and_group_statistics(self):
        write_csv(self.path, [
            make_record(game="Guess the Number", score=40),
            make_record(game="Guess the Number", score=60, result="loss"),
            make_record(game="Snake", score=10, result="game_over"),
        ])
        analyzer = DataAnalyzer(self.path, player_name="Salma")
        summary = analyzer.summary()
        self.assertEqual(summary["total_games"], 3)
        self.assertEqual(summary["total_score"], 110)
        self.assertAlmostEqual(summary["average_score"], 110 / 3)
        self.assertEqual(summary["wins"], 1)
        self.assertEqual(summary["losses"], 1)
        self.assertEqual(summary["game_over"], 1)  # Snake is not counted as a loss.
        stats = analyzer.statistics_by_game().set_index("game")
        self.assertEqual(int(stats.loc["Guess the Number", "games_played"]), 2)
        self.assertEqual(stats.loc["Guess the Number", "best_score"], 60)

    def test_progression_is_chronological_and_ignores_invalid_dates(self):
        rows = [make_record(score=20, played_at="2026-12-18"),
                make_record(score=10, played_at="2026-12-17"),
                make_record(score=5, played_at="bad-date")]
        write_csv(self.path, rows)
        progression = DataAnalyzer(self.path).score_progression()
        self.assertEqual(progression["score"].tolist(), [10, 20])

    def test_result_distribution_preserves_game_over_category(self):
        write_csv(self.path, [make_record(result="game_over"), make_record(result="win")])
        distribution = DataAnalyzer(self.path).results_distribution()
        self.assertEqual(int(distribution["game_over"]), 1)
        self.assertEqual(int(distribution["win"]), 1)


class ChartTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "scores.csv"

    def test_all_charts_generate_for_empty_history(self):
        analyzer = DataAnalyzer(self.path)
        factories = (create_score_by_game_chart, create_score_progression_chart,
                     create_participation_chart, create_results_chart)
        for factory in factories:
            with self.subTest(chart=factory.__name__):
                figure = factory(analyzer)
                self.assertEqual(len(figure.axes), 1)
                self.assertTrue(figure.axes[0].get_title())

    def test_all_charts_generate_for_real_records(self):
        write_csv(self.path, [make_record(), make_record(game="Snake", score=10,
                                                         result="game_over")])
        analyzer = DataAnalyzer(self.path)
        factories = (create_score_by_game_chart, create_score_progression_chart,
                     create_participation_chart, create_results_chart)
        for factory in factories:
            with self.subTest(chart=factory.__name__):
                figure = factory(analyzer)
                self.assertEqual(len(figure.axes), 1)
                self.assertGreater(len(figure.axes[0].patches) + len(figure.axes[0].lines), 0)


if __name__ == "__main__":
    unittest.main()
