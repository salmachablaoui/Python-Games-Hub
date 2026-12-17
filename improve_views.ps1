# improve_views.ps1 - new design for Guess the Number and Rock Paper Scissors.
$ErrorActionPreference = 'Stop'
$views = Join-Path (Get-Location).Path 'gui\game_views'
if (-not (Test-Path -LiteralPath $views)) {
    Write-Host 'Run this script from the Python_Games_Hub folder.' -ForegroundColor Red
    exit 1
}
$utf8 = New-Object System.Text.UTF8Encoding($false)

$content = @'
import tkinter as tk

from gui.game_views.base_view import GameView

BG = "#f4f6fb"
BLUE, GREEN, ORANGE, RED = "#283593", "#2e7d32", "#ef6c00", "#c62828"


class GuessView(GameView):
    key = "guess"
    help_text = "Pick a level, type a number and press Enter."

    def __init__(self, app):
        super().__init__(app)
        levels = tk.Frame(self, background=BG)
        levels.pack(pady=4)
        self.level = tk.StringVar(value=self.game.difficulty)
        self.radios = []
        for name, (maximum, tries) in self.game.LEVELS.items():
            radio = tk.Radiobutton(levels, text=f"{name.title()}  1-{maximum}", value=name,
                                   variable=self.level, command=self.change_level, indicatoron=False,
                                   font=("Segoe UI", 13, "bold"), width=14, pady=8,
                                   background="white", selectcolor="#c5cae9", cursor="hand2")
            radio.pack(side="left", padx=4)
            self.radios.append(radio)

        self.banner = tk.Label(self, font=("Segoe UI", 20, "bold"), foreground="white",
                               background=BLUE, pady=14)
        self.banner.pack(fill="x", pady=10)

        row = tk.Frame(self, background=BG)
        row.pack(pady=4)
        self.entry = tk.Entry(row, font=("Segoe UI", 32, "bold"), width=6, justify="center",
                              relief="solid", borderwidth=2)
        self.entry.pack(side="left", padx=10)
        self.entry.bind("<Return>", self.guess)
        self.entry.focus()
        tk.Button(row, text="Guess", command=self.guess, font=("Segoe UI", 18, "bold"), width=8,
                  background=BLUE, foreground="white", cursor="hand2").pack(side="left", fill="y")

        self.range_label = tk.Label(self, font=("Segoe UI", 14), background=BG)
        self.range_label.pack(pady=(10, 2))
        self.tries_label = tk.Label(self, font=("Segoe UI", 20), foreground=BLUE, background=BG)
        self.tries_label.pack()
        tk.Label(self, text="Your guesses", font=("Segoe UI", 12, "bold"), background=BG).pack()
        self.history = tk.Frame(self, background=BG)
        self.history.pack(pady=4)
        self.start_level()

    def start_level(self):
        self.low, self.high = 1, self.game.maximum
        self.show_banner("Guess the secret number!", BLUE)
        self.show_progress()

    def show_banner(self, text, color):
        self.banner.config(text=text, background=color)

    def show_progress(self):
        left = self.game.max_attempts - self.game.attempts
        self.range_label.config(text=f"The number is between {self.low} and {self.high}")
        self.tries_label.config(text="\u25cf " * left + "\u25cb " * self.game.attempts)

    def change_level(self):
        self.game.set_difficulty(self.level.get())
        self.start_level()

    def guess(self, event=None):
        if self.game.outcome:
            return
        try:
            answer = self.game.play(self.entry.get())
        except ValueError as problem:
            self.show_banner(str(problem), RED)
            return
        number = int(self.entry.get())
        self.entry.delete(0, "end")
        for radio in self.radios:
            radio.config(state="disabled")
        secret = self.game.secret
        arrow = "\u2713" if number == secret else "\u2191" if number < secret else "\u2193"
        color = GREEN if number == secret else ORANGE
        tk.Label(self.history, text=f"{number} {arrow}", font=("Segoe UI", 12, "bold"),
                 foreground="white", background=color, width=5, pady=4).pack(side="left", padx=2)
        if number < secret:
            self.low = max(self.low, number + 1)
        elif number > secret:
            self.high = min(self.high, number - 1)
        else:
            self.low = self.high = secret
        self.show_progress()
        if answer == "correct":
            self.show_banner(f"Correct! It was {secret}", GREEN)
        elif answer == "lost":
            self.show_banner(f"No attempts left. It was {secret}", RED)
        else:
            self.show_banner("\u2191 Go HIGHER" if answer == "higher" else "\u2193 Go LOWER", ORANGE)
        self.check_over()
