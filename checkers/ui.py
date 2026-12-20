import math

import pygame

from .constants import (ACCENT, ACCENT_BLUE, ACCENT_GREEN, ACCENT_YELLOW,
                        BACKGROUND, BLUE, BOARD_WIDTH, DARK_SQUARE,
                        GREEN_NAME, HEADER_HEIGHT, HEIGHT, INK, LIGHT_SQUARE,
                        MUTED_TEXT, PANEL_CREAM, PURPLE_NAME, RED, SIDEBAR_BG,
                        SIDEBAR_BORDER, SIDEBAR_CARD, SIDEBAR_CARD_HOVER,
                        SIDEBAR_WIDTH, SIDEBAR_X, SQUARE_SIZE, TEXT_COLOR,
                        WARNING_COLOR, WIDTH)
from .effects import Confetti, lerp_color, vertical_gradient

FONT_CACHE = {}
_FONT_NAME = None


def _font_name():
    global _FONT_NAME
    if _FONT_NAME is None:
        for candidate in (
            "Menlo",
            "Courier New",
            "Consolas",
            "DejaVu Sans Mono",
            "monospace",
            "Arial",
        ):
            try:
                if pygame.font.match_font(candidate):
                    _FONT_NAME = candidate
                    break
            except Exception:
                continue
        if _FONT_NAME is None:
            _FONT_NAME = "Arial"
    return _FONT_NAME


def font(size, bold=False):
    key = (size, bold)
    cached = FONT_CACHE.get(key)
    if cached is None:
        cached = pygame.font.SysFont(_font_name(), size, bold=bold)
        FONT_CACHE[key] = cached
    return cached


DIFFICULTIES = {2: "Easy", 3: "Medium", 4: "Hard"}


def _anchor_rect(rendered, pos, anchor):
    if anchor == "center":
        return rendered.get_rect(center=pos)
    if anchor == "midtop":
        return rendered.get_rect(midtop=pos)
    if anchor == "midbottom":
        return rendered.get_rect(midbottom=pos)
    if anchor == "midleft":
        return rendered.get_rect(midleft=pos)
    if anchor == "midright":
        return rendered.get_rect(midright=pos)
    return rendered.get_rect(topleft=pos)


def draw_text(surface, text, size, pos, color=TEXT_COLOR, bold=False,
              outline=None, shadow=None, anchor="topleft",
              shadow_offset=(2, 3), outline_width=2):
    """Chunky arcade text with optional hard shadow and dark outline."""
    text_font = font(size, bold)
    main = text_font.render(text, True, color)
    rect = _anchor_rect(main, pos, anchor)
    if shadow is not None:
        shadow_surf = text_font.render(text, True, shadow)
        surface.blit(
            shadow_surf,
            (rect.x + shadow_offset[0], rect.y + shadow_offset[1]),
        )
    if outline is not None:
        outline_surf = text_font.render(text, True, outline)
        if outline_width > 0:
            for dx in range(-outline_width, outline_width + 1):
                for dy in range(-outline_width, outline_width + 1):
                    if dx == 0 and dy == 0:
                        continue
                    if dx * dx + dy * dy <= outline_width * outline_width + 1:
                        surface.blit(outline_surf, (rect.x + dx, rect.y + dy))
    surface.blit(main, rect.topleft)
    return rect


def draw_panel(surface, rect, color=SIDEBAR_CARD, border=SIDEBAR_BORDER,
               radius=16, border_width=1, shadow=True):
    """Balatro-style chunky panel with a hard offset shadow."""
    rect = pygame.Rect(rect)
    if shadow:
        pygame.draw.rect(surface, (7, 10, 22), rect.move(0, 6), border_radius=radius)
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border is not None and border_width > 0:
        pygame.draw.rect(
            surface, border, rect, border_width, border_radius=radius
        )
    if rect.h >= 24 and radius >= 8:
        highlight = tuple(min(255, int(c + 38)) for c in color[:3])
        pygame.draw.line(
            surface,
            highlight,
            (rect.x + radius, rect.y + 3),
            (rect.right - radius, rect.y + 3),
            1,
        )


