
"""Statistics dashboard powered by Pandas, NumPy and Matplotlib."""

from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from analytics.charts import (
    create_participation_chart,
    create_results_chart,
    create_score_by_game_chart,
)

from analytics.data_analyzer import DataAnalyzer


class StatisticsPage(ttk.Frame):
    def __init__(self, app):
        super().__init__(app)
        ttk.Label(self, text="Statistics", style="Title.TLabel").pack(pady=(4, 8))

        player_name = app.manager.player.name if app.manager else None
        self.analyzer = DataAnalyzer(app.scores.path, player_name=player_name)

        try:
            self.analyzer.load_data()
        except ValueError as problem:
            ttk.Label(
                self,
                text=f"Unable to read statistics: {problem}",
                foreground="#c62828",
                wraplength=650
            ).pack(pady=12)
            return

        summary = self.analyzer.summary()

        summary_frame = ttk.Frame(self, padding=(4, 2))
        summary_frame.pack(fill="x")

        cards = (
            ("Games played", summary["total_games"]),
            ("Total score", summary["total_score"]),
            ("Average score", f'{summary["average_score"]:.1f}'),
            ("Best score", f'{summary["best_score"]:g}'),
        )

        for title, value in cards:
            card = ttk.Frame(summary_frame, padding=5, relief="ridge")
            card.pack(side="left", expand=True, fill="x", padx=3)
            ttk.Label(card, text=title).pack()
            ttk.Label(card, text=str(value), font=("Segoe UI", 14, "bold")).pack()

        outcomes = (
            f'Wins: {summary["wins"]}    '
            f'Losses: {summary["losses"]}    '
            f'Draws: {summary["draws"]}    '
            f'Snake game overs: {summary["game_over"]}'
        )

        ttk.Label(self, text=outcomes).pack(pady=(4, 6))

        notebook = ttk.Notebook(self)
        notebook.pack(fill="both", expand=True, padx=4, pady=4)

        charts = (
            ("Average score", create_score_by_game_chart),
            ("Participation", create_participation_chart),
            ("Results", create_results_chart),
        )

        self.figures = []
        self.canvases = []

        for tab_name, factory in charts:
            tab = ttk.Frame(notebook)
            notebook.add(tab, text=tab_name)

            figure = factory(self.analyzer)
            canvas = FigureCanvasTkAgg(figure, master=tab)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)

            self.figures.append(figure)
            self.canvases.append(canvas)

        stats = self.analyzer.statistics_by_game()

        if not stats.empty:
            table_frame = ttk.Frame(self)
            table_frame.pack(fill="x", padx=4, pady=(0, 4))

            columns = ("game", "games_played", "average_score", "best_score")

            table = ttk.Treeview(
                table_frame,
                columns=columns,
                show="headings",
                height=min(4, len(stats))
            )

            headings = {
                "game": "Game",
                "games_played": "Played",
                "average_score": "Avg. score",
                "best_score": "Best score"
            }

            widths = {
                "game": 220,
                "games_played": 90,
                "average_score": 110,
                "best_score": 100
            }

            for column in columns:
                table.heading(column, text=headings[column])
                table.column(column, width=widths[column], anchor="center")

            for _, record in stats.iterrows():
                table.insert(
                    "",
                    "end",
                    values=(
                        record["game"],
                        int(record["games_played"]),
                        f'{record["average_score"]:.1f}',
                        f'{record["best_score"]:g}'
                    )
                )

            table.pack(fill="x")
