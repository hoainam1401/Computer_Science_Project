import sys
import time
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy

import pygame

from checkers.constants import (BLUE, BOARD_WIDTH, HEADER_HEIGHT, HEIGHT, RED,
                                SQUARE_SIZE, WIDTH)
from checkers.game import Game
from checkers.sounds import SoundManager
from checkers.ui import HUD, Menu, ResultScreen, make_scanlines
from minimax.algorithm import minimax

FPS = 60


def get_row_col_from_mouse(pos):
    x, y = pos
    row = (y - HEADER_HEIGHT) // SQUARE_SIZE
    col = x // SQUARE_SIZE
    return row, col


class Application:
    def __init__(self, start_mode=None, start_depth=3, start_color=RED):
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        pygame.font.init()
        self.win = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Checkers")
        self.clock = pygame.time.Clock()
        self.sounds = SoundManager()
        self.menu = Menu(self.sounds)
        self.hud = HUD(self.sounds)
        self.result_screen = ResultScreen()
        self.scanlines = make_scanlines((WIDTH, HEIGHT))

        self.executor = ThreadPoolExecutor(max_workers=1)
        self.state = "menu"
        self.mode = "pvp"
        self.depth = 3
        self.human_color = start_color
        self.ai_color = BLUE if start_color == RED else RED
        self.game = None
        self.ai_future = None
        self.ai_started_at = 0.0
        self.ai_generation = 0
        self.ai_gen = 0
        self.running = True

        if start_mode is not None:
            self.start_game(start_mode, start_depth, start_color)

    # ------------------------------------------------------------- game flow
    def start_game(self, mode, depth, human_color=RED):
        self._cancel_ai()
        self.mode = mode
        self.depth = depth
        self.human_color = human_color
        self.ai_color = BLUE if human_color == RED else RED
        self.menu.mode = mode
        self.menu.depth = depth
        self.menu.color = human_color
        starting_color = human_color if mode == "pvp" else RED
        self.game = Game(
            self.win, self.sounds, starting_color=starting_color
        )
        self.result_screen.hide()
        self.state = "playing"
        self.ai_future = None

    def _go_menu(self):
        self._cancel_ai()
        self.result_screen.hide()
        self.state = "menu"
        self.game = None
        self.ai_future = None

    def _cancel_ai(self):
        self.ai_generation += 1
        self.ai_gen = self.ai_generation
        self.ai_future = None
        try:
            self.executor.shutdown(wait=False, cancel_futures=True)
        except TypeError:  # pragma: no cover - older Python
            self.executor.shutdown(wait=False)
        self.executor = ThreadPoolExecutor(max_workers=1)

    def _finish_game(self, result):
        self._cancel_ai()
        self.ai_future = None
        self.state = "game_over"
        self.result_screen.show(result, len(self.game.history))
        if self.sounds and not result.get("is_draw"):
            self.sounds.play("win")

    def _undo(self):
        if self.game is None or not self.game.snapshots:
            return
        self._cancel_ai()
        self.ai_future = None
        if self.mode == "pvp":
            self.game.undo()
        else:
            while self.game.snapshots:
                self.game.undo()
                if self.game.turn == self.human_color:
                    break
        self.result_screen.hide()
        self.state = "playing"

    def _handle_hud_action(self, action):
        if action is None:
            return
        if action == "undo":
            self._undo()
        elif action == "restart":
            if self.sounds:
                self.sounds.play("click")
            self.start_game(self.mode, self.depth, self.human_color)
        elif action == "menu":
            if self.sounds:
                self.sounds.play("click")
            self._go_menu()
        elif action == "mute":
            self.sounds.toggle_mute()

    # ------------------------------------------------------------- AI driver
    def _update_ai(self):
        if self.mode != "cpu" or self.state != "playing" or self.game is None:
            return
        game = self.game
        if game.result() is not None:
            return
        if (
            game.turn == self.ai_color
            and not game.is_animating()
            and game.must_continue is None
        ):
            if self.ai_future is None:
                board_copy = deepcopy(game.get_board())
                self.ai_generation += 1
                self.ai_gen = self.ai_generation
                self.ai_started_at = time.monotonic()
                self.ai_future = self.executor.submit(
                    minimax,
                    board_copy,
                    self.depth,
                    self.ai_color == BLUE,
                    game,
                )
            elif self.ai_future.done():
                if time.monotonic() - self.ai_started_at < 0.18:
                    return
                future = self.ai_future
                self.ai_future = None
                try:
                    _, new_board = future.result()
                except Exception:
                    new_board = None
                if (
                    new_board is not None
                    and self.ai_gen == self.ai_generation
                    and self.state == "playing"
                    and self.mode == "cpu"
                    and self.game.turn == self.ai_color
                ):
                    self.game.ai_move(new_board)

    # --------------------------------------------------------------- events
    def _process_menu(self, events):
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN and event.key == pygame.K_m:
                self.sounds.toggle_mute()
                continue
            action = self.menu.handle_event(event)
            if action and action[0] == "start":
                if self.sounds:
                    self.sounds.play("click")
                self.start_game(action[1], action[2], action[3])

    def _process_playing(self, events):
        game = self.game
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self._go_menu()
                    return
                if event.key == pygame.K_r:
                    if self.sounds:
                        self.sounds.play("click")
                    self.start_game(self.mode, self.depth, self.human_color)
                    return
                if event.key == pygame.K_m:
                    self.sounds.toggle_mute()
                    continue
                if event.key == pygame.K_u or (
                    event.key == pygame.K_z and event.mod & pygame.KMOD_CTRL
                ):
                    self._undo()
                    continue
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if pos[0] < BOARD_WIDTH:
                    if self.mode == "cpu" and game.turn == self.ai_color:
                        continue
                    if game.is_animating() or game.result() is not None:
                        continue
                    row, col = get_row_col_from_mouse(pos)
                    if 0 <= row < 8 and 0 <= col < 8:
                        game.select(row, col)
                else:
                    action = self.hud.button_action(pos, game)
                    self._handle_hud_action(action)
                    if self.state != "playing":
                        return

    def _process_game_over(self, events):
        for event in events:
            if event.type == pygame.QUIT:
                self.running = False
                return
            action = self.result_screen.handle_event(event)
            if action == "play_again":
                if self.sounds:
                    self.sounds.play("click")
                self.start_game(self.mode, self.depth, self.human_color)
                return
            if action == "menu":
                if self.sounds:
                    self.sounds.play("click")
                self._go_menu()
                return

    # ----------------------------------------------------------------- loop
    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            mouse_pos = pygame.mouse.get_pos()
            events = pygame.event.get()

            if self.state == "menu":
                self._process_menu(events)
            elif self.state == "playing":
                self._process_playing(events)
                if self.state == "playing":
                    self.game.update_effects(dt)
                    self._update_ai()
                    result = self.game.result()
                    if result is not None and not self.game.is_animating():
                        self._finish_game(result)
            elif self.state == "game_over":
                self._process_game_over(events)

            # Render current state.
            if self.state == "menu":
                self.menu.update(dt, mouse_pos)
                self.menu.draw(self.win, mouse_pos)
            elif self.state == "playing":
                self.hud.update(dt, mouse_pos, self.game)
                ai_thinking = (
                    self.mode == "cpu"
                    and self.game.turn == self.ai_color
                    and self.game.result() is None
                )
                self.game.draw(
                    self.win,
                    mouse_pos,
                    ai_thinking=ai_thinking,
                    ai_depth=self.depth,
                    ai_color=self.ai_color,
                )
                self.hud.draw(
                    self.win,
                    self.game,
                    self.mode,
                    self.depth,
                    mouse_pos,
                    ai_thinking=ai_thinking,
                    ai_depth=self.depth,
                    human_color=self.human_color,
                )
            else:
                self.result_screen.update(dt, mouse_pos)
                self.game.update_effects(dt)
                self.game.draw(self.win, mouse_pos, ai_color=self.ai_color)
                self.hud.update(dt, mouse_pos, self.game)
                self.hud.draw(
                    self.win,
                    self.game,
                    self.mode,
                    self.depth,
                    mouse_pos,
                    human_color=self.human_color,
                )
                self.result_screen.draw(self.win, mouse_pos)

            self.win.blit(self.scanlines, (0, 0))
            pygame.display.flip()

        try:
            self.executor.shutdown(wait=False, cancel_futures=True)
        except TypeError:  # pragma: no cover
            self.executor.shutdown(wait=False)
        pygame.quit()


def main():
    args = sys.argv[1:]
    mode = None
    depth = 3
    color = RED
    usage = "Usage: main.py [pvp|cpu] [depth] [purple|green]"
    if args:
        if args[0] not in ("pvp", "cpu"):
            print(usage)
            print("Run without arguments to open the interactive menu.")
            return
        mode = args[0]
        if len(args) >= 2:
            try:
                depth = max(1, int(args[1]))
            except ValueError:
                print(usage)
                return
        if len(args) >= 3:
            choice = args[2].lower()
            if choice in ("purple", "red"):
                color = RED
            elif choice in ("green", "blue"):
                color = BLUE
            else:
                print(usage)
                return
    app = Application(mode, depth, color)
    app.run()


if __name__ == "__main__":
    main()
