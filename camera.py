"""
camera.py — Class Camera theo dõi player và quản lý viewport.
Smooth scrolling với lerp, chỉ render objects trong tầm nhìn.
"""

import pygame
from settings import SCREEN_WIDTH, SCREEN_HEIGHT, TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from utils import lerp


class Camera:
    """Camera theo dõi player với smooth scrolling."""

    def __init__(self):
        # Tọa độ camera (góc trên trái của viewport trên world)
        self.x = 0.0
        self.y = 0.0
        self.target_x = 0.0
        self.target_y = 0.0

        # Smooth scrolling speed (0 = không di chuyển, 1 = instant)
        self.smoothness = 0.08

        # Viewport size
        self.width = SCREEN_WIDTH
        self.height = SCREEN_HEIGHT

        # Screen shake
        self.shake_x = 0
        self.shake_y = 0
        self.shake_intensity = 0
        self.shake_decay = 0.9

    def follow(self, target_x, target_y):
        """Đặt target cho camera (thường là vị trí player)."""
        # Camera center vào target
        self.target_x = target_x - self.width // 2
        self.target_y = target_y - self.height // 2

    def update(self):
        """Cập nhật vị trí camera mỗi frame (smooth lerp)."""
        self.x = lerp(self.x, self.target_x, self.smoothness)
        self.y = lerp(self.y, self.target_y, self.smoothness)

        # Giới hạn camera trong world bounds
        max_x = WORLD_WIDTH * TILE_SIZE - self.width
        max_y = WORLD_HEIGHT * TILE_SIZE - self.height
        self.x = max(0, min(self.x, max_x))
        self.y = max(0, min(self.y, max_y))

        # Update screen shake
        if self.shake_intensity > 0.5:
            import random
            self.shake_x = random.randint(-int(self.shake_intensity),
                                          int(self.shake_intensity))
            self.shake_y = random.randint(-int(self.shake_intensity),
                                          int(self.shake_intensity))
            self.shake_intensity *= self.shake_decay
        else:
            self.shake_x = 0
            self.shake_y = 0
            self.shake_intensity = 0

    def apply(self, world_x, world_y):
        """Chuyển world coords → screen coords."""
        return (world_x - int(self.x) + self.shake_x,
                world_y - int(self.y) + self.shake_y)

    def apply_rect(self, rect):
        """Chuyển world rect → screen rect."""
        return pygame.Rect(
            rect.x - int(self.x) + self.shake_x,
            rect.y - int(self.y) + self.shake_y,
            rect.width,
            rect.height,
        )

    def world_pos(self, screen_x, screen_y):
        """Chuyển screen coords → world coords."""
        return (screen_x + int(self.x), screen_y + int(self.y))

    def get_visible_tile_range(self):
        """Trả về range tiles đang visible trên screen (có padding)."""
        padding = 2  # extra tiles ngoài viewport
        start_col = max(0, int(self.x) // TILE_SIZE - padding)
        start_row = max(0, int(self.y) // TILE_SIZE - padding)
        end_col = min(WORLD_WIDTH, start_col + self.width // TILE_SIZE + padding * 2 + 2)
        end_row = min(WORLD_HEIGHT, start_row + self.height // TILE_SIZE + padding * 2 + 2)
        return start_col, start_row, end_col, end_row

    def is_visible(self, world_x, world_y, size=0):
        """Kiểm tra object có visible trên screen không."""
        margin = size + 50
        sx, sy = self.apply(world_x, world_y)
        return (-margin <= sx <= self.width + margin and
                -margin <= sy <= self.height + margin)

    def add_shake(self, intensity):
        """Thêm screen shake (ví dụ khi bị đánh)."""
        self.shake_intensity = max(self.shake_intensity, intensity)

    @property
    def viewport_rect(self):
        """World-space rect của viewport hiện tại."""
        return pygame.Rect(int(self.x), int(self.y), self.width, self.height)
