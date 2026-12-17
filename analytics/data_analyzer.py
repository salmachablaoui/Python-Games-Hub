
"""Load and summarize the local player's game history with Pandas and NumPy."""

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED_COLUMNS = ("game_id", "player_name", "game", "played_at", "score", "result")
NUMERIC_COLUMNS = ("score", "duration_seconds", "attempts", "moves", "rounds")


class DataAnalyzer:
    """Analyze one local CSV history without changing its stored schema.

    Args:
        csv_path: Path to the existing scores.csv file.
        player_name: Optional exact player filter. The application supplies its
            current local player's name so statistics never mix profiles.
    """

    def __init__(self, csv_path, player_name=None):
        self.csv_path = Path(csv_path)
        self.player_name = player_name
        self._data = None

    def load_data(self):
        """Read, validate and clean history. Missing files are valid empty history.

        A non-empty CSV with missing required columns raises ValueError. Rows
        without a game, result or valid score are discarded; optional numeric
        fields and invalid dates become NaN/NaT rather than crashing analysis.
        """
        if not self.csv_path.exists() or self.csv_path.stat().st_size == 0:
            self._data = pd.DataFrame(columns=list(REQUIRED_COLUMNS) + list(NUMERIC_COLUMNS[1:]))
            self._data["played_at"] = pd.to_datetime(self._data["played_at"])
            return self._data.copy()

        try:
            frame = pd.read_csv(self.csv_path)
        except pd.errors.EmptyDataError:
            frame = pd.DataFrame()
        except (OSError, UnicodeDecodeError, pd.errors.ParserError) as exc:
            raise ValueError(f"Unable to read game history: {exc}") from exc

        if frame.empty and len(frame.columns) == 0:
            self._data = pd.DataFrame(columns=list(REQUIRED_COLUMNS) + list(NUMERIC_COLUMNS[1:]))
            self._data["played_at"] = pd.to_datetime(self._data["played_at"])
            return self._data.copy()

        missing = [column for column in REQUIRED_COLUMNS if column not in frame.columns]
        if missing:
            raise ValueError("CSV is missing required columns: " + ", ".join(missing))

        # Keep compatibility with the existing CSV schema; optional fields are
        # added in memory only when an older file does not contain them.
        for column in NUMERIC_COLUMNS[1:]:
            if column not in frame.columns:
                frame[column] = np.nan

        frame["score"] = pd.to_numeric(frame["score"], errors="coerce")

        for column in NUMERIC_COLUMNS[1:]:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")

        frame["played_at"] = pd.to_datetime(frame["played_at"], errors="coerce")

        for column in ("game_id", "player_name", "game", "result"):
            frame[column] = frame[column].fillna("").astype(str).str.strip()

        frame = frame.dropna(subset=["score"])
        frame = frame[(frame["game"] != "") & (frame["result"] != "")]

        if self.player_name is not None:
            frame = frame[frame["player_name"] == self.player_name]

        self._data = frame.sort_values("played_at", na_position="last").reset_index(drop=True)
        return self._data.copy()

    @property
    def data(self):
        """Return a clean copy, loading the CSV on first access."""
        if self._data is None:
            self.load_data()
        return self._data.copy()

    def summary(self):
        """Return overall indicators; game_over is deliberately not a loss."""
        data = self.data
        scores = data["score"].to_numpy(dtype=float) if not data.empty else np.array([], dtype=float)
        results = data["result"].str.lower() if not data.empty else pd.Series(dtype=str)

        return {
            "total_games": int(len(data)),
            "total_score": int(scores.sum()) if scores.size else 0,
            "average_score": float(np.mean(scores)) if scores.size else 0.0,
            "best_score": float(np.max(scores)) if scores.size else 0.0,
            "minimum_score": float(np.min(scores)) if scores.size else 0.0,
            "score_std": float(np.std(scores)) if scores.size else 0.0,
            "wins": int((results == "win").sum()),
            "losses": int((results == "loss").sum()),
            "draws": int((results == "draw").sum()),
            "game_over": int((results == "game_over").sum()),
        }

    def statistics_by_game(self):
        """Return game counts and score indicators grouped by game name."""
        data = self.data
        columns = [
            "game", "games_played", "total_score", "average_score",
            "best_score", "minimum_score", "score_std"
        ]

        if data.empty:
            return pd.DataFrame(columns=columns)

        grouped = data.groupby("game")["score"].agg(
            games_played="count",
            total_score="sum",
            average_score="mean",
            best_score="max",
            minimum_score="min",
            score_std="std"
        ).reset_index()

        grouped["score_std"] = grouped["score_std"].fillna(0.0)

        return grouped[columns].sort_values("game").reset_index(drop=True)

    def participation_by_game(self):
        """Return number of sessions per game."""
        data = self.data

        if data.empty:
            return pd.Series(dtype="int64", name="games_played")

        return data.groupby("game").size().sort_values(
            ascending=False
        ).rename("games_played")

    def results_distribution(self):
        """Count recorded outcomes, retaining Snake's game_over as its own class."""
        data = self.data

        if data.empty:
            return pd.Series(dtype="int64", name="games")

        return data["result"].str.lower().value_counts().sort_index().rename("games")
