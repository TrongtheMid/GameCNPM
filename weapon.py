"""
weapon.py — Class Weapon và SlashEffect cho hệ thống chiến đấu.
"""

import pygame
import math
from settings import ATTACK_RANGE, ATTACK_ARC, ATTACK_DURATION
from utils import direction_to_angle, angle_diff


class SlashEffect:
    """Hiệu ứng chém hình cung."""

    def __init__(self, x, y, angle_deg, damage, owner):
        self.x = x
        self.y = y
        self.damage = damage
        self.owner = owner
        self.angle = angle_deg
        self.range = ATTACK_RANGE
        self.arc = ATTACK_ARC
        self.duration = ATTACK_DURATION
        self.timer = 0
        self.alive = True
        self.hit_targets = set()

        # Offset vị trí theo hướng
        rad = math.radians(self.angle)
        self.x += math.cos(rad) * 20
        self.y += math.sin(rad) * 20

    def update(self, dt_ms):
        self.timer += dt_ms
        if self.timer >= self.duration:
            self.alive = False

    def check_hit(self, target_x, target_y, target_id):
        """Kiểm tra target có trong vùng chém không."""
        if target_id in self.hit_targets:
            return False

        dx = target_x - self.x
        dy = target_y - self.y
        dist = math.sqrt(dx * dx + dy * dy)

        if dist > self.range:
            return False

        target_angle = math.degrees(math.atan2(dy, dx))
        diff = abs(angle_diff(self.angle, target_angle))

        if diff <= self.arc / 2:
            self.hit_targets.add(target_id)
            return True
        return False

    def render(self, surface, camera):
        if not self.alive:
            return

        progress = self.timer / self.duration
        sx, sy = camera.apply(self.x, self.y)

        # Vẽ cung chém
        alpha = int(200 * (1 - progress))
        sweep = self.arc * (1 - progress * 0.3)
        current_range = self.range * (0.5 + progress * 0.5)

        slash_surf = pygame.Surface((int(current_range * 2 + 10),
                                      int(current_range * 2 + 10)),
                                     pygame.SRCALPHA)
        center = (int(current_range + 5), int(current_range + 5))

        start_angle = math.radians(self.angle - sweep / 2)
        end_angle = math.radians(self.angle + sweep / 2)

        # Vẽ nhiều lớp arc cho hiệu ứng sáng
        for i in range(3):
            r = current_range - i * 8
            if r < 5:
                break
            a = max(10, alpha - i * 50)
            color = (255, 255, 200 - i * 40, a)

            points = [center]
            steps = 12
            for s in range(steps + 1):
                t = s / steps
                angle = start_angle + (end_angle - start_angle) * t
                px = center[0] + math.cos(angle) * r
                py = center[1] + math.sin(angle) * r
                points.append((int(px), int(py)))

            if len(points) >= 3:
                pygame.draw.polygon(slash_surf, color, points)

        # Vẽ viền sáng
        edge_points = []
        for s in range(13):
            t = s / 12
            angle = start_angle + (end_angle - start_angle) * t
            px = center[0] + math.cos(angle) * current_range
            py = center[1] + math.sin(angle) * current_range
            edge_points.append((int(px), int(py)))
        if len(edge_points) >= 2:
            line_alpha = max(10, alpha)
            line_color = (255, 255, 255, line_alpha)
            # Draw individual lines since aalines doesn't support alpha well
            for j in range(len(edge_points) - 1):
                line_surf = pygame.Surface(slash_surf.get_size(), pygame.SRCALPHA)
                pygame.draw.line(line_surf, line_color,
                                 edge_points[j], edge_points[j + 1], 2)
                slash_surf.blit(line_surf, (0, 0))

        surface.blit(slash_surf,
                     (sx - int(current_range + 5),
                      sy - int(current_range + 5)))


class Weapon:
    """Quản lý vũ khí của player."""

    def __init__(self):
        self.slash_effects = []

    def attack(self, x, y, angle_deg, damage):
        """Tạo slash effect mới. angle_deg: góc chém (degrees)."""
        effect = SlashEffect(x, y, angle_deg, damage, "player")
        self.slash_effects.append(effect)
        return effect

    def update(self, dt_ms):
        for effect in self.slash_effects:
            effect.update(dt_ms)
        self.slash_effects = [e for e in self.slash_effects if e.alive]

    def render(self, surface, camera):
        for effect in self.slash_effects:
            effect.render(surface, camera)

    @property
    def active_slashes(self):
        return self.slash_effects
