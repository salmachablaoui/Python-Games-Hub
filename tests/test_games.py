import random
import unittest

from games.guess_number import GuessNumber
from games.rock_paper_scissors import RockPaperScissors
from games.snake import Snake
from games.tic_tac_toe import TicTacToe


def started(game):
    game.start_game()
    return game


class GuessTests(unittest.TestCase):
    def test_hints_and_win(self):
        game = started(GuessNumber())
        game.secret = 50
        self.assertEqual(game.play(10), "higher")
        self.assertEqual(game.play("90"), "lower")
        self.assertEqual(game.play(50), "correct")
        game.end_game(game.outcome)
        self.assertEqual(game.score, 80)

    def test_invalid_input_costs_nothing(self):
        game = started(GuessNumber())
        for value in ("abc", "", 0, 101, 2.5):
            with self.assertRaises(ValueError):
                game.play(value)
        self.assertEqual(game.attempts, 0)

    def test_loss(self):
        game = started(GuessNumber())
        game.secret = 100
        answers = [game.play(1) for _ in range(game.max_attempts)]
        self.assertEqual(answers[-1], "lost")
        self.assertEqual(game.calculate_score(), 0)


class RpsTests(unittest.TestCase):
    def test_match_lasts_five_rounds(self):
        game = started(RockPaperScissors(rng=random.Random(1)))
        for _ in range(5):
            game.play("rock")
        self.assertEqual(game.rounds, 5)
        self.assertIn(game.outcome, ("win", "loss", "draw"))
        with self.assertRaises(RuntimeError):
            game.play("rock")

    def test_invalid_choice(self):
        with self.assertRaises(ValueError):
            started(RockPaperScissors()).play("lizard")


class TicTacToeTests(unittest.TestCase):
    def test_player_wins(self):
        game = started(TicTacToe())
        game.board = ["X", "X", "", "O", "O", "", "", "", ""]
        self.assertEqual(game.play(2), "win")

    def test_computer_blocks(self):
        game = started(TicTacToe())
        game.board = ["X", "", "", "", "O", "", "", "", ""]
        game.play(1)
        self.assertEqual(game.board[2], "O")

    def test_draw(self):
        game = started(TicTacToe())
        game.board = ["X", "O", "X", "X", "O", "O", "O", "X", ""]
        self.assertEqual(game.play(8), "draw")

    def test_occupied_cell(self):
        game = started(TicTacToe())
        game.play(0)
        with self.assertRaises(ValueError):
            game.play(0)


class SnakeTests(unittest.TestCase):
    def test_eating_grows(self):
        game = started(Snake())
        game.food = (11, 10)
        self.assertTrue(game.step())
        self.assertEqual((len(game.body), game.food_eaten), (4, 1))

    def test_no_u_turn(self):
        game = started(Snake())
        game.play("left")
        game.step()
        self.assertEqual(game.direction, "right")

    def test_wall(self):
        game = started(Snake(width=8, height=8))
        for _ in range(10):
            game.step()
        self.assertEqual(game.outcome, "game_over")


if __name__ == "__main__":
    unittest.main()
