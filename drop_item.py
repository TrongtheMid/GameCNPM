"""
drop_item.py — Vật phẩm rơi trên mặt đất khi quái chết.
"""

import pygame
import math
import random

PICKUP_RANGE = 55   # pixels


class DroppedItem:
    def __init__(self, x, y, item):
        self.x    = float(x) + random.uniform(-18, 18)
        self.y    = float(y) + random.uniform(-18, 18)
        self.item = item
        self.alive    = True
        self.timer    = 0
        self.lifetime = 60_000          # biến mất sau 60 giây
        self._bob_off = random.uniform(0, math.pi * 2)
        self.near     = False           # player gần, highlight

    @property
    def grid_x(self):
        return int(self.x) // 48

    @property
    def grid_y(self):
        return int(self.y) // 48

    # ── update ────────────────────────────────────────────────
    def update(self, dt_ms, player_x, player_y):
        self.timer    += dt_ms
        self.lifetime -= dt_ms
        if self.lifetime <= 0:
            self.alive = False
            return
        dx = self.x - player_x
        dy = self.y - player_y
        self.near = (dx * dx + dy * dy) <= PICKUP_RANGE * PICKUP_RANGE

    def can_pickup(self, px, py):
        dx, dy = self.x - px, self.y - py
        return dx * dx + dy * dy <= PICKUP_RANGE * PICKUP_RANGE

    # ── render ────────────────────────────────────────────────
    def render(self, surface, camera):
        if not self.alive:
            return
        sx, sy = camera.apply(self.x, self.y)
        bob = math.sin(self.timer / 350 + self._bob_off) * 3
        sy += bob

        c1 = self.item.color
        c2 = self.item.color2

        # glow nếu gần
        if self.near:
            gl = pygame.Surface((36, 36), pygame.SRCALPHA)
            pygame.draw.circle(gl, (*c1, 70), (18, 18), 16)
            surface.blit(gl, (int(sx) - 18, int(sy) - 18))

        pygame.draw.circle(surface, c1,  (int(sx), int(sy)), 9)
        pygame.draw.circle(surface, c2,  (int(sx), int(sy)), 5)
        pygame.draw.circle(surface, (255, 255, 255), (int(sx) - 2, int(sy) - 3), 2)
        pygame.draw.circle(surface, (0, 0, 0), (int(sx), int(sy)), 9, 1)

        # nhãn "F" khi gần
        if self.near:
            font = pygame.font.SysFont("Segoe UI", 12, bold=True)
            txt = font.render("[F]", True, (255, 255, 200))
            surface.blit(txt, (int(sx) - txt.get_width() // 2, int(sy) - 22))
