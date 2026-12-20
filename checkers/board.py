import pygame

from .constants import (BLUE, BOARD_BORDER, BOARD_WIDTH, COLS, DARK_SQUARE,
                        HEADER_HEIGHT, HEIGHT, LIGHT_SQUARE, RED, ROWS,
                        SQUARE_SIZE)
from .piece import Piece


class Board:

    def __init__(self):
        self.board = []
        self.red_left = self.blue_left = 12
        self.red_kings = self.blue_kings = 0
        self.create_board()

    def draw_squares(self, win):
        win.fill(LIGHT_SQUARE)
        # Draw board border
        pygame.draw.rect(
            win, BOARD_BORDER, (0, HEADER_HEIGHT, BOARD_WIDTH, HEIGHT - HEADER_HEIGHT), 3
        )

        for row in range(ROWS):
            for col in range(COLS):
                y = row * SQUARE_SIZE + HEADER_HEIGHT
                x = col * SQUARE_SIZE

                # Checkerboard pattern
                if (row + col) % 2 == 1:
                    pygame.draw.rect(win, DARK_SQUARE, (x, y, SQUARE_SIZE, SQUARE_SIZE))
                else:
                    pygame.draw.rect(
                        win, LIGHT_SQUARE, (x, y, SQUARE_SIZE, SQUARE_SIZE)
                    )

    def evaluate(self):
        """Static evaluation from Green's (BLUE) perspective."""
        score = 0.0
        for row in range(ROWS):
            for col in range(COLS):
                piece = self.board[row][col]
                if piece == 0:
                    continue
                sign = 1.0 if piece.color == BLUE else -1.0
                if piece.king:
                    value = 2.15
                else:
                    advance = (
                        row / (ROWS - 1)
                        if piece.color == BLUE
                        else (ROWS - 1 - row) / (ROWS - 1)
                    )
                    value = 1.0 + 0.32 * advance
                    home_row = ROWS - 1 if piece.color == BLUE else 0
                    if row == home_row:
                        value += 0.08
                center = 1.0 - abs(col - 3.5) / 3.5
                value += 0.10 * center
                score += sign * value
        # Small random-free tie-break nudges are already positional; keep
        # counters in the formula so mocked/partial boards still evaluate.
        return score + 0.01 * ((self.blue_left - self.red_left) + (self.blue_kings - self.red_kings))

    def get_all_pieces(self, color):
        pieces = []
        for row in self.board:
            for piece in row:
                if piece != 0 and piece.color == color:
                    pieces.append(piece)
        return pieces

    def move(self, piece, row, col):
        self.board[piece.row][piece.col], self.board[row][col] = (
            self.board[row][col],
            self.board[piece.row][piece.col],
        )
        piece.move(row, col)

        if not piece.king and (row == ROWS - 1 or row == 0):
            piece.make_king()
            if piece.color == BLUE:
                self.blue_kings += 1
            else:
                self.red_kings += 1

    def get_piece(self, row, col):
        return self.board[row][col]

    def create_board(self):
        for row in range(ROWS):
            self.board.append([])
            for col in range(COLS):
                if col % 2 == ((row + 1) % 2):
                    if row < 3:
                        self.board[row].append(Piece(row, col, BLUE))
                    elif row > 4:
                        self.board[row].append(Piece(row, col, RED))
                    else:
                        self.board[row].append(0)
                else:
                    self.board[row].append(0)

    def draw(self, win):
        self.draw_squares(win)
        for row in range(ROWS):
            for col in range(COLS):
                piece = self.board[row][col]
                if piece != 0:
                    piece.draw(win)

    def remove(self, pieces):
        for piece in pieces:
            if piece == 0:
                continue
            self.board[piece.row][piece.col] = 0
            if piece != 0:
                if piece.color == RED:
                    self.red_left -= 1
                else:
                    self.blue_left -= 1

    def winner(self):
        if self.red_left <= 0:
            return BLUE
        elif self.blue_left <= 0:
            return RED

        return None

    def has_valid_moves(self, color):
        return bool(self.get_moves_for_color(color))

    def has_capture(self, color):
        for piece in self.get_all_pieces(color):
            for skipped in self._compute_moves(piece).values():
                if skipped:
                    return True
        return False

    def get_moves_for_color(self, color):
        """Return [(piece, legal_moves)] for a color.

        Enforces mandatory captures and keeps only terminal multi-jump
        destinations, so each move is a complete legal turn (used by AI/search
        and legal-move checks). ``get_valid_moves`` keeps intermediate landings
        so the UI can show multi-jump steps one at a time.
        """
        pieces = self.get_all_pieces(color)
        computed = [(piece, self._compute_moves(piece)) for piece in pieces]
        captures_exist = any(
            skipped for _, moves in computed for skipped in moves.values()
        )
        result = []
        for piece, moves in computed:
            if captures_exist:
                moves = {pos: skipped for pos, skipped in moves.items() if skipped}
                moves = self._terminal_captures(moves)
            if moves:
                result.append((piece, moves))
        return result

    @staticmethod
    def _terminal_captures(moves):
        if len(moves) <= 1:
            return moves
        skipped_sets = {
            pos: frozenset(skipped) for pos, skipped in moves.items()
        }
        terminal = {}
        for pos, skipped in moves.items():
            own = skipped_sets[pos]
            if any(own < other for other in skipped_sets.values()):
                continue
            terminal[pos] = skipped
        return terminal

    def get_valid_moves(self, piece):
        moves = self._compute_moves(piece)
        if not moves:
            return {}
        if self.has_capture(piece.color):
            return {pos: skipped for pos, skipped in moves.items() if skipped}
        return moves

    def _compute_moves(self, piece):
        moves = {}
        left = piece.col - 1
        right = piece.col + 1
        row = piece.row

        if piece.color == RED or piece.king:
            moves.update(
                self._traverse_left(row - 1, max(row - 3, -1), -1, piece.color, left)
            )
            moves.update(
                self._traverse_right(row - 1, max(row - 3, -1), -1, piece.color, right)
            )
        if piece.color == BLUE or piece.king:
            moves.update(
                self._traverse_left(row + 1, min(row + 3, ROWS), 1, piece.color, left)
            )
            moves.update(
                self._traverse_right(row + 1, min(row + 3, ROWS), 1, piece.color, right)
            )

        return moves

    def _traverse_left(self, start, stop, step, color, left, skipped=None):
        skipped = skipped or []
        moves = {}
        last = []
        for r in range(start, stop, step):
            if left < 0:
                break

            current = self.board[r][left]
            if current == 0:
                if skipped and not last:
                    break
                elif skipped:
                    moves[(r, left)] = last + skipped
                else:
                    moves[(r, left)] = last

                if last:
                    if step == -1:
                        row = max(r - 3, 0)
                    else:
                        row = min(r + 3, ROWS)
                    moves.update(
                        self._traverse_left(
                            r + step,
                            row,
                            step,
                            color,
                            left - 1,
                            skipped=last + skipped,
                        )
                    )
                    moves.update(
                        self._traverse_right(
                            r + step,
                            row,
                            step,
                            color,
                            left + 1,
                            skipped=last + skipped,
                        )
                    )
                break
            elif current.color == color:
                break
            else:
                last = [current]

            left -= 1

        return moves

    def _traverse_right(self, start, stop, step, color, right, skipped=None):
        skipped = skipped or []
        moves = {}
        last = []
        for r in range(start, stop, step):
            if right >= COLS:
                break

            current = self.board[r][right]
            if current == 0:
                if skipped and not last:
                    break
                elif skipped:
                    moves[(r, right)] = last + skipped
                else:
                    moves[(r, right)] = last

                if last:
                    if step == -1:
                        row = max(r - 3, 0)
                    else:
                        row = min(r + 3, ROWS)
                    moves.update(
                        self._traverse_left(
                            r + step,
                            row,
                            step,
                            color,
                            right - 1,
                            skipped=last + skipped,
                        )
                    )
                    moves.update(
                        self._traverse_right(
                            r + step,
                            row,
                            step,
                            color,
                            right + 1,
                            skipped=last + skipped,
                        )
                    )
                break
            elif current.color == color:
                break
            else:
                last = [current]

            right += 1

        return moves
