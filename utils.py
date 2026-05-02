"""
utils.py — Hàm tiện ích dùng chung trong toàn bộ game.
Bao gồm: math helpers, sprite generation, text rendering.
"""

import pygame
import math
import random


def clamp(value, min_val, max_val):
    """Giới hạn giá trị trong khoảng [min_val, max_val]."""
    return max(min_val, min(max_val, value))


def lerp(a, b, t):
    """Linear interpolation giữa a và b theo t (0..1)."""
    return a + (b - a) * t


def distance(x1, y1, x2, y2):
    """Khoảng cách Euclidean giữa 2 điểm."""
    return math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2)


def angle_between(x1, y1, x2, y2):
    """Góc (degrees) từ điểm 1 đến điểm 2."""
    return math.degrees(math.atan2(y2 - y1, x2 - x1))


def angle_diff(a, b):
    """Hiệu góc nhỏ nhất giữa 2 góc (degrees), có dấu."""
    diff = (b - a + 180) % 360 - 180
    return diff


def normalize_angle(angle):
    """Chuẩn hóa góc về khoảng [0, 360)."""
    return angle % 360


def direction_to_angle(direction):
    """Chuyển hướng (string) thành góc (degrees)."""
    mapping = {
        "right": 0,
        "down": 90,
        "left": 180,
        "up": 270,
    }
    return mapping.get(direction, 0)


def draw_text(surface, text, x, y, font, color=(240, 235, 220),
              shadow=True, shadow_color=(20, 20, 30), center=False):
    """Vẽ text có shadow để dễ đọc trên mọi nền."""
    if shadow:
        shadow_surf = font.render(text, True, shadow_color)
        if center:
            rect = shadow_surf.get_rect(center=(x + 1, y + 1))
            surface.blit(shadow_surf, rect)
        else:
            surface.blit(shadow_surf, (x + 1, y + 1))

    text_surf = font.render(text, True, color)
    if center:
        rect = text_surf.get_rect(center=(x, y))
        surface.blit(text_surf, rect)
    else:
        surface.blit(text_surf, (x, y))


def create_surface(width, height, alpha=True):
    """Tạo surface với hoặc không có alpha channel."""
    if alpha:
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
    else:
        surf = pygame.Surface((width, height))
    return surf


def shake_offset(intensity=5):
    """Tạo offset ngẫu nhiên cho hiệu ứng rung màn hình."""
    return (random.randint(-intensity, intensity),
            random.randint(-intensity, intensity))


def ease_out_quad(t):
    """Easing function: nhanh rồi chậm dần."""
    return t * (2 - t)


def ease_in_out_quad(t):
    """Easing function: chậm → nhanh → chậm."""
    if t < 0.5:
        return 2 * t * t
    return -1 + (4 - 2 * t) * t


# ─── Procedural Noise (Simple Perlin-like) ─────────────────

class SimpleNoise:
    """
    Simple value noise cho procedural terrain generation.
    Không cần thư viện ngoài.
    """

    def __init__(self, seed=None):
        if seed is not None:
            random.seed(seed)
        self.perm = list(range(256))
        random.shuffle(self.perm)
        self.perm *= 2  # duplicate for wrapping

    def _fade(self, t):
        return t * t * t * (t * (t * 6 - 15) + 10)

    def _grad(self, hash_val, x, y):
        h = hash_val & 3
        if h == 0:
            return x + y
        elif h == 1:
            return -x + y
        elif h == 2:
            return x - y
        else:
            return -x - y

    def noise2d(self, x, y):
        """Trả về noise value trong khoảng [-1, 1]."""
        xi = int(math.floor(x)) & 255
        yi = int(math.floor(y)) & 255
        xf = x - math.floor(x)
        yf = y - math.floor(y)

        u = self._fade(xf)
        v = self._fade(yf)

        aa = self.perm[self.perm[xi] + yi]
        ab = self.perm[self.perm[xi] + yi + 1]
        ba = self.perm[self.perm[xi + 1] + yi]
        bb = self.perm[self.perm[xi + 1] + yi + 1]

        x1 = lerp(self._grad(aa, xf, yf),
                   self._grad(ba, xf - 1, yf), u)
        x2 = lerp(self._grad(ab, xf, yf - 1),
                   self._grad(bb, xf - 1, yf - 1), u)

        return lerp(x1, x2, v)

    def octave_noise(self, x, y, octaves=4, persistence=0.5, lacunarity=2.0):
        """Multi-octave noise cho terrain tự nhiên hơn."""
        total = 0
        amplitude = 1
        frequency = 1
        max_value = 0

        for _ in range(octaves):
            total += self.noise2d(x * frequency, y * frequency) * amplitude
            max_value += amplitude
            amplitude *= persistence
            frequency *= lacunarity

        return total / max_value
