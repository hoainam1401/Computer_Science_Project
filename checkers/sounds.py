import math
from array import array

import pygame


class SoundManager:
    """Small synthesized sound board; degrades silently when audio is unavailable."""

    def __init__(self):
        self.enabled = False
        self.muted = False
        self.sounds = {}
        try:
            if pygame.mixer.get_init() is None:
                pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
            self.enabled = True
            self._build_sounds()
        except Exception:
            self.enabled = False

    def _tone_bytes(self, notes, rate, volume=0.28):
        samples = array("h")
        for freq, duration, end_freq in notes:
            total = max(1, int(rate * duration))
            for i in range(total):
                t = i / rate
                progress = i / total
                current_freq = freq + (end_freq - freq) * progress
                attack = min(1.0, i / max(1, rate * 0.004))
                decay = (1.0 - progress) ** 1.7
                envelope = attack * decay
                value = int(
                    32767
                    * volume
                    * envelope
                    * math.sin(2.0 * math.pi * current_freq * t)
                )
                samples.append(value)
                samples.append(value)
        return samples.tobytes()

    def _build_sounds(self):
        init = pygame.mixer.get_init()
        if not init:
            raise RuntimeError("Mixer not initialized")
        rate = init[0]
        specs = {
            "select": [(680, 0.045, 680)],
            "move": [(360, 0.07, 300)],
            "capture": [(300, 0.09, 180), (170, 0.12, 90)],
            "king": [(523, 0.09, 523), (659, 0.09, 659), (784, 0.16, 784)],
            "win": [
                (523, 0.12, 523),
                (659, 0.12, 659),
                (784, 0.12, 784),
                (1047, 0.28, 1047),
            ],
            "undo": [(320, 0.07, 220), (220, 0.07, 160)],
            "click": [(620, 0.035, 620)],
            "error": [(150, 0.12, 110)],
        }
        for name, notes in specs.items():
            self.sounds[name] = pygame.mixer.Sound(
                buffer=self._tone_bytes(notes, rate)
            )
            self.sounds[name].set_volume(0.35)

    def play(self, name):
        if not self.enabled or self.muted:
            return
        sound = self.sounds.get(name)
        if sound is not None:
            try:
                sound.play()
            except Exception:
                pass

    def toggle_mute(self):
        self.muted = not self.muted
        return not self.muted

    @property
    def label(self):
        if not self.enabled or self.muted:
            return "Sound: Off"
        return "Sound: On"
