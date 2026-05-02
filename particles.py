"""
particles.py — Hệ thống particle cho hiệu ứng visual.
"""

import pygame
import random
import math
from settings import PARTICLE_GRAVITY


class Particle:
    """Một particle đơn lẻ."""

    def __init__(self, x, y, vx, vy, color, size, lifetime, gravity=True, fade=True):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.size = size
        self.max_lifetime = lifetime
        self.lifetime = lifetime
        self.gravity = gravity
        self.fade = fade
        self.alive = True
        self.current_size = size

    def update(self, dt_ms):
        factor = dt_ms / 16.67
        self.x += self.vx * factor
        self.y += self.vy * factor
        if self.gravity:
            self.vy += PARTICLE_GRAVITY * factor
        self.lifetime -= dt_ms
        if self.lifetime <= 0:
            self.alive = False
        progress = max(0, self.lifetime / self.max_lifetime)
        self.current_size = max(1, int(self.size * progress))

    def render(self, surface, camera):
        if not self.alive:
            return
        sx, sy = camera.apply(self.x, self.y)
        if not (0 <= sx < surface.get_width() + 20 and 0 <= sy < surface.get_height() + 20):
            return
        progress = max(0, self.lifetime / self.max_lifetime)
        alpha = int(255 * progress) if self.fade else 255
        try:
            color = (*self.color[:3], alpha)
            s = self.current_size * 2 + 2
            ps = pygame.Surface((s, s), pygame.SRCALPHA)
            pygame.draw.circle(ps, color, (s // 2, s // 2), self.current_size)
            surface.blit(ps, (sx - s // 2, sy - s // 2))
        except (ValueError, TypeError):
            pass


class ParticleSystem:
    """Quản lý tất cả particles trong game."""

    def __init__(self):
        self.particles = []

    def update(self, dt_ms):
        for p in self.particles:
            p.update(dt_ms)
        self.particles = [p for p in self.particles if p.alive]

    def render(self, surface, camera):
        for p in self.particles:
            p.render(surface, camera)

    def _emit(self, x, y, count, color, size_range, lifetime_range,
              speed_range, gravity=True, angle_range=None, base_angle=None):
        """Helper chung cho emit particles."""
        for _ in range(count):
            if base_angle is not None and angle_range is not None:
                a = math.radians(base_angle) + random.uniform(-angle_range, angle_range)
            else:
                a = random.uniform(0, 2 * math.pi)
            speed = random.uniform(*speed_range)
            vx = math.cos(a) * speed
            vy = math.sin(a) * speed
            size = random.randint(*size_range)
            lifetime = random.randint(*lifetime_range)
            r = min(255, max(0, color[0] + random.randint(-20, 20)))
            g = min(255, max(0, color[1] + random.randint(-20, 20)))
            b = min(255, max(0, color[2] + random.randint(-20, 20)))
            self.particles.append(
                Particle(x, y, vx, vy, (r, g, b), size, lifetime, gravity=gravity)
            )

    def emit_hit(self, x, y, color=(255, 200, 100), count=8):
        self._emit(x, y, count, color, (2, 4), (200, 500), (1, 4))

    def emit_death(self, x, y, color=(200, 50, 50), count=20):
        self._emit(x, y, count, color, (3, 6), (400, 800), (2, 6))

    def emit_xp(self, x, y, count=12):
        self._emit(x, y, count, (50, 200, 230), (2, 4), (500, 900), (1, 3), gravity=False)

    def emit_levelup(self, x, y, count=30):
        self._emit(x, y, count, (255, 215, 40), (3, 5), (600, 1000), (2, 5), gravity=False)

    def emit_slash(self, x, y, angle_deg, color=(255, 255, 200), count=6):
        self._emit(x, y, count, color, (2, 3), (150, 350), (2, 5),
                   gravity=False, base_angle=angle_deg, angle_range=0.5)

    @property
    def count(self):
        return len(self.particles)