'@
[IO.File]::WriteAllText((Join-Path $views 'guess_view.py'), $content.Replace("`r`n", "`n") + "`n", $utf8)
Write-Host 'Updated: guess_view.py'

$content = @'
import tkinter as tk

from gui.game_views.base_view import GameView

BG = "#f4f6fb"
BLUE, GREEN, ORANGE, RED = "#283593", "#2e7d32", "#ef6c00", "#c62828"
ICONS = {"rock": "\u270a", "paper": "\u270b", "scissors": "\u270c"}


class RpsView(GameView):
    key = "rps"
    help_text = "Five rounds. Choose your move."

    def __init__(self, app):
        super().__init__(app)
        arena = tk.Frame(self, background=BG)
        arena.pack(fill="x")
        arena.columnconfigure((0, 2), weight=1, uniform="side")
        self.you = self.make_card(arena, 0, "YOU")
        tk.Label(arena, text="VS", font=("Segoe UI", 18, "bold"), background=BG).grid(row=0, column=1, padx=8)
        self.computer = self.make_card(arena, 2, "COMPUTER")

        self.banner = tk.Label(self, text="Choose rock, paper or scissors", pady=8,
                               font=("Segoe UI", 17, "bold"), foreground="white", background=BLUE)
        self.banner.pack(fill="x", pady=8)

        row = tk.Frame(self, background=BG)
        row.pack()
        self.buttons = []
        for choice in self.game.CHOICES:
            button = tk.Button(row, text=f"{ICONS[choice]}  {choice.title()}", width=11, pady=8,
                               font=("Segoe UI", 15, "bold"), background="white", cursor="hand2",
                               command=lambda c=choice: self.choose(c))
            button.pack(side="left", padx=6)
            self.buttons.append(button)

        rounds = tk.Frame(self, background=BG)
        rounds.pack(pady=8)
        self.chips = []
        for number in range(1, self.game.TOTAL_ROUNDS + 1):
            chip = tk.Label(rounds, text=f"Round {number}\n-", width=10, pady=4,
                            font=("Segoe UI", 11, "bold"), background="#dde1ee")
            chip.pack(side="left", padx=3)
            self.chips.append(chip)
        self.totals = tk.Label(self, font=("Segoe UI", 13), background=BG)
        self.totals.pack()
        self.show_totals()

    def make_card(self, parent, column, title):
        card = tk.Frame(parent, background="white", highlightthickness=5, highlightbackground="#dde1ee")
        card.grid(row=0, column=column, sticky="ew")
        tk.Label(card, text=title, font=("Segoe UI", 13, "bold"), background="white").pack()
        icon = tk.Label(card, text="?", font=("Segoe UI Symbol", 52), height=1, background="white")
        icon.pack()
        name = tk.Label(card, text="waiting", font=("Segoe UI", 13), background="white")
        name.pack()
        return card, icon, name

    def set_card(self, widgets, choice, color):
        card, icon, name = widgets
        card.config(highlightbackground=color)
        icon.config(text=ICONS[choice], foreground=color)
        name.config(text=choice.title())

    def show_totals(self):
        g = self.game
        self.totals.config(text=f"You {g.wins}  -  {g.losses} Computer     Draws: {g.draws}")

    def choose(self, choice):
        if self.game.outcome:
            return
        computer, result = self.game.play(choice)
        mine, theirs = {"win": (GREEN, RED), "loss": (RED, GREEN), "draw": (ORANGE, ORANGE)}[result]
        self.set_card(self.you, choice, mine)
        self.set_card(self.computer, computer, theirs)
        text = {"win": "You win this round!", "loss": "Computer wins this round", "draw": "Draw"}[result]
        self.banner.config(text=text, background=mine)
        chip = self.chips[self.game.rounds - 1]
        short = {"win": "WIN", "loss": "LOSS", "draw": "DRAW"}[result]
        chip.config(text=f"Round {self.game.rounds}\n{short}", background=mine, foreground="white")
        self.show_totals()
        if self.check_over():
            final, color = {"win": ("YOU WIN THE MATCH!", GREEN), "loss": ("COMPUTER WINS THE MATCH", RED),
                            "draw": ("THE MATCH IS A DRAW", ORANGE)}[self.game.outcome]
            self.banner.config(text=final, background=color)
            for button in self.buttons:
                button.config(state="disabled")
'@
[IO.File]::WriteAllText((Join-Path $views 'rps_view.py'), $content.Replace("`r`n", "`n") + "`n", $utf8)
Write-Host 'Updated: rps_view.py'


$ErrorActionPreference = 'Continue'
& .\.venv\Scripts\python.exe -m unittest discover -s tests -t .
exit $LASTEXITCODE
