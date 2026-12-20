import math

import pygame

from .constants import (CROWN, HEADER_HEIGHT, INK, PANEL_CREAM,
                        PIECE_OUTLINE, SQUARE_SIZE, TEXT_COLOR)


def _shift(color, amount):
    """Lighten (amount > 0) or darken (amount < 0) an RGB color."""
    if amount >= 0:
        return tuple(min(255, int(c + (255 - c) * amount)) for c in color[:3])
    factor = 1.0 + amount
    return tuple(max(0, int(c * factor)) for c in color[:3])


class Piece:
    PADDING = 14
    OUTLINE = 4

    def __init__(self, row, col, color):
        self.row = row
        self.col = col
        self.color = color
        self.king = False
        self.x = 0
        self.y = 0
        self.calc_pos()

    def calc_pos(self):
        self.x = SQUARE_SIZE * self.col + SQUARE_SIZE // 2
        self.y = SQUARE_SIZE * self.row + SQUARE_SIZE // 2 + HEADER_HEIGHT

    def make_king(self):
        self.king = True

    def draw(self, win, center=None, scale=1.0, glow=None):
        cx, cy = center if center is not None else (self.x, self.y)
        radius = max(4, int((SQUARE_SIZE // 2 - self.PADDING) * scale))
        base = tuple(self.color[:3])

        # Soft drop shadow.
        shadow_pad = 10
        shadow_size = radius * 2 + shadow_pad * 2
        shadow_surface = pygame.Surface((shadow_size, shadow_size), pygame.SRCALPHA)
        pygame.draw.ellipse(
            shadow_surface,
            (0, 0, 0, 110),
            (
                shadow_pad - 2,
                shadow_pad + int(radius * 0.35),
                radius * 2 + 4,
                int(radius * 1.45),
            ),
        )
        win.blit(shadow_surface, (cx - radius - shadow_pad + 3, cy - radius - shadow_pad + 6))

        # Optional selection / capture-chain glow.
        if glow is not None:
            pulse = 0.75 + 0.25 * math.sin(pygame.time.get_ticks() / 180.0)
            glow_surface = pygame.Surface((radius * 2 + 26, radius * 2 + 26), pygame.SRCALPHA)
            pygame.draw.circle(
                glow_surface,
                (*glow[:3], int(110 * pulse)),
                (radius + 13, radius + 13),
                radius + 9,
                5,
            )
            win.blit(glow_surface, (cx - radius - 13, cy - radius - 13))

        # Chunky poker-chip rim: dark outline + cream ring + colored notches.
        pygame.draw.circle(win, INK, (cx, cy + 2), radius + self.OUTLINE + 1)
        pygame.draw.circle(win, PANEL_CREAM, (cx, cy), radius + self.OUTLINE)
        notch_color = _shift(base, -0.2)
        for i in range(8):
            angle = i * math.tau / 8 + math.pi / 8
            x1 = cx + math.cos(angle) * (radius + 1)
            y1 = cy + math.sin(angle) * (radius + 1)
            x2 = cx + math.cos(angle) * (radius + self.OUTLINE - 1)
            y2 = cy + math.sin(angle) * (radius + self.OUTLINE - 1)
            pygame.draw.line(win, notch_color, (x1, y1), (x2, y2), max(2, int(3 * scale)))

        # Inner dark frame.
        pygame.draw.circle(win, _shift(base, -0.62), (cx, cy), radius + 1)

        # Radial gradient body: bright top-left fading to a deeper edge.
        steps = max(4, radius // 2)
        for i in range(steps, 0, -1):
            t = i / steps
            ring_radius = max(1, int(radius * t))
            shade = _shift(base, -0.32 + 0.52 * (1.0 - t))
            offset = int(radius * 0.10 * (1.0 - t))
            pygame.draw.circle(win, shade, (cx - offset, cy - offset), ring_radius)

        # Glossy highlight.
        gloss = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        pygame.draw.ellipse(
            gloss,
            (255, 255, 255, 78),
            (
                int(radius * 0.28),
                int(radius * 0.18),
                int(radius * 0.95),
                int(radius * 0.55),
            ),
        )
        win.blit(gloss, (cx - radius, cy - radius))

        # Inner ring + center shine.
        pygame.draw.circle(win, _shift(base, -0.45), (cx, cy), max(3, radius - 7), 2)
        pygame.draw.circle(win, _shift(base, 0.55), (cx, cy), max(2, radius - 11), 1)
        pygame.draw.circle(
            win, _shift(base, 0.7), (cx - radius // 3, cy - radius // 3), max(2, radius // 7)
        )

        if self.king:
            crown_w = CROWN.get_width()
            crown_h = CROWN.get_height()
            win.blit(
                CROWN,
                (cx - crown_w // 2, cy - crown_h // 2),
            )

    def move(self, row, col):
        self.row = row
        self.col = col
        self.calc_pos()

    def __repr__(self):
        return str(self.color)
