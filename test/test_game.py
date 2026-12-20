import unittest

import pygame

from checkers.constants import BLUE, HEIGHT, RED, WIDTH
from checkers.game import Game
from checkers.piece import Piece


class TestGame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.font.init()

    def setUp(self):
        self.surface = pygame.Surface((WIDTH, HEIGHT))
        self.game = Game(self.surface)

    def _empty_game(self):
        self.game.board.board = [[0 for _ in range(8)] for _ in range(8)]
        self.game.board.red_left = self.game.board.blue_left = 0
        self.game.board.red_kings = self.game.board.blue_kings = 0
        self.game.turn = RED

    def test_move_switches_turn_records_history_and_undo_restores(self):
        piece = self.game.board.get_piece(5, 0)
        self.game.select(5, 0)
        self.assertEqual(self.game.selected, piece)
        self.assertIn((4, 1), self.game.valid_moves)

        self.assertTrue(self.game.select(4, 1))
        self.assertEqual(self.game.turn, BLUE)
        self.assertEqual(len(self.game.history), 1)
        self.assertEqual(self.game.board.get_piece(4, 1), piece)
        self.assertEqual(self.game.board.get_piece(5, 0), 0)

        self.assertTrue(self.game.undo())
        self.assertEqual(self.game.turn, RED)
        self.assertEqual(len(self.game.history), 0)
        self.assertEqual(self.game.board.get_piece(5, 0).col, 0)
        self.assertEqual(self.game.board.get_piece(4, 1), 0)

    def test_capture_chain_keeps_turn_until_sequence_completes(self):
        self._empty_game()
        red = Piece(6, 1, RED)
        blue1 = Piece(5, 2, BLUE)
        blue2 = Piece(3, 4, BLUE)
        self.game.board.board[6][1] = red
        self.game.board.board[5][2] = blue1
        self.game.board.board[3][4] = blue2
        self.game.board.red_left = 1
        self.game.board.blue_left = 2

        self.assertTrue(self.game.select(6, 1))
        self.assertIn((4, 3), self.game.valid_moves)
        self.assertTrue(self.game.select(4, 3))
        # Capture is mandatory to continue, turn stays with Purple.
        self.assertEqual(self.game.turn, RED)
        self.assertIs(self.game.must_continue, red)
        self.assertEqual(set(self.game.valid_moves.keys()), {(2, 5)})
        # Clicking another destination / piece is rejected while chaining.
        self.assertFalse(self.game.select(0, 0))
        # Let the move animation finish before continuing the chain.
        self.game.update_effects(0.5)

        self.assertTrue(self.game.select(2, 5))
        self.assertEqual(self.game.turn, BLUE)
        self.assertIsNone(self.game.must_continue)
        self.assertEqual(self.game.board.blue_left, 0)
        self.assertEqual(self.game.board.red_left, 1)
        result = self.game.result()
        self.assertIsNotNone(result)
        self.assertEqual(result["color"], "purple")
        self.assertEqual(result["title"], "Purple Wins!")

    def test_no_legal_moves_is_a_loss_not_a_draw(self):
        self._empty_game()
        self.game.board.board[0][0] = Piece(0, 0, RED)
        self.game.board.board[1][1] = Piece(1, 1, BLUE)
        self.game.board.red_left = 1
        self.game.board.blue_left = 1
        self.game.turn = RED
        result = self.game.result()
        self.assertIsNotNone(result)
        self.assertFalse(result["is_draw"])
        self.assertEqual(result["title"], "Green Wins!")

    def test_winner_checked_before_draw_when_all_pieces_captured(self):
        self.game.board.red_left = 0
        result = self.game.result()
        self.assertIsNotNone(result)
        self.assertEqual(result["title"], "Green Wins!")

    def test_halfmove_clock_draw(self):
        self.game.halfmove_clock = 80
        result = self.game.result()
        self.assertIsNotNone(result)
        self.assertTrue(result["is_draw"])
        self.assertEqual(result["title"], "Draw!")

    def test_starting_color_can_be_green(self):
        game = Game(self.surface, starting_color=BLUE)
        self.assertEqual(game.turn, BLUE)
        game.reset()
        self.assertEqual(game.turn, BLUE)

    def test_cpu_ai_move_updates_board_and_turn(self):
        self.game.turn = BLUE
        blue_piece = self.game.board.get_piece(2, 1)
        move = next(iter(self.game.board.get_valid_moves(blue_piece)))
        board_copy = __import__("copy").deepcopy(self.game.board)
        copied_piece = board_copy.get_piece(blue_piece.row, blue_piece.col)
        board_copy.move(copied_piece, move[0], move[1])
        self.assertTrue(self.game.ai_move(board_copy))
        self.assertEqual(self.game.turn, RED)
        self.assertEqual(self.game.board.get_piece(move[0], move[1]).color, BLUE)
        self.assertEqual(len(self.game.history), 1)


if __name__ == "__main__":
    unittest.main()
