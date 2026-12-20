import math
import random
from copy import deepcopy

import pygame

from checkers.board import Board

from .constants import (ACCENT, ACCENT_YELLOW, BACKGROUND, BLUE, BOARD_BG,
                        BOARD_BORDER, BOARD_WIDTH, CAPTURE_HINT, COLS,
                        CROWN_GOLD, DARK_SQUARE, GREEN_NAME, HEADER_BG,
                        HEADER_HEIGHT, HEIGHT, INK, LAST_MOVE, LIGHT_SQUARE,
                        MUTED_TEXT, PANEL_CREAM, PURPLE_NAME, RED, ROWS,
                        SELECTED_HIGHLIGHT, SIDEBAR_BG, SIDEBAR_BORDER,
                        SIDEBAR_CARD, SQUARE_SIZE, TEXT_COLOR, VALID_MOVE,
                        WARNING_COLOR, WIDTH)
from .effects import (FloatingText, Particle, Shockwave, ease_in_out_quad,
                      spawn_burst, vertical_gradient)
from .ui import color_name, draw_panel, draw_piece_icon, draw_text, font

DRAW_HALFMOVE_LIMIT = 80  # 40 full moves without a capture or promotion


def square_name(row, col):
    return f"{'abcdefgh'[col]}{ROWS - row}"


