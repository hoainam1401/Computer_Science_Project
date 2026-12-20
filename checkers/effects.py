import math
import random

import pygame


def ease_out_cubic(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_quad(t):
    t = max(0.0, min(1.0, t))
    return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2


def lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def vertical_gradient(size, top_color, bottom_color):
    width, height = size
    surface = pygame.Surface((width, height))
    for y in range(height):
        t = y / max(1, height - 1)
        pygame.draw.line(
            surface, lerp_color(top_color, bottom_color, t), (0, y), (width, y)
        )
    return surface


class Particle:
    __slots__ = (
        "x", "y", "vx", "vy", "color", "radius", "life", "max_life",
        "gravity", "drag", "spin", "rotation",
    )

    def __init__(self, x, y, color, vx=0.0, vy=0.0, life=0.6, radius=4.0,
                 gravity=420.0, drag=0.98):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.color = tuple(color[:3])
        self.radius = float(radius)
        self.life = float(life)
        self.max_life = float(life)
        self.gravity = float(gravity)
        self.drag = float(drag)
        self.spin = random.uniform(-8.0, 8.0)
        self.rotation = random.uniform(0, math.tau)

    def update(self, dt):
        self.vy += self.gravity * dt
        self.vx *= self.drag ** (dt * 60)
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.rotation += self.spin * dt
        self.life -= dt
        return self.life > 0

    def draw(self, surface):
        t = max(0.0, self.life / self.max_life)
        alpha = int(255 * min(1.0, t * 1.6))
        radius = max(1, int(self.radius * (0.35 + 0.65 * t)))
        pygame.draw.circle(
            surface, (*self.color, alpha), (int(self.x), int(self.y)), radius
        )


class Shockwave:
    __slots__ = ("x", "y", "color", "max_radius", "life", "max_life")

    def __init__(self, x, y, color, max_radius=78.0, life=0.42):
        self.x = float(x)
        self.y = float(y)
        self.color = tuple(color[:3])
        self.max_radius = float(max_radius)
        self.life = float(life)
        self.max_life = float(life)

    def update(self, dt):
        self.life -= dt
        return self.life > 0

    def draw(self, surface):
        t = 1.0 - max(0.0, self.life / self.max_life)
        radius = max(1, int(self.max_radius * ease_out_cubic(t)))
        alpha = int(200 * (1.0 - t))
        if alpha <= 0:
            return
        pygame.draw.circle(
            surface, (*self.color, alpha), (int(self.x), int(self.y)), radius, 4
        )


class FloatingText:
    __slots__ = ("text", "x", "y", "color", "font", "life", "max_life", "rise")

    def __init__(self, text, x, y, color, font=None, life=0.95, rise=46.0):
        self.text = text
        self.x = float(x)
        self.y = float(y)
        self.color = tuple(color[:3])
        self.font = font or pygame.font.SysFont("Arial", 24, bold=True)
        self.life = float(life)
        self.max_life = float(life)
        self.rise = float(rise)

    def update(self, dt):
        self.life -= dt
        self.y -= self.rise * dt
        return self.life > 0

    def draw(self, surface):
        t = max(0.0, self.life / self.max_life)
        alpha = int(255 * min(1.0, t * 2.0))
        rendered = self.font.render(self.text, True, self.color)
        shadow = self.font.render(self.text, True, (0, 0, 0))
        rendered.set_alpha(alpha)
        shadow.set_alpha(int(alpha * 0.6))
        rect = rendered.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(shadow, rect.move(2, 2))
        surface.blit(rendered, rect)


class ConfettiParticle:
    __slots__ = ("x", "y", "vx", "vy", "color", "size", "angle", "spin",
                 "life", "max_life", "sway", "phase")

    def __init__(self, x, y, color, vx, vy, size, life, angle=0.0, spin=0.0,
                 sway=0.0):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = tuple(color[:3])
        self.size = size
        self.angle = angle
        self.spin = spin
        self.life = life
        self.max_life = life
        self.sway = sway
        self.phase = random.uniform(0, math.tau)

    def update(self, dt):
        self.phase += dt * 4.0
        self.vy += 120.0 * dt
        self.x += (self.vx + math.sin(self.phase) * self.sway) * dt
        self.y += self.vy * dt
        self.angle += self.spin * dt
        self.life -= dt
        return self.life > 0 and self.y < 980

    def draw(self, surface):
        alpha = int(255 * min(1.0, max(0.0, self.life) * 2.0))
        piece = pygame.Surface((self.size * 2, self.size), pygame.SRCALPHA)
        piece.fill((*self.color, alpha))
        rotated = pygame.transform.rotate(piece, math.degrees(self.angle))
        rect = rotated.get_rect(center=(int(self.x), int(self.y)))
        surface.blit(rotated, rect)


class Confetti:
    COLORS = [
        (255, 94, 86), (62, 166, 255), (255, 210, 63), (74, 222, 128),
        (190, 120, 255), (255, 246, 222),
    ]

    def __init__(self, width=1060, height=900):
        self.width = width
        self.height = height
        self.particles = []

    def burst(self, count=90):
        for _ in range(count):
            x = random.uniform(0, self.width)
            y = random.uniform(-self.height * 0.4, 0)
            self.particles.append(
                ConfettiParticle(
                    x=x,
                    y=y,
                    color=random.choice(self.COLORS),
                    vx=random.uniform(-40, 40),
                    vy=random.uniform(120, 300),
                    size=random.randint(5, 11),
                    life=random.uniform(2.5, 5.0),
                    angle=random.uniform(0, math.tau),
                    spin=random.uniform(-4, 4),
                    sway=random.uniform(20, 70),
                )
            )

    def update(self, dt):
        self.particles = [p for p in self.particles if p.update(dt)]

    def draw(self, surface):
        for particle in self.particles:
            particle.draw(surface)


def spawn_burst(particles, x, y, color, count=18, speed=(90, 320)):
    for _ in range(count):
        angle = random.uniform(0, math.tau)
        velocity = random.uniform(*speed)
        particles.append(
            Particle(
                x,
                y,
                color,
                vx=math.cos(angle) * velocity,
                vy=math.sin(angle) * velocity - random.uniform(30, 130),
                life=random.uniform(0.35, 0.75),
                radius=random.uniform(2.5, 5.5),
            )
        )
