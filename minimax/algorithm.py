from copy import deepcopy

from checkers.board import Board
from checkers.constants import BLUE, RED


def minimax(position, depth, max_player, game, alpha=float("-inf"), beta=float("inf")):
    """Minimax with alpha-beta pruning.

    Returns (evaluation, best_board). Evaluations are from Green's (BLUE)
    perspective: BLUE maximizes, RED minimizes.
    """
    winner = position.winner()
    if winner is not None:
        if winner == BLUE:
            return 10000.0 + depth, position
        return -10000.0 - depth, position
    if depth <= 0:
        return position.evaluate(), position

    color = BLUE if max_player else RED
    moves = get_all_moves(position, color, game)
    if not moves:
        # No legal move is a loss for the side to move.
        if max_player:
            return -10000.0 - depth, position
        return 10000.0 + depth, position

    best_board = moves[0]
    if max_player:
        best_eval = float("-inf")
        for move in moves:
            evaluation = minimax(move, depth - 1, False, game, alpha, beta)[0]
            if evaluation > best_eval:
                best_eval = evaluation
                best_board = move
            alpha = max(alpha, best_eval)
            if beta <= alpha:
                break
        return best_eval, best_board
    else:
        best_eval = float("inf")
        for move in moves:
            evaluation = minimax(move, depth - 1, True, game, alpha, beta)[0]
            if evaluation < best_eval:
                best_eval = evaluation
                best_board = move
            beta = min(beta, best_eval)
            if beta <= alpha:
                break
        return best_eval, best_board


def simulate_move(piece, move, board, game, skip):
    board.move(piece, move[0], move[1])
    if skip:
        board.remove(skip)

    return board


def get_all_moves(board, color, game):
    if isinstance(board, Board):
        piece_moves = board.get_moves_for_color(color)
    else:
        piece_moves = [
            (piece, board.get_valid_moves(piece))
            for piece in board.get_all_pieces(color)
        ]

    # Search captures first for better alpha-beta cutoffs.
    ordered = []
    for piece, valid_moves in piece_moves:
        for move, skip in valid_moves.items():
            ordered.append((len(skip) if skip else 0, piece, move, skip))
    ordered.sort(key=lambda item: item[0], reverse=True)

    moves = []
    for _, piece, move, skip in ordered:
        temp_board = deepcopy(board)
        temp_piece = temp_board.get_piece(piece.row, piece.col)
        new_board = simulate_move(temp_piece, move, temp_board, game, skip)
        moves.append(new_board)

    return moves
