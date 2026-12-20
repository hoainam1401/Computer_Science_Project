import unittest

from checkers.board import Board
from checkers.constants import BLUE, RED
from checkers.piece import Piece


class TestBoard(unittest.TestCase):
    def setUp(self):
        self.board = Board()

    def test_initial_setup(self):
        blue_pieces = sum(
            1
            for row in self.board.board
            for piece in row
            if piece != 0 and piece.color == BLUE
        )
        red_pieces = sum(
            1
            for row in self.board.board
            for piece in row
            if piece != 0 and piece.color == RED
        )
        self.assertEqual(blue_pieces, 12)
        self.assertEqual(red_pieces, 12)

    def test_move_piece(self):
        piece = self.board.get_piece(2, 1)
        self.board.move(piece, 3, 2)
        self.assertEqual(self.board.get_piece(3, 2), piece)
        self.assertEqual(self.board.get_piece(2, 1), 0)

    def test_make_king(self):
        piece = self.board.get_piece(2, 1)
        self.board.move(piece, 0, 1)
        self.assertTrue(piece.king)

    def test_remove_piece(self):
        piece = self.board.get_piece(2, 1)
        self.board.remove([piece])
        self.assertEqual(self.board.get_piece(2, 1), 0)
        if piece.color == RED:
            self.assertEqual(self.board.red_left, 11)
        elif piece.color == BLUE:
            self.assertEqual(self.board.blue_left, 11)

    def test_winner(self):
        self.board.red_left = 0
        self.assertEqual(self.board.winner(), BLUE)
        self.board.blue_left = 0
        self.board.red_left = 12  # Reset red pieces
        self.assertEqual(self.board.winner(), RED)

    def test_valid_moves(self):
        piece = self.board.get_piece(2, 1)
        valid_moves = self.board.get_valid_moves(piece)
        expected_moves = {(3, 0): [], (3, 2): []}
        self.assertEqual(valid_moves, expected_moves)

    def test_has_valid_moves(self):
        # Test that pieces have valid moves at the start
        self.assertTrue(self.board.has_valid_moves(RED))
        self.assertTrue(self.board.has_valid_moves(BLUE))

    def test_no_valid_moves_draw(self):
        # Create a board with no valid moves for RED
        self.board.board = [[0 for _ in range(8)] for _ in range(8)]
        self.board.red_left = 1
        self.board.blue_left = 1
        # Place red piece in corner with no moves
        self.board.board[0][0] = Piece(0, 0, RED)
        # Place blue piece blocking
        self.board.board[1][1] = Piece(1, 1, BLUE)
        
        # Red piece in corner has no valid moves
        self.assertFalse(self.board.has_valid_moves(RED))

    def _empty_board(self):
        board = Board()
        board.board = [[0 for _ in range(8)] for _ in range(8)]
        board.red_left = board.blue_left = 0
        board.red_kings = board.blue_kings = 0
        return board

    def test_mandatory_capture_filters_quiet_moves(self):
        board = self._empty_board()
        red = Piece(4, 3, RED)
        blue = Piece(3, 4, BLUE)
        board.board[4][3] = red
        board.board[3][4] = blue
        board.red_left = board.blue_left = 1

        moves = board.get_valid_moves(red)
        self.assertEqual(set(moves.keys()), {(2, 5)})
        self.assertEqual(moves[(2, 5)], [blue])

    def test_multi_jump_collects_every_captured_piece(self):
        board = self._empty_board()
        red = Piece(6, 1, RED)
        blue1 = Piece(5, 2, BLUE)
        blue2 = Piece(3, 4, BLUE)
        board.board[6][1] = red
        board.board[5][2] = blue1
        board.board[3][4] = blue2
        board.red_left = 1
        board.blue_left = 2

        moves = board.get_valid_moves(red)
        self.assertIn((2, 5), moves)
        self.assertEqual(set(moves[(2, 5)]), {blue1, blue2})

        # Legal-move generation for search/AI only yields completed chains.
        legal = board.get_moves_for_color(RED)
        self.assertEqual(len(legal), 1)
        legal_piece, legal_moves = legal[0]
        self.assertIs(legal_piece, red)
        self.assertEqual(set(legal_moves.keys()), {(2, 5)})
        self.assertEqual(len(legal_moves[(2, 5)]), 2)

    def test_king_promotion_counted_once(self):
        board = self._empty_board()
        blue = Piece(1, 1, BLUE)
        board.board[1][1] = blue
        board.blue_left = 1

        board.move(blue, 0, 2)
        self.assertTrue(blue.king)
        self.assertEqual(board.blue_kings, 1)

        board.move(blue, 0, 3)
        self.assertEqual(board.blue_kings, 1)


if __name__ == "__main__":
    unittest.main()
