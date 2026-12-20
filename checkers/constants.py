from pathlib import Path

import pygame

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"

# Layout: board + header on the left, control sidebar on the right.
BOARD_WIDTH = 800
SIDEBAR_WIDTH = 260
WIDTH, HEIGHT = BOARD_WIDTH + SIDEBAR_WIDTH, 900
ROWS, COLS = 8, 8
SQUARE_SIZE = BOARD_WIDTH // COLS
HEADER_HEIGHT = 100
SIDEBAR_X = BOARD_WIDTH

# Background / chrome (Balatro-inspired deep navy + candy accents)
BACKGROUND = (15, 19, 36)
SIDEBAR_BG = (14, 19, 39)
SIDEBAR_CARD = (28, 37, 70)
SIDEBAR_CARD_HOVER = (43, 56, 104)
SIDEBAR_BORDER = (78, 98, 160)
HEADER_BG = (24, 31, 62)
TEXT_COLOR = (255, 246, 222)
MUTED_TEXT = (154, 169, 214)
ACCENT = (255, 94, 86)
ACCENT_BLUE = (62, 166, 255)
ACCENT_YELLOW = (255, 210, 63)
ACCENT_GREEN = (74, 222, 128)
INK = (10, 14, 28)
PANEL_CREAM = (247, 238, 215)

# Board
BOARD_BG = (21, 27, 50)
BOARD_BORDER = (246, 235, 205)
LIGHT_SQUARE = (124, 144, 208)
DARK_SQUARE = (46, 60, 114)
LAST_MOVE = (255, 210, 63)
SELECTED_HIGHLIGHT = (255, 210, 63)
VALID_MOVE = (74, 222, 128)
CAPTURE_HINT = (255, 94, 86)
HOVER_TINT = (255, 255, 255)
LABEL_COLOR = (246, 235, 205)

# Pieces (historical names: RED = purple piece, BLUE = green piece)
RED = (190, 120, 255)  # Purple
BLUE = (74, 222, 128)  # Green
PIECE_OUTLINE = (250, 240, 214)
PIECE_SHADOW = (0, 0, 0, 110)

# UI accents
PURPLE_NAME = "Purple"
GREEN_NAME = "Green"
WINNER_BG = (40, 167, 69)
WARNING_COLOR = (255, 160, 72)
CROWN_GOLD = (255, 200, 60)

# Legacy aliases kept for compatibility.
GRAY = DARK_SQUARE
COMMENT = BOARD_BORDER
PINK = PIECE_OUTLINE
PURPLE = RED
GREEN = BLUE

try:
    CROWN = pygame.transform.smoothscale(
        pygame.image.load(str(ASSETS_DIR / "crown.png")), (44, 25)
    )
except Exception:  # pragma: no cover - fallback if asset is missing/corrupt
    CROWN = pygame.Surface((44, 25), pygame.SRCALPHA)