class Game:

    def __init__(self, win, sounds=None, starting_color=RED):
        self.win = win
        self.sounds = sounds
        self.starting_color = starting_color
        self.font_large = font(34, bold=True)
        self.font_medium = font(20, bold=True)
        self.font_small = font(14)
        self.header_bg = vertical_gradient(
            (BOARD_WIDTH, HEADER_HEIGHT), (32, 42, 88), (17, 22, 44)
        )
        self._fx_surface = pygame.Surface((BOARD_WIDTH, HEIGHT), pygame.SRCALPHA)
        self._init()

    def _init(self):
        self.board = Board()
        self.turn = self.starting_color
        self.selected = None
        self.valid_moves = {}
        self.must_continue = None
        self.history = []
        self.snapshots = []
        self.last_move = None
        self.hover = None
        self.time = 0.0
        self.particles = []
        self.shockwaves = []
        self.floating_texts = []
        self.move_anim = None
        self.halfmove_clock = 0
        self.message = ""
        self.message_time = 0.0
        self._anim_trail_timer = 0.0

    def reset(self):
        self._init()

    # ------------------------------------------------------------------ state
    def _snapshot(self):
        return {
            "board": deepcopy(self.board),
            "turn": self.turn,
            "history": deepcopy(self.history),
            "last_move": self.last_move,
            "halfmove_clock": self.halfmove_clock,
        }

    def undo(self):
        if not self.snapshots:
            return False
        snap = self.snapshots.pop()
        self.board = snap["board"]
        self.turn = snap["turn"]
        self.history = snap["history"]
        self.last_move = snap["last_move"]
        self.halfmove_clock = snap["halfmove_clock"]
        self.selected = None
        self.valid_moves = {}
        self.must_continue = None
        self.move_anim = None
        self.particles.clear()
        self.shockwaves.clear()
        self.floating_texts.clear()
        self.message = ""
        self.message_time = 0.0
        if self.sounds:
            self.sounds.play("undo")
        return True

    def change_turn(self):
        self.valid_moves = {}
        self.selected = None
        self.must_continue = None
        if self.turn == RED:
            self.turn = BLUE
        else:
            self.turn = RED

    def get_board(self):
        return self.board

    def is_animating(self):
        return self.move_anim is not None

    def _show_message(self, text, duration=1.7):
        self.message = text
        self.message_time = duration

    def _record_move(self, color, from_pos, to_pos, captures, promoted):
        separator = "×" if captures else "–"
        text = f"{square_name(*from_pos)}{separator}{square_name(*to_pos)}"
        if promoted:
            text += "=K"
        self.history.append(
            {
                "color": "purple" if color == RED else "green",
                "text": text,
                "captures": captures,
                "promoted": promoted,
            }
        )

    # ---------------------------------------------------------------- actions
    def select(self, row, col):
        if self.move_anim is not None:
            return False
        if not (0 <= row < ROWS and 0 <= col < COLS):
            return False

        if self.must_continue is not None:
            if (row, col) in self.valid_moves:
                return self._move(row, col)
            piece = self.board.get_piece(row, col)
            if piece is self.must_continue:
                self.valid_moves = self.board.get_valid_moves(piece)
            else:
                self._show_message("Continue jumping with the same piece!")
            return False

        if self.selected is not None:
            if self._move(row, col):
                return True
            self.selected = None
            self.valid_moves = {}

        piece = self.board.get_piece(row, col)
        if piece != 0 and piece.color == self.turn:
            moves = self.board.get_valid_moves(piece)
            if moves:
                self.selected = piece
                self.valid_moves = moves
                if self.sounds:
                    self.sounds.play("select")
                return True
            if self.board.has_capture(self.turn):
                self._show_message("A capture is available elsewhere!")
                if self.sounds:
                    self.sounds.play("error")
        return False

    def _move(self, row, col):
        piece = self.selected
        if piece is None or self.board.get_piece(row, col) != 0:
            return False
        if (row, col) not in self.valid_moves:
            return False

        self.snapshots.append(self._snapshot())
        if len(self.snapshots) > 200:
            self.snapshots.pop(0)

        skip = list(self.valid_moves.get((row, col), []))
        from_pos = (piece.row, piece.col)
        start_center = (piece.x, piece.y)
        was_king = piece.king
        self.board.move(piece, row, col)
        became_king = (not was_king) and piece.king
        self.selected = None
        self.valid_moves = {}

        if skip:
            self.board.remove(skip)
            for captured in skip:
                cx, cy = captured.x, captured.y
                spawn_burst(self.particles, cx, cy, captured.color, count=22)
                spawn_burst(
                    self.particles, cx, cy, (255, 255, 255), count=6, speed=(40, 160)
                )
                self.shockwaves.append(
                    Shockwave(cx, cy, captured.color, max_radius=78)
                )
            self.shockwaves.append(
                Shockwave(piece.x, piece.y, piece.color, max_radius=58, life=0.34)
            )
            self.floating_texts.append(
                FloatingText(
                    f"+{len(skip)}",
                    piece.x,
                    piece.y - 18,
                    CAPTURE_HINT,
                    font=font(24, bold=True),
                )
            )

        if became_king:
            spawn_burst(self.particles, piece.x, piece.y, CROWN_GOLD, count=30)
            self.shockwaves.append(
                Shockwave(piece.x, piece.y, CROWN_GOLD, max_radius=86, life=0.5)
            )
            self.floating_texts.append(
                FloatingText(
                    "KING!",
                    piece.x,
                    piece.y - 38,
                    CROWN_GOLD,
                    font=font(26, bold=True),
                )
            )

        if self.sounds:
            if became_king:
                self.sounds.play("king")
            elif skip:
                self.sounds.play("capture")
            else:
                self.sounds.play("move")

        self.move_anim = {
            "piece": piece,
            "start": start_center,
            "end": (piece.x, piece.y),
            "elapsed": 0.0,
            "duration": 0.30 if skip else 0.22,
        }
        self._anim_trail_timer = 0.0

        if skip or became_king:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        self.last_move = (from_pos[0], from_pos[1], row, col)
        self._record_move(piece.color, from_pos, (row, col), len(skip), became_king)

        if skip:
            next_moves = self.board.get_valid_moves(piece)
            if next_moves and any(next_moves.values()):
                self.must_continue = piece
                self.selected = piece
                self.valid_moves = next_moves
                self._show_message("Continue jumping!")
                return True

        self.must_continue = None
        self.change_turn()
        return True

    def ai_move(self, new_board):
        if new_board is None:
            return False
        old_board = self.board
        moved_new = None
        to_pos = None
        for r in range(ROWS):
            for c in range(COLS):
                if old_board.get_piece(r, c) == 0 and new_board.get_piece(r, c) != 0:
                    to_pos = (r, c)
                    moved_new = new_board.get_piece(r, c)
                    break
            if to_pos:
                break
        if to_pos is None:
            return False

        from_pos = None
        moved_old = None
        captured = []
        for r in range(ROWS):
            for c in range(COLS):
                old = old_board.get_piece(r, c)
                new = new_board.get_piece(r, c)
                if old != 0 and new == 0:
                    if old.color == moved_new.color and from_pos is None:
                        from_pos = (r, c)
                        moved_old = old
                    else:
                        captured.append(old)
        if from_pos is None or moved_old is None:
            return False

        self.snapshots.append(self._snapshot())
        if len(self.snapshots) > 200:
            self.snapshots.pop(0)

        start_center = (moved_old.x, moved_old.y)
        was_king = moved_old.king
        became_king = (not was_king) and moved_new.king

        self.board = new_board
        self.selected = None
        self.valid_moves = {}
        self.must_continue = None

        if captured:
            for victim in captured:
                cx, cy = victim.x, victim.y
                spawn_burst(self.particles, cx, cy, victim.color, count=22)
                spawn_burst(
                    self.particles, cx, cy, (255, 255, 255), count=6, speed=(40, 160)
                )
                self.shockwaves.append(
                    Shockwave(cx, cy, victim.color, max_radius=78)
                )
            self.shockwaves.append(
                Shockwave(moved_new.x, moved_new.y, moved_new.color, max_radius=58, life=0.34)
            )
            self.floating_texts.append(
                FloatingText(
                    f"+{len(captured)}",
                    moved_new.x,
                    moved_new.y - 18,
                    CAPTURE_HINT,
                    font=font(24, bold=True),
                )
            )
        if became_king:
            spawn_burst(self.particles, moved_new.x, moved_new.y, CROWN_GOLD, count=30)
            self.shockwaves.append(
                Shockwave(moved_new.x, moved_new.y, CROWN_GOLD, max_radius=86, life=0.5)
            )
            self.floating_texts.append(
                FloatingText(
                    "KING!",
                    moved_new.x,
                    moved_new.y - 38,
                    CROWN_GOLD,
                    font=font(26, bold=True),
                )
            )

        if self.sounds:
            if became_king:
                self.sounds.play("king")
            elif captured:
                self.sounds.play("capture")
            else:
                self.sounds.play("move")

        self.move_anim = {
            "piece": moved_new,
            "start": start_center,
            "end": (moved_new.x, moved_new.y),
            "elapsed": 0.0,
            "duration": 0.30 if captured else 0.22,
        }
        self._anim_trail_timer = 0.0
        if captured or became_king:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        self.last_move = (from_pos[0], from_pos[1], to_pos[0], to_pos[1])
        self._record_move(
            moved_new.color, from_pos, to_pos, len(captured), became_king
        )
        self.change_turn()
        return True

    # ---------------------------------------------------------------- results
    def result(self):
        winner = self.board.winner()
        if winner == BLUE:
            return {
                "title": f"{GREEN_NAME} Wins!",
                "subtitle": "The green army takes the board.",
                "detail": "All Purple pieces were captured.",
                "accent": BLUE,
                "color": "green",
                "is_draw": False,
            }
        if winner == RED:
            return {
                "title": f"{PURPLE_NAME} Wins!",
                "subtitle": "The purple army takes the board.",
                "detail": "All Green pieces were captured.",
                "accent": RED,
                "color": "purple",
                "is_draw": False,
            }
        if not self.board.has_valid_moves(self.turn):
            other = RED if self.turn == BLUE else BLUE
            other_name = color_name(other)
            loser_name = color_name(self.turn)
            return {
                "title": f"{other_name} Wins!",
                "subtitle": "No legal moves left.",
                "detail": f"{loser_name} has no legal moves remaining.",
                "accent": BLUE if other == BLUE else RED,
                "color": "green" if other == BLUE else "purple",
                "is_draw": False,
            }
        if self.halfmove_clock >= DRAW_HALFMOVE_LIMIT:
            return {
                "title": "Draw!",
                "subtitle": "An evenly matched battle.",
                "detail": "40 moves passed without a capture or promotion.",
                "accent": WARNING_COLOR,
                "color": None,
                "is_draw": True,
            }
        return None

    def is_draw(self):
        return self.result() is not None and self.result().get("is_draw", False)

    # --------------------------------------------------------------- effects
    def update_effects(self, dt):
        self.time += dt
        if self.message_time > 0:
            self.message_time = max(0.0, self.message_time - dt)
            if self.message_time == 0:
                self.message = ""

        if self.move_anim is not None:
            anim = self.move_anim
            anim["elapsed"] += dt
            self._anim_trail_timer += dt
            if self._anim_trail_timer >= 0.035:
                self._anim_trail_timer = 0.0
                progress = min(1.0, anim["elapsed"] / anim["duration"])
                x = anim["start"][0] + (anim["end"][0] - anim["start"][0]) * progress
                y = anim["start"][1] + (anim["end"][1] - anim["start"][1]) * progress
                color = getattr(anim["piece"], "color", ACCENT)
                self.particles.append(
                    Particle(
                        x, y, color, vx=random.uniform(-20, 20),
                        vy=random.uniform(-20, 20), life=0.24, radius=2.5,
                        gravity=0.0,
                    )
                )
            if anim["elapsed"] >= anim["duration"]:
                self.move_anim = None

        self.particles = [p for p in self.particles if p.update(dt)]
        self.shockwaves = [s for s in self.shockwaves if s.update(dt)]
        self.floating_texts = [f for f in self.floating_texts if f.update(dt)]

    def update(self, dt=1.0 / 60.0, mouse_pos=None):
        self.update_effects(dt)
        self.draw(self.win, mouse_pos)

    # ------------------------------------------------------------------ draw
    def _square_color(self, row, col):
        return (
            DARK_SQUARE if (row + col) % 2 == 1 else LIGHT_SQUARE
        )

    @staticmethod
    def _blend(color, tint, amount):
        return tuple(int(c + (t - c) * amount) for c, t in zip(color[:3], tint[:3]))

    def draw(self, surface, mouse_pos=None, ai_thinking=False, ai_depth=3,
             ai_color=BLUE):
        surface.fill(BACKGROUND, (0, 0, BOARD_WIDTH, HEIGHT))

        # Squares with last-move / selection / hover tinting.
        hover = None
        if mouse_pos is not None:
            mx, my = mouse_pos
            if 0 <= mx < BOARD_WIDTH and HEADER_HEIGHT <= my < HEIGHT:
                hc = mx // SQUARE_SIZE
                hr = (my - HEADER_HEIGHT) // SQUARE_SIZE
                if 0 <= hr < ROWS and 0 <= hc < COLS:
                    hover = (hr, hc)
        self.hover = hover

        pulse = 0.5 + 0.5 * math.sin(self.time * 4.5)
        for row in range(ROWS):
            for col in range(COLS):
                base = self._square_color(row, col)
                color = base
                if self.last_move and (
                    (row, col) == tuple(self.last_move[:2])
                    or (row, col) == tuple(self.last_move[2:])
                ):
                    color = self._blend(color, LAST_MOVE, 0.34)
                if self.selected is not None and (
                    self.selected.row,
                    self.selected.col,
                ) == (row, col):
                    color = self._blend(color, SELECTED_HIGHLIGHT, 0.35 + 0.15 * pulse)
                if hover == (row, col) and self.selected is None:
                    color = self._blend(color, (255, 255, 255), 0.10)
                x = col * SQUARE_SIZE
                y = row * SQUARE_SIZE + HEADER_HEIGHT
                pygame.draw.rect(surface, color, (x, y, SQUARE_SIZE, SQUARE_SIZE))

        # Chunky arcade board frame and coordinate labels.
        pygame.draw.rect(
            surface, INK, (0, HEADER_HEIGHT, BOARD_WIDTH, HEIGHT - HEADER_HEIGHT), 8
        )
        pygame.draw.rect(
            surface,
            BOARD_BORDER,
            (4, HEADER_HEIGHT + 4, BOARD_WIDTH - 8, HEIGHT - HEADER_HEIGHT - 8),
            2,
        )
        label_font = font(12, bold=True)
        for col in range(COLS):
            letter = label_font.render("abcdefgh"[col], True, PANEL_CREAM)
            letter_shadow = label_font.render("abcdefgh"[col], True, INK)
            lx = col * SQUARE_SIZE + SQUARE_SIZE - 17
            ly = HEIGHT - 21
            surface.blit(letter_shadow, (lx + 1, ly + 1))
            surface.blit(letter, (lx, ly))
        for row in range(ROWS):
            number = label_font.render(str(ROWS - row), True, PANEL_CREAM)
            number_shadow = label_font.render(str(ROWS - row), True, INK)
            nx = 7
            ny = row * SQUARE_SIZE + HEADER_HEIGHT + 6
            surface.blit(number_shadow, (nx + 1, ny + 1))
            surface.blit(number, (nx, ny))

        # Selection outline and valid-move indicators.
        if self.selected is not None:
            sx = self.selected.col * SQUARE_SIZE
            sy = self.selected.row * SQUARE_SIZE + HEADER_HEIGHT
            width = 4 + int(pulse * 2)
            pygame.draw.rect(
                surface,
                SELECTED_HIGHLIGHT,
                (sx + 2, sy + 2, SQUARE_SIZE - 4, SQUARE_SIZE - 4),
                width,
                border_radius=6,
            )

        for (mrow, mcol), skipped in self.valid_moves.items():
            cx = mcol * SQUARE_SIZE + SQUARE_SIZE // 2
            cy = mrow * SQUARE_SIZE + SQUARE_SIZE // 2 + HEADER_HEIGHT
            hint_color = CAPTURE_HINT if skipped else VALID_MOVE
            ring_radius = int(17 + 5 * pulse)
            pygame.draw.circle(surface, INK, (cx + 1, cy + 2), ring_radius + 3, 5)
            pygame.draw.circle(surface, INK, (cx, cy), 11)
            pygame.draw.circle(surface, hint_color, (cx, cy), ring_radius, 4)
            pygame.draw.circle(surface, hint_color, (cx, cy), 8)
            if skipped:
                pygame.draw.lines(
                    surface,
                    PANEL_CREAM,
                    False,
                    [(cx - 5, cy - 5), (cx + 5, cy + 5)],
                    3,
                )
                pygame.draw.lines(
                    surface,
                    PANEL_CREAM,
                    False,
                    [(cx + 5, cy - 5), (cx - 5, cy + 5)],
                    3,
                )

        # Pieces (skip the animated one; draw it separately).
        anim = self.move_anim
        for row in range(ROWS):
            for col in range(COLS):
                piece = self.board.get_piece(row, col)
                if piece == 0:
                    continue
                if anim is not None and piece is anim["piece"]:
                    continue
                glow = None
                if piece is self.selected:
                    glow = SELECTED_HIGHLIGHT
                elif piece is self.must_continue:
                    glow = WARNING_COLOR
                piece.draw(surface, glow=glow)

        if anim is not None:
            progress = min(1.0, anim["elapsed"] / anim["duration"])
            eased = ease_in_out_quad(progress)
            x = anim["start"][0] + (anim["end"][0] - anim["start"][0]) * eased
            y = anim["start"][1] + (anim["end"][1] - anim["start"][1]) * eased
            lift = math.sin(progress * math.pi) * 9.0
            scale = 1.0 + 0.06 * math.sin(progress * math.pi)
            anim["piece"].draw(
                surface,
                center=(x, y - lift),
                scale=scale,
                glow=SELECTED_HIGHLIGHT if anim["piece"].color == self.turn else None,
            )

        # Particle / shockwave / floating text overlay.
        self._fx_surface.fill((0, 0, 0, 0))
        for shockwave in self.shockwaves:
            shockwave.draw(self._fx_surface)
        for particle in self.particles:
            particle.draw(self._fx_surface)
        for text in self.floating_texts:
            text.draw(self._fx_surface)
        surface.blit(self._fx_surface, (0, 0))

        # Header.
        surface.blit(self.header_bg, (0, 0))
        pygame.draw.rect(surface, INK, (0, HEADER_HEIGHT - 6, BOARD_WIDTH, 6))
        pygame.draw.line(
            surface,
            ACCENT_YELLOW,
            (0, HEADER_HEIGHT - 2),
            (BOARD_WIDTH, HEADER_HEIGHT - 2),
            2,
        )
        draw_text(
            surface,
            "CHECKERS",
            38,
            (26, 7),
            color=PANEL_CREAM,
            bold=True,
            outline=INK,
            shadow=ACCENT,
            shadow_offset=(3, 4),
            outline_width=2,
        )
        draw_text(
            surface,
            "PURPLE VS GREEN · MANDATORY CAPTURES",
            11,
            (28, 64),
            color=ACCENT_YELLOW,
            bold=True,
        )
        draw_text(
            surface,
            "HIGH-STAKES ARCADE CHECKERS",
            10,
            (28, 80),
            color=MUTED_TEXT,
            bold=True,
        )

        pill = pygame.Rect(BOARD_WIDTH - 292, 18, 266, 62)
        accent = ai_color if ai_thinking else (RED if self.turn == RED else BLUE)
        draw_panel(
            surface,
            pill,
            SIDEBAR_CARD,
            border=accent,
            radius=14,
            border_width=3,
            shadow=True,
        )
        draw_piece_icon(surface, (pill.x + 32, pill.centery), accent, radius=15)
        if ai_thinking:
            dots = "." * (1 + int(self.time * 3) % 3)
            turn_text = f"AI thinking{dots}"
            sub_text = f"Searching depth {ai_depth}"
        else:
            turn_text = f"{color_name(self.turn)}'s turn"
            if self.last_move:
                sub_text = f"Last move: {self.history[-1]['text']}"
            else:
                sub_text = "Click a piece to begin"
        draw_text(
            surface,
            turn_text,
            18,
            (pill.x + 56, pill.y + 10),
            color=accent,
            bold=True,
            outline=INK,
            outline_width=1,
        )
        draw_text(
            surface,
            sub_text,
            11,
            (pill.x + 56, pill.y + 36),
            color=MUTED_TEXT,
        )

        # Toast message.
        if self.message and self.message_time > 0:
            msg_font = font(18, bold=True)
            rendered = msg_font.render(self.message, True, TEXT_COLOR)
            pill_w = rendered.get_width() + 56
            toast = pygame.Rect(
                BOARD_WIDTH // 2 - pill_w // 2, HEADER_HEIGHT + 16, pill_w, 46
            )
            draw_panel(
                surface,
                toast,
                (30, 38, 72),
                border=ACCENT_YELLOW,
                radius=14,
                border_width=3,
            )
            shadow = msg_font.render(self.message, True, INK)
            surface.blit(
                shadow, shadow.get_rect(center=(toast.centerx + 2, toast.centery + 3))
            )
            surface.blit(rendered, rendered.get_rect(center=toast.center))
