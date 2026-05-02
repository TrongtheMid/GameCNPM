"""
fog.py — Class FogOfWar quản lý vùng đã khám phá.
Vùng chưa khám phá bị che bằng fog đen, mở dần khi player di chuyển.
"""

import pygame
import math
from settings import (
    TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT, PLAYER_VISION_RADIUS,
    SCREEN_WIDTH, SCREEN_HEIGHT, COL_FOG,
)


class FogOfWar:
    """
    Quản lý fog of war.
    Dùng set để lưu tiles đã khám phá, render fog cho tiles chưa thấy.
    """

    def __init__(self):
        # Set chứa (grid_x, grid_y) đã khám phá
        self.revealed = set()
        self.vision_radius = PLAYER_VISION_RADIUS
        self.is_active = False  # Bật/tắt theo vị trí (vào chỗ tối mới bật)

        # Surface fog (tối ưu: chỉ tạo 1 lần)
        self._fog_tile = pygame.Surface((TILE_SIZE, TILE_SIZE))
        self._fog_tile.fill(COL_FOG)

        # Semi-transparent fog cho rìa tầm nhìn
        self._fog_edge = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        self._fog_edge.fill((*COL_FOG, 140))

        # Fog xa hơn (darker)
        self._fog_far_edge = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
        self._fog_far_edge.fill((*COL_FOG, 200))

    def update(self, player_grid_x, player_grid_y, world):
        """Cập nhật vùng đã khám phá dựa trên vị trí player."""
        # Tính năng tạm thời bị vô hiệu hóa theo yêu cầu
        self.is_active = False
            
        if not self.is_active:
            # Vẫn cập nhật revealed để minimap có dữ liệu nếu cần
            r = self.vision_radius
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    gx, gy = player_grid_x + dx, player_grid_y + dy
                    if 0 <= gx < WORLD_WIDTH and 0 <= gy < WORLD_HEIGHT:
                        self.revealed.add((gx, gy))
            return

    def is_revealed(self, grid_x, grid_y):
        """Kiểm tra tile đã được khám phá chưa. Hiện tại luôn trả về True."""
        return True

    def render(self, surface, camera, player_grid_x, player_grid_y):
        """
        Render fog of war lên surface.
        """
        if not self.is_active:
            return
            
        start_col, start_row, end_col, end_row = camera.get_visible_tile_range()

        r = self.vision_radius

        for gy in range(start_row, end_row):
            for gx in range(start_col, end_col):
                screen_x, screen_y = camera.apply(gx * TILE_SIZE, gy * TILE_SIZE)

                # Skip nếu ngoài màn hình
                if (screen_x + TILE_SIZE < 0 or screen_x > SCREEN_WIDTH or
                        screen_y + TILE_SIZE < 0 or screen_y > SCREEN_HEIGHT):
                    continue

                if not self.is_revealed(gx, gy):
                    # Chưa khám phá — đen hoàn toàn
                    surface.blit(self._fog_tile, (screen_x, screen_y))
                else:
                    # Đã khám phá — tính khoảng cách đến player
                    dx = gx - player_grid_x
                    dy = gy - player_grid_y
                    dist = math.sqrt(dx * dx + dy * dy)

                    if dist > r:
                        # Ngoài tầm nhìn hiện tại nhưng đã khám phá
                        surface.blit(self._fog_far_edge, (screen_x, screen_y))
                    elif dist > r - 2:
                        # Rìa tầm nhìn — fog nhẹ
                        surface.blit(self._fog_edge, (screen_x, screen_y))
                    # Else: trong tầm nhìn — không vẽ fog

    def get_revealed_bounds(self):
        """Trả về bounding box của vùng đã khám phá."""
        if not self.revealed:
            return (0, 0, 0, 0)
        min_x = min(p[0] for p in self.revealed)
        max_x = max(p[0] for p in self.revealed)
        min_y = min(p[1] for p in self.revealed)
        max_y = max(p[1] for p in self.revealed)
        return (min_x, min_y, max_x, max_y)