def draw_piece_icon(surface, center, color, radius=13, king=False):
    cx, cy = center
    darker = tuple(max(0, int(c * 0.58)) for c in color[:3])
    lighter = tuple(min(255, int(c + (255 - c) * 0.42)) for c in color[:3])
    pygame.draw.circle(surface, INK, (cx, cy + 2), radius + 4)
    pygame.draw.circle(surface, PANEL_CREAM, (cx, cy), radius + 3)
    for i in range(8):
        angle = i * math.tau / 8 + math.pi / 8
        x1 = cx + math.cos(angle) * (radius + 1)
        y1 = cy + math.sin(angle) * (radius + 1)
        x2 = cx + math.cos(angle) * (radius + 3)
        y2 = cy + math.sin(angle) * (radius + 3)
        pygame.draw.line(surface, darker, (x1, y1), (x2, y2), 2)
    pygame.draw.circle(surface, darker, (cx, cy), radius + 1)
    pygame.draw.circle(surface, color, (cx, cy), radius)
    pygame.draw.circle(surface, darker, (cx, cy), radius, 2)
    pygame.draw.circle(
        surface, lighter, (cx - radius // 3, cy - radius // 3), max(2, radius // 3)
    )
    if king:
        pygame.draw.polygon(
            surface,
            ACCENT_YELLOW,
            [
                (cx - 7, cy + 4), (cx - 7, cy - 3), (cx - 3, cy),
                (cx, cy - 7), (cx + 3, cy), (cx + 7, cy - 3),
                (cx + 7, cy + 4),
            ],
        )
        pygame.draw.polygon(
            surface,
            INK,
            [
                (cx - 7, cy + 4), (cx - 7, cy - 3), (cx - 3, cy),
                (cx, cy - 7), (cx + 3, cy), (cx + 7, cy - 3),
                (cx + 7, cy + 4),
            ],
            1,
        )


def turn_color(color):
    return RED if color == RED else BLUE


def color_name(color):
    return PURPLE_NAME if color == RED else GREEN_NAME


def make_scanlines(size=(WIDTH, HEIGHT), spacing=3, alpha=20):
    surface = pygame.Surface(size, pygame.SRCALPHA)
    for y in range(0, size[1], spacing):
        pygame.draw.line(surface, (4, 7, 16, alpha), (0, y), (size[0], y), 1)
    return surface


class Button:
    def __init__(self, rect, label, action=None, kind="secondary", subtitle=None,
                 shortcut=None, selected=False, accent=ACCENT, icon_color=None):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.action = action
        self.kind = kind
        self.subtitle = subtitle
        self.shortcut = shortcut
        self.selected = selected
        self.accent = accent
        self.icon_color = icon_color
        self.hover = 0.0
        self.enabled = True

    def update(self, dt, mouse_pos):
        target = 1.0 if (self.enabled and self.rect.collidepoint(mouse_pos)) else 0.0
        self.hover += (target - self.hover) * min(1.0, dt * 14.0)

    def hit(self, pos):
        return self.enabled and self.rect.collidepoint(pos)

    def draw(self, surface, mouse_pos):
        hovered = self.enabled and self.rect.collidepoint(mouse_pos)
        rect = self.rect
        if self.kind == "primary":
            base = lerp_color(ACCENT, (255, 126, 116), self.hover)
            if not self.enabled:
                base = (74, 78, 102)
            border = PANEL_CREAM if self.enabled else SIDEBAR_BORDER
            draw_panel(surface, rect, base, border=border, radius=14, border_width=2)
            text_color = PANEL_CREAM if self.enabled else MUTED_TEXT
            label = font(20, bold=True).render(self.label, True, text_color)
            shadow = font(20, bold=True).render(self.label, True, INK)
            label_rect = label.get_rect(center=rect.center)
            surface.blit(shadow, label_rect.move(2, 3))
            surface.blit(label, label_rect)
        elif self.kind == "pill":
            base = ACCENT_YELLOW if self.selected else lerp_color((23, 31, 61), SIDEBAR_CARD_HOVER, self.hover)
            border = PANEL_CREAM if self.selected else SIDEBAR_BORDER
            if not self.enabled:
                base = (22, 28, 52)
                border = (44, 54, 88)
            draw_panel(surface, rect, base, border=border, radius=rect.h // 2,
                       border_width=2 if self.selected else 1, shadow=False)
            text_color = INK if self.selected else TEXT_COLOR
            if not self.enabled:
                text_color = (92, 102, 138)
            label = font(16, bold=self.selected).render(self.label, True, text_color)
            surface.blit(label, label.get_rect(center=rect.center))
        elif self.kind == "color":
            chip_color = self.icon_color or ACCENT
            if self.selected:
                base = lerp_color((25, 33, 64), chip_color, 0.18)
                border = chip_color
                border_width = 3
            else:
                base = lerp_color((23, 31, 61), SIDEBAR_CARD_HOVER, self.hover)
                border = SIDEBAR_BORDER
                border_width = 1
            draw_panel(surface, rect, base, border=border, radius=12,
                       border_width=border_width, shadow=False)
            draw_piece_icon(surface, (rect.x + 28, rect.centery), chip_color, radius=12)
            text_color = TEXT_COLOR if self.selected else MUTED_TEXT
            label = font(17, bold=True).render(self.label, True, text_color)
            surface.blit(
                label, (rect.x + 50, rect.centery - label.get_height() // 2)
            )
            if self.selected:
                pygame.draw.circle(surface, ACCENT_YELLOW, (rect.right - 24, rect.centery), 9)
                pygame.draw.lines(
                    surface,
                    INK,
                    False,
                    [
                        (rect.right - 28, rect.centery),
                        (rect.right - 25, rect.centery + 3),
                        (rect.right - 19, rect.centery - 3),
                    ],
                    2,
                )
        elif self.kind == "mode":
            base = lerp_color(SIDEBAR_CARD, SIDEBAR_CARD_HOVER, max(self.hover, 0.55 if self.selected else 0.0))
            border = ACCENT_YELLOW if self.selected else SIDEBAR_BORDER
            draw_panel(surface, rect, base, border=border, radius=16,
                       border_width=3 if self.selected else 2, shadow=True)
            badge_rect = pygame.Rect(rect.x + 14, rect.y + 14, 52, rect.h - 28)
            badge_color = self.icon_color or ACCENT
            pygame.draw.rect(surface, INK, badge_rect.move(0, 2), border_radius=10)
            pygame.draw.rect(
                surface,
                tuple(int(c * 0.32) for c in badge_color),
                badge_rect,
                border_radius=10,
            )
            pygame.draw.rect(surface, badge_color, badge_rect, 2, border_radius=10)
            draw_piece_icon(surface, badge_rect.center, badge_color, radius=14)
            title = font(20, bold=True).render(self.label, True, TEXT_COLOR)
            surface.blit(title, (rect.x + 84, rect.y + 14))
            if self.subtitle:
                sub = font(13).render(self.subtitle, True, MUTED_TEXT)
                surface.blit(sub, (rect.x + 84, rect.y + 42))
            if self.selected:
                pygame.draw.circle(surface, ACCENT_YELLOW, (rect.right - 28, rect.centery), 11)
                pygame.draw.lines(
                    surface,
                    INK,
                    False,
                    [
                        (rect.right - 33, rect.centery),
                        (rect.right - 29, rect.centery + 4),
                        (rect.right - 22, rect.centery - 4),
                    ],
                    3,
                )
        elif self.kind == "outline":
            base = lerp_color(SIDEBAR_CARD, SIDEBAR_CARD_HOVER, self.hover)
            draw_panel(surface, rect, base, border=PANEL_CREAM, radius=14,
                       border_width=2, shadow=False)
            label = font(18, bold=True).render(self.label, True, TEXT_COLOR)
            shadow = font(18, bold=True).render(self.label, True, INK)
            label_rect = label.get_rect(center=rect.center)
            surface.blit(shadow, label_rect.move(2, 3))
            surface.blit(label, label_rect)
        else:  # secondary / sidebar button
            base = lerp_color(SIDEBAR_CARD, SIDEBAR_CARD_HOVER, self.hover)
            if not self.enabled:
                base = (19, 25, 48)
            draw_panel(surface, rect, base, border=SIDEBAR_BORDER, radius=10,
                       border_width=2, shadow=False)
            text_color = TEXT_COLOR if self.enabled else (88, 98, 134)
            label = font(15, bold=True).render(self.label, True, text_color)
            surface.blit(label, (rect.x + 16, rect.centery - label.get_height() // 2))
            if self.shortcut:
                key = font(12, bold=True).render(
                    self.shortcut, True, PANEL_CREAM if self.enabled else (70, 78, 108)
                )
                key_bg = pygame.Rect(
                    rect.right - 14 - key.get_width() - 12,
                    rect.centery - 11,
                    key.get_width() + 12,
                    22,
                )
                pygame.draw.rect(surface, INK, key_bg, border_radius=6)
                pygame.draw.rect(
                    surface,
                    SIDEBAR_BORDER if self.enabled else (40, 48, 78),
                    key_bg,
                    1,
                    border_radius=6,
                )
                surface.blit(key, (key_bg.x + 6, key_bg.centery - key.get_height() // 2))


class Menu:
    def __init__(self, sounds=None):
        self.sounds = sounds
        self.mode = "pvp"
        self.depth = 3
        self.color = RED
        self.time = 0.0
        self.background = vertical_gradient(
            (WIDTH, HEIGHT), (29, 38, 82), (12, 16, 34)
        )
        self._fx = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

        card_x = 270
        card_y = 190
        card_w = 520
        card_h = 560
        self.card_rect = pygame.Rect(card_x, card_y, card_w, card_h)

        self.mode_buttons = [
            Button(
                (card_x + 40, card_y + 60, card_w - 80, 76),
                "Player vs Player",
                action="mode:pvp",
                kind="mode",
                subtitle="Two players · hot-seat",
                selected=True,
                icon_color=RED,
            ),
            Button(
                (card_x + 40, card_y + 146, card_w - 80, 76),
                "Player vs AI",
                action="mode:cpu",
                kind="mode",
                subtitle="Beat the minimax dealer",
                selected=False,
                icon_color=BLUE,
            ),
        ]
        pill_w = 132
        pill_gap = 12
        start_x = card_x + (card_w - (pill_w * 3 + pill_gap * 2)) // 2
        self.difficulty_buttons = [
            Button(
                (start_x + i * (pill_w + pill_gap), card_y + 262, pill_w, 40),
                DIFFICULTIES[d],
                action=f"depth:{d}",
                kind="pill",
                selected=(d == self.depth),
            )
            for i, d in enumerate((2, 3, 4))
        ]

        color_w = (card_w - 80 - 12) // 2
        self.color_buttons = [
            Button(
                (card_x + 40, card_y + 342, color_w, 46),
                "Purple",
                action="color:red",
                kind="color",
                selected=True,
                icon_color=RED,
            ),
            Button(
                (card_x + 40 + color_w + 12, card_y + 342, color_w, 46),
                "Green",
                action="color:blue",
                kind="color",
                selected=False,
                icon_color=BLUE,
            ),
        ]
        self.start_button = Button(
            (card_x + 40, card_y + 410, card_w - 80, 62),
            "Start Game",
            action="start",
            kind="primary",
        )
        self.buttons = [
            *self.mode_buttons,
            *self.difficulty_buttons,
            *self.color_buttons,
            self.start_button,
        ]

    def _sync(self):
        for button in self.mode_buttons:
            button.selected = button.action == f"mode:{self.mode}"
        for button in self.difficulty_buttons:
            value = int(button.action.split(":")[1])
            button.selected = value == self.depth
            button.enabled = self.mode == "cpu"
        for button in self.color_buttons:
            button.selected = button.action == (
                "color:red" if self.color == RED else "color:blue"
            )
        if self.mode == "pvp":
            self.start_button.label = f"Start Match · P1 {color_name(self.color)}"
        else:
            self.start_button.label = (
                f"Play vs AI · {DIFFICULTIES[self.depth]}"
            )

    def update(self, dt, mouse_pos):
        self.time += dt
        self._sync()
        for button in self.buttons:
            button.update(dt, mouse_pos)

    def _toggle_color(self):
        self.color = BLUE if self.color == RED else RED

    def handle_event(self, event):
        self._sync()
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                self.mode = "pvp"
            elif event.key == pygame.K_2:
                self.mode = "cpu"
            elif event.key in (pygame.K_3, pygame.K_4, pygame.K_5):
                self.depth = {pygame.K_3: 2, pygame.K_4: 3, pygame.K_5: 4}[event.key]
            elif event.key == pygame.K_c:
                self._toggle_color()
                if self.sounds:
                    self.sounds.play("click")
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                self._sync()
                return ("start", self.mode, self.depth, self.color)
            self._sync()
            return None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if self.mode_buttons[0].hit(pos):
                self.mode = "pvp"
                if self.sounds:
                    self.sounds.play("click")
            elif self.mode_buttons[1].hit(pos):
                self.mode = "cpu"
                if self.sounds:
                    self.sounds.play("click")
            else:
                if self.mode == "cpu":
                    for button in self.difficulty_buttons:
                        if button.hit(pos):
                            self.depth = int(button.action.split(":")[1])
                            if self.sounds:
                                self.sounds.play("click")
                for button in self.color_buttons:
                    if button.hit(pos):
                        self.color = RED if button.action == "color:red" else BLUE
                        if self.sounds:
                            self.sounds.play("click")
                if self.start_button.hit(pos):
                    if self.sounds:
                        self.sounds.play("click")
                    self._sync()
                    return ("start", self.mode, self.depth, self.color)
        self._sync()
        return None

    def draw(self, surface, mouse_pos):
        surface.blit(self.background, (0, 0))

        # Balatro-style swirling red/blue orbs and arcade sparkles.
        self._fx.fill((0, 0, 0, 0))
        t = self.time
        left_center = (int(150 + math.sin(t * 0.5) * 18), 835)
        right_center = (int(915 + math.sin(t * 0.5 + 2.0) * 18), 850)
        pygame.draw.circle(self._fx, (255, 94, 86, 26), left_center, 340)
        pygame.draw.circle(
            self._fx, (255, 94, 86, 74), left_center, 305, 48
        )
        pygame.draw.circle(self._fx, (255, 94, 86, 46), left_center, 210, 20)
        pygame.draw.circle(self._fx, (62, 166, 255, 26), right_center, 370)
        pygame.draw.circle(
            self._fx, (62, 166, 255, 74), right_center, 335, 52
        )
        pygame.draw.circle(self._fx, (62, 166, 255, 46), right_center, 225, 20)
        # Floating pixel diamonds.
        sparkles = [
            (80, 190, ACCENT_YELLOW, 0.0),
            (980, 170, ACCENT, 1.1),
            (120, 520, ACCENT_BLUE, 2.0),
            (950, 540, ACCENT_YELLOW, 0.6),
            (960, 80, ACCENT_GREEN, 2.7),
            (70, 700, ACCENT_YELLOW, 3.4),
        ]
        for x, y, color, phase in sparkles:
            cy = int(y + math.sin(t * 1.4 + phase) * 12)
            size = 7
            points = [(x, cy - size), (x + size, cy), (x, cy + size), (x - size, cy)]
            pygame.draw.polygon(self._fx, (*color, 200), points)
        surface.blit(self._fx, (0, 0))

        # Decorative checkers chips floating around the card.
        for i, (x, y, color, size, phase) in enumerate(
            [
                (112, 300, RED, 30, 0.0),
                (938, 310, BLUE, 28, 1.4),
                (140, 635, BLUE, 24, 2.4),
                (925, 650, RED, 34, 0.8),
                (955, 105, RED, 16, 3.0),
                (75, 470, BLUE, 16, 1.9),
            ]
        ):
            cy = int(y + math.sin(t * 1.1 + phase) * 13)
            draw_piece_icon(
                surface, (x, cy), color, radius=size, king=(i % 2 == 0)
            )

        # Arcade title.
        draw_text(
            surface,
            "CHECKERS",
            88,
            (WIDTH // 2, 88),
            color=PANEL_CREAM,
            bold=True,
            outline=INK,
            shadow=ACCENT,
            anchor="center",
            shadow_offset=(6, 7),
            outline_width=3,
        )
        # Chunky color blocks under the title.
        block_y = 140
        for i, color in enumerate((ACCENT, ACCENT_YELLOW, ACCENT_BLUE, ACCENT_GREEN)):
            block = pygame.Rect(WIDTH // 2 - 128 + i * 66, block_y, 56, 8)
            pygame.draw.rect(surface, INK, block.move(0, 3), border_radius=4)
            pygame.draw.rect(surface, color, block, border_radius=4)
        draw_text(
            surface,
            "HIGH-STAKES ARCADE CHECKERS",
            15,
            (WIDTH // 2, 170),
            color=MUTED_TEXT,
            bold=True,
            anchor="center",
        )

        # Main card.
        draw_panel(
            surface,
            self.card_rect,
            (24, 32, 62),
            border=PANEL_CREAM,
            radius=20,
            border_width=3,
        )
        # Card corner accent strip.
        strip = pygame.Rect(
            self.card_rect.x + 28, self.card_rect.y + 14, 68, 5
        )
        pygame.draw.rect(surface, ACCENT_YELLOW, strip, border_radius=3)
        draw_text(
            surface,
            "CHOOSE GAME MODE",
            20,
            (self.card_rect.x + 40, self.card_rect.y + 27),
            color=ACCENT_YELLOW,
            bold=True,
            outline=INK,
            anchor="midleft",
            outline_width=1,
        )

        for button in self.mode_buttons:
            button.draw(surface, mouse_pos)

        diff_alpha = 255 if self.mode == "cpu" else 130
        diff_label = font(13, bold=True).render("AI DIFFICULTY", True, ACCENT_YELLOW)
        diff_label.set_alpha(diff_alpha)
        surface.blit(
            diff_label, (self.card_rect.x + 40, self.card_rect.y + 238)
        )
        for button in self.difficulty_buttons:
            button.draw(surface, mouse_pos)

        color_label_text = "YOUR COLOR" if self.mode == "cpu" else "PLAYER 1 COLOR"
        draw_text(
            surface,
            color_label_text,
            13,
            (self.card_rect.x + 40, self.card_rect.y + 318),
            color=ACCENT_YELLOW,
            bold=True,
        )
        for button in self.color_buttons:
            button.draw(surface, mouse_pos)

        self.start_button.draw(surface, mouse_pos)
        hint_text = (
            "Player 1 uses the selected color and moves first."
            if self.mode == "pvp"
            else "You play the selected color; Purple always moves first."
        )
        draw_text(
            surface,
            hint_text,
            12,
            (self.card_rect.centerx, self.card_rect.y + 502),
            color=MUTED_TEXT,
            anchor="center",
        )

        footer = (
            "1 PvP  ·  2 vs AI  ·  3/4/5 Difficulty  ·  C Color  ·  "
            "Enter Start  ·  M Mute"
        )
        draw_text(
            surface,
            footer,
            13,
            (WIDTH // 2, HEIGHT - 30),
            color=(133, 148, 190),
            bold=True,
            anchor="center",
        )


class HUD:
    def __init__(self, sounds=None):
        self.sounds = sounds
        self.time = 0.0
        x = SIDEBAR_X + 18
        width = SIDEBAR_WIDTH - 36
        self.mode_rect = pygame.Rect(x, 16, width, 64)
        self.score_rect = pygame.Rect(x, 90, width, 176)
        self.status_rect = pygame.Rect(x, 274, width, 94)
        self.undo_button = Button((x, 376, width, 44), "Undo Move", action="undo", shortcut="U")
        self.restart_button = Button((x, 426, width, 44), "Restart", action="restart", shortcut="R")
        self.menu_button = Button((x, 476, width, 44), "Main Menu", action="menu", shortcut="Esc")
        self.sound_button = Button((x, 526, width, 44), "Sound: On", action="mute", shortcut="M")
        self.history_rect = pygame.Rect(x, 584, width, 238)
        self.buttons = [
            self.undo_button,
            self.restart_button,
            self.menu_button,
            self.sound_button,
        ]

    def update(self, dt, mouse_pos, game):
        self.time += dt
        self.undo_button.enabled = bool(game.snapshots)
        self.sound_button.label = self.sounds.label if self.sounds else "Sound: Off"
        for button in self.buttons:
            button.update(dt, mouse_pos)

    def button_action(self, pos, game):
        self.undo_button.enabled = bool(game.snapshots)
        for button in self.buttons:
            if button.hit(pos):
                return button.action
        return None

    def draw(self, surface, game, mode, depth, mouse_pos, ai_thinking=False,
             ai_depth=3, human_color=RED):
        # Sidebar panel.
        pygame.draw.rect(surface, SIDEBAR_BG, (SIDEBAR_X, 0, SIDEBAR_WIDTH, HEIGHT))
        pygame.draw.line(
            surface, PANEL_CREAM, (SIDEBAR_X, 0), (SIDEBAR_X, HEIGHT), 3
        )

        # Mode card.
        draw_panel(surface, self.mode_rect, SIDEBAR_CARD, border=SIDEBAR_BORDER,
                   radius=12, border_width=2, shadow=False)
        draw_text(
            surface, "MODE", 11, (self.mode_rect.x + 14, self.mode_rect.y + 9),
            color=ACCENT_YELLOW, bold=True,
        )
        if mode == "pvp":
            mode_text = f"Local · P1 {color_name(human_color)}"
        else:
            mode_text = f"vs AI · {DIFFICULTIES.get(depth, 'Custom')} · {color_name(human_color)}"
        draw_text(
            surface, mode_text, 14, (self.mode_rect.x + 14, self.mode_rect.y + 30),
            color=TEXT_COLOR, bold=True,
        )

        # Score card.
        draw_panel(surface, self.score_rect, SIDEBAR_CARD, border=SIDEBAR_BORDER,
                   radius=12, border_width=2, shadow=False)
        draw_text(
            surface, "PIECES", 11, (self.score_rect.x + 14, self.score_rect.y + 10),
            color=ACCENT_YELLOW, bold=True,
        )
        board = game.board
        rows = [
            (RED, "Purple", board.red_left, board.red_kings),
            (BLUE, "Green", board.blue_left, board.blue_kings),
        ]
        for i, (color, name, left, kings) in enumerate(rows):
            y = self.score_rect.y + 34 + i * 68
            draw_piece_icon(
                surface, (self.score_rect.x + 28, y + 16), color,
                radius=12, king=kings > 0,
            )
            if mode == "cpu":
                tag = "(You)" if color == human_color else "(AI)"
            else:
                tag = "(P1)" if color == human_color else "(P2)"
            draw_text(
                surface, f"{name} {tag}", 14, (self.score_rect.x + 50, y),
                color=TEXT_COLOR, bold=True,
            )
            count_text = f"{left} left" + (f" · {kings}K" if kings else "")
            draw_text(
                surface, count_text, 11, (self.score_rect.x + 50, y + 21),
                color=MUTED_TEXT,
            )
            bar_x = self.score_rect.x + 14
            bar_w = self.score_rect.width - 28
            bar_y = y + 46
            bar_rect = pygame.Rect(bar_x, bar_y, bar_w, 10)
            pygame.draw.rect(surface, INK, bar_rect, border_radius=5)
            pygame.draw.rect(surface, SIDEBAR_BORDER, bar_rect, 1, border_radius=5)
            fill_w = int((bar_w - 2) * (max(0, left) / 12))
            if fill_w > 0:
                fill_rect = pygame.Rect(bar_x + 1, bar_y + 1, fill_w, 8)
                pygame.draw.rect(surface, color, fill_rect, border_radius=4)

        # Status card.
        draw_panel(surface, self.status_rect, SIDEBAR_CARD, border=SIDEBAR_BORDER,
                   radius=12, border_width=2, shadow=False)
        draw_text(
            surface, "STATUS", 11, (self.status_rect.x + 14, self.status_rect.y + 10),
            color=ACCENT_YELLOW, bold=True,
        )
        ai_color = BLUE if human_color == RED else RED
        if ai_thinking:
            dots = "." * (1 + int(self.time * 3) % 3)
            status_text = f"AI thinking{dots}"
            status_color = ai_color
            sub_text = f"Searching depth {ai_depth}"
        elif game.must_continue is not None:
            status_text = "Continue jumping!"
            status_color = ACCENT_YELLOW
            sub_text = "Multi-capture must finish"
        else:
            status_text = f"{color_name(game.turn)} to move"
            status_color = turn_color(game.turn)
            if mode == "cpu":
                sub_text = "Your move" if game.turn == human_color else "AI to move"
            else:
                sub_text = (
                    "Player 1" if game.turn == human_color else "Player 2"
                )
        draw_text(
            surface, status_text, 19,
            (self.status_rect.x + 14, self.status_rect.y + 34),
            color=status_color, bold=True, outline=INK, outline_width=1,
        )
        draw_text(
            surface, sub_text, 12,
            (self.status_rect.x + 14, self.status_rect.y + 65),
            color=MUTED_TEXT,
        )

        # Buttons.
        for button in self.buttons:
            button.draw(surface, mouse_pos)

        # Move history.
        draw_panel(surface, self.history_rect, SIDEBAR_CARD, border=SIDEBAR_BORDER,
                   radius=12, border_width=2, shadow=False)
        draw_text(
            surface, "MOVE HISTORY", 11, (self.history_rect.x + 14, self.history_rect.y + 10),
            color=ACCENT_YELLOW, bold=True,
        )
        if not game.history:
            draw_text(
                surface, "No moves yet — ante up!", 12,
                (self.history_rect.x + 14, self.history_rect.y + 38),
                color=MUTED_TEXT,
            )
        else:
            entries = game.history[-9:]
            start_number = len(game.history) - len(entries) + 1
            for i, entry in enumerate(entries):
                y = self.history_rect.y + 36 + i * 21
                if i % 2 == 0:
                    row_bg = pygame.Rect(
                        self.history_rect.x + 8, y - 1,
                        self.history_rect.width - 16, 20,
                    )
                    pygame.draw.rect(surface, (23, 31, 58), row_bg, border_radius=4)
                draw_text(
                    surface, f"{start_number + i}.", 11,
                    (self.history_rect.x + 12, y), color=(110, 126, 170),
                )
                dot_color = RED if entry["color"] == "purple" else BLUE
                pygame.draw.circle(surface, INK, (self.history_rect.x + 44, y + 9), 7)
                pygame.draw.circle(surface, dot_color, (self.history_rect.x + 44, y + 9), 5)
                notation_color = ACCENT_YELLOW if entry.get("captures", 0) > 0 else TEXT_COLOR
                draw_text(
                    surface, entry["text"], 13,
                    (self.history_rect.x + 56, y),
                    color=notation_color, bold=entry.get("captures", 0) > 0,
                )

        # Footer hints.
        draw_text(
            surface, "Click a piece, then a square.", 10,
            (SIDEBAR_X + 18, 838), color=MUTED_TEXT,
        )
        draw_text(
            surface, "Captures are mandatory.", 10,
            (SIDEBAR_X + 18, 854), color=(128, 143, 186),
        )
        draw_text(
            surface, "Multi-jumps chain automatically.", 10,
            (SIDEBAR_X + 18, 870), color=(128, 143, 186),
        )


class ResultScreen:
    def __init__(self):
        self.visible = False
        self.confetti = Confetti(WIDTH, HEIGHT)
        self.time = 0.0
        card = pygame.Rect(250, 192, 560, 470)
        self.card_rect = card
        self.play_again_button = Button(
            (card.x + 50, card.y + 326, card.w - 100, 58),
            "Play Again",
            action="play_again",
            kind="primary",
        )
        self.menu_button = Button(
            (card.x + 50, card.y + 396, card.w - 100, 46),
            "Main Menu",
            action="menu",
            kind="outline",
        )
        self.buttons = [self.play_again_button, self.menu_button]
        self.result = None
        self.move_count = 0

    def show(self, result, move_count):
        self.result = result
        self.move_count = move_count
        self.visible = True
        self.time = 0.0
        self.confetti = Confetti(WIDTH, HEIGHT)
        if not result.get("is_draw"):
            self.confetti.burst(110)
        for button in self.buttons:
            button.hover = 0.0

    def hide(self):
        self.visible = False

    def update(self, dt, mouse_pos):
        if not self.visible:
            return
        self.time += dt
        self.confetti.update(dt)
        for button in self.buttons:
            button.update(dt, mouse_pos)

    def handle_event(self, event):
        if not self.visible:
            return None
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return "play_again"
            if event.key == pygame.K_ESCAPE:
                return "menu"
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for button in self.buttons:
                if button.hit(event.pos):
                    return button.action
        return None

    def draw(self, surface, mouse_pos=None):
        if not self.visible or self.result is None:
            return
        mouse_pos = mouse_pos or pygame.mouse.get_pos()
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((6, 9, 22, 196))
        surface.blit(overlay, (0, 0))
        self.confetti.draw(surface)

        accent = self.result["accent"]
        draw_panel(
            surface, self.card_rect, (25, 33, 64),
            border=accent, radius=22, border_width=4,
        )
        top_strip = pygame.Rect(
            self.card_rect.x + 28, self.card_rect.y + 14, 76, 6
        )
        pygame.draw.rect(surface, ACCENT_YELLOW, top_strip, border_radius=3)

        emblem_center = (self.card_rect.centerx, self.card_rect.y + 74)
        pulse = 1.0 + 0.04 * math.sin(self.time * 3.0)
        draw_piece_icon(
            surface,
            emblem_center,
            accent if not self.result.get("is_draw") else ACCENT_YELLOW,
            radius=int(30 * pulse),
            king=not self.result.get("is_draw"),
        )
        draw_text(
            surface,
            self.result["title"],
            46,
            (self.card_rect.centerx, self.card_rect.y + 142),
            color=PANEL_CREAM,
            bold=True,
            outline=INK,
            shadow=accent,
            anchor="center",
            shadow_offset=(4, 5),
            outline_width=2,
        )
        draw_text(
            surface,
            self.result["subtitle"],
            20,
            (self.card_rect.centerx, self.card_rect.y + 192),
            color=TEXT_COLOR,
            bold=True,
            anchor="center",
        )
        draw_text(
            surface,
            self.result["detail"],
            14,
            (self.card_rect.centerx, self.card_rect.y + 224),
            color=MUTED_TEXT,
            anchor="center",
        )
        draw_text(
            surface,
            f"TOTAL MOVES: {self.move_count}",
            13,
            (self.card_rect.centerx, self.card_rect.y + 264),
            color=ACCENT_YELLOW,
            bold=True,
            anchor="center",
        )

        for button in self.buttons:
            button.draw(surface, mouse_pos)
        draw_text(
            surface,
            "Enter: play again  ·  Esc: main menu",
            12,
            (self.card_rect.centerx, self.card_rect.bottom - 16),
            color=(133, 148, 190),
            anchor="center",
        )
