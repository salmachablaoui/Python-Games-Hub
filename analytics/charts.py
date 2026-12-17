
"""Matplotlib chart factories used by the Tkinter statistics dashboard."""

from matplotlib.figure import Figure


def _empty_figure(title, message="No game data available yet"):
    figure = Figure(figsize=(6.2, 3.6), tight_layout=True)
    axis = figure.add_subplot(111)
    axis.set_title(title)
    axis.text(0.5, 0.5, message, ha="center", va="center", transform=axis.transAxes)
    axis.set_xticks([])
    axis.set_yticks([])
    return figure


def create_score_by_game_chart(analyzer):
    """Create a bar chart of average score for each game."""
    stats = analyzer.statistics_by_game()

    if stats.empty:
        return _empty_figure("Average score by game")

    figure = Figure(figsize=(6.2, 3.6), tight_layout=True)
    axis = figure.add_subplot(111)
    axis.bar(stats["game"], stats["average_score"])
    axis.set_title("Average score by game")
    axis.set_xlabel("Game")
    axis.set_ylabel("Average score")
    axis.tick_params(axis="x", rotation=15)

    return figure


def create_participation_chart(analyzer):
    """Create a bar chart showing how often each game was played."""
    participation = analyzer.participation_by_game()

    if participation.empty:
        return _empty_figure("Games played by type")

    figure = Figure(figsize=(6.2, 3.6), tight_layout=True)
    axis = figure.add_subplot(111)
    axis.bar(participation.index, participation.values)
    axis.set_title("Games played by type")
    axis.set_xlabel("Game")
    axis.set_ylabel("Games played")
    axis.tick_params(axis="x", rotation=15)

    return figure


def create_results_chart(analyzer):
    """Create a bar chart of recorded outcomes (game_over stays separate)."""
    distribution = analyzer.results_distribution()

    if distribution.empty:
        return _empty_figure("Results distribution")

    figure = Figure(figsize=(6.2, 3.6), tight_layout=True)
    axis = figure.add_subplot(111)
    axis.bar(distribution.index, distribution.values)
    axis.set_title("Results distribution")
    axis.set_xlabel("Recorded result")
    axis.set_ylabel("Games")

    return figure
