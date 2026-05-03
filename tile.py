"""
tile.py — Class Tile đại diện cho mỗi ô trên bản đồ.
Mỗi tile có loại, màu sắc, và thuộc tính (đi được hay không).
"""

import os
import pygame
import random
from settings import (
    TILE_SIZE, TILE_GRASS, TILE_STONE, TILE_WATER, TILE_FLOWER,
    TILE_TREE, TILE_DARK_GRASS, TILE_PATH, TILE_BUSH, SOLID_TILES,
    COL_GRASS_1, COL_GRASS_2, COL_DARK_GRASS, COL_PATH,
    COL_STONE, COL_STONE_DARK, COL_WATER, COL_WATER_LIGHT,
    COL_FLOWER_1, COL_FLOWER_2, COL_FLOWER_3,
    COL_TREE_TRUNK, COL_TREE_LEAVES, COL_TREE_LEAVES_2,
    ASSETS_DIR,
)

class DecorManager:
    _images = {'tree': [], 'stones': [], 'greenery': [], 'floor': []}
    _loaded = False
    
    @classmethod
    def load(cls):
        if cls._loaded: return
        base_path = os.path.join(ASSETS_DIR, "decor")
        if not os.path.exists(base_path): return
        
        # Mapping thư mục -> category
        folder_map = {
            'tree': 'tree',
            'bush': 'greenery',
            'rock': 'stones',
            'grass': 'floor'
        }
        
        for folder_name, category in folder_map.items():
            folder_path = os.path.join(base_path, folder_name)
            if not os.path.exists(folder_path): continue
            
            for f in os.listdir(folder_path):
                if not f.endswith('.png'): continue
                if category == 'floor' and f == 'grass2.png': continue # Bỏ grass2 theo yêu cầu
                path = os.path.join(folder_path, f)
                try:
                    img = pygame.image.load(path).convert_alpha()
                    w, h = img.get_size()
                    
                    if category == 'tree':
                        # Cây tính là hình vuông 80x80
                        img = pygame.transform.smoothscale(img, (80, 80))
                        cls._images['tree'].append(img)
                    elif category == 'stones':
                        # Đá chỉnh lại thành 64x64 (hơi to hơn tile một chút)
                        img = pygame.transform.smoothscale(img, (64, 64))
                        cls._images['stones'].append(img)
                    elif category == 'greenery':
                        # Bụi cỏ trở lại 40x40
                        img = pygame.transform.smoothscale(img, (40, 40))
                        cls._images['greenery'].append(img)
                    elif category == 'floor':
                        # Sàn cỏ (khớp với tile size)
                        img = pygame.transform.smoothscale(img, (TILE_SIZE, TILE_SIZE))
                        cls._images['floor'].append(img)
                except Exception as e:
                    print(f"Lỗi load decor {folder_name}/{f}: {e}")
                    
        cls._loaded = True

    @classmethod
    def get_decor(cls, category, rng):
        cls.load()
        if cls._images[category]:
            return rng.choice(cls._images[category])
        return None


class Tile:
    """Đại diện cho 1 ô (tile) trên bản đồ."""

    # Cache cho tile surfaces đã vẽ — tránh vẽ lại mỗi frame
    _surface_cache = {}

    def __init__(self, tile_type, grid_x, grid_y):
        self.tile_type = tile_type
        self.grid_x = grid_x
        self.grid_y = grid_y
        self.is_solid = tile_type in SOLID_TILES

        # Seed riêng cho mỗi tile để variation nhất quán
        self._seed = (grid_x * 7919 + grid_y * 104729) % 100000

    @property
    def world_x(self):
        """Tọa độ pixel X trên world."""
        return self.grid_x * TILE_SIZE

    @property
    def world_y(self):
        """Tọa độ pixel Y trên world."""
        return self.grid_y * TILE_SIZE

    @property
    def rect(self):
        """Pygame rect trên world coordinates."""
        return pygame.Rect(self.world_x, self.world_y, TILE_SIZE, TILE_SIZE)

    def get_surface(self):
        """Trả về tuple (surface, offset_x, offset_y), dùng cache để tối ưu."""
        cache_key = (self.tile_type, self._seed % 10)
        if cache_key not in Tile._surface_cache:
            Tile._surface_cache[cache_key] = self._render()
        return Tile._surface_cache[cache_key]

    def _render(self):
        """Vẽ tile surface dựa trên loại tile."""
        rng = random.Random(self._seed)

        # Các tile đặc biệt có vật thể nhô lên sẽ tự xử lý surface và offset
        if self.tile_type == TILE_STONE:
            return self._draw_decor_tile(rng, 'stones', COL_GRASS_1, COL_GRASS_2)
        elif self.tile_type == TILE_TREE:
            return self._draw_decor_tile(rng, 'tree', COL_GRASS_1, COL_GRASS_2)
        elif self.tile_type == TILE_BUSH:
            return self._draw_decor_tile(rng, 'greenery', COL_GRASS_1, COL_GRASS_2)
        elif self.tile_type == TILE_FLOWER:
            return self._draw_decor_tile(rng, 'greenery', COL_GRASS_1, COL_GRASS_2)

        # Các tile cơ bản không nhô lên (kích thước luôn bằng TILE_SIZE)
        surf = pygame.Surface((TILE_SIZE, TILE_SIZE))
        if self.tile_type == TILE_GRASS:
            self._draw_grass(surf, rng, COL_GRASS_1, COL_GRASS_2)
        elif self.tile_type == TILE_DARK_GRASS:
            self._draw_grass(surf, rng, COL_DARK_GRASS, COL_GRASS_2)
        elif self.tile_type == TILE_PATH:
            self._draw_path(surf, rng)
        elif self.tile_type == TILE_WATER:
            self._draw_water(surf, rng)
        else:
            surf.fill(COL_GRASS_1)

        return surf, 0, 0

    def _draw_decor_tile(self, rng, category, base_color, alt_color):
        """Vẽ cỏ làm nền, sau đó lấy decor asset vẽ lên trên."""
        decor_img = DecorManager.get_decor(category, rng)
        
        grass_surf = pygame.Surface((TILE_SIZE, TILE_SIZE))
        self._draw_grass(grass_surf, rng, base_color, alt_color)
        
        if decor_img is None:
            # Fallback nếu không load được ảnh
            if category == 'stones':
                self._draw_stone_fallback(grass_surf, rng)
            elif category == 'tree':
                self._draw_tree_fallback(grass_surf, rng)
            elif category == 'greenery':
                self._draw_flower_fallback(grass_surf, rng)
            return grass_surf, 0, 0
            
        dw, dh = decor_img.get_size()
        sw = max(TILE_SIZE, dw)
        sh = max(TILE_SIZE, dh)
        surf = pygame.Surface((sw, sh), pygame.SRCALPHA)
        
        # Tọa độ để vẽ cỏ ở đáy surface mới
        gx = (sw - TILE_SIZE) // 2
        gy = sh - TILE_SIZE
        surf.blit(grass_surf, (gx, gy))
        
        # Tọa độ để vẽ vật thể trang trí nằm trên cỏ
        dx = (sw - dw) // 2
        # Nhích lên một chút để rễ cây/đá nằm gọn trên thảm cỏ
        dy = sh - dh - 8 
        surf.blit(decor_img, (dx, dy))
        
        return surf, -gx, -gy

    def _draw_grass(self, surf, rng, base_color, alt_color):
        """Vẽ tile cỏ: ưu tiên dùng asset grass1/grass2, nếu không có thì fallback."""
        floor_img = DecorManager.get_decor('floor', rng)
        if floor_img:
            surf.blit(floor_img, (0, 0))
            return

        surf.fill(base_color)
        # Thêm variation nhỏ
        for _ in range(rng.randint(3, 6)):
            x = rng.randint(0, TILE_SIZE - 4)
            y = rng.randint(0, TILE_SIZE - 4)
            w = rng.randint(4, 10)
            h = rng.randint(4, 10)
            pygame.draw.rect(surf, alt_color, (x, y, w, h))
        # Vẽ vài ngọn cỏ nhỏ
        for _ in range(rng.randint(2, 5)):
            gx = rng.randint(4, TILE_SIZE - 4)
            gy = rng.randint(4, TILE_SIZE - 4)
            gh = rng.randint(3, 7)
            dark = tuple(max(0, c - 20) for c in base_color)
            pygame.draw.line(surf, dark, (gx, gy), (gx + rng.randint(-2, 2), gy - gh), 1)

    def _draw_path(self, surf, rng):
        """Vẽ tile đường đi."""
        surf.fill(COL_PATH)
        for _ in range(rng.randint(3, 8)):
            x = rng.randint(0, TILE_SIZE - 3)
            y = rng.randint(0, TILE_SIZE - 3)
            s = rng.randint(2, 5)
            darker = tuple(max(0, c - rng.randint(10, 30)) for c in COL_PATH)
            pygame.draw.rect(surf, darker, (x, y, s, s))

    def _draw_stone_fallback(self, surf, rng):
        """Vẽ tile đá với bề mặt thô."""
        surf.fill(COL_STONE)
        for _ in range(rng.randint(3, 6)):
            x = rng.randint(0, TILE_SIZE - 8)
            y = rng.randint(0, TILE_SIZE - 8)
            w = rng.randint(6, 16)
            h = rng.randint(6, 16)
            pygame.draw.rect(surf, COL_STONE_DARK, (x, y, w, h))
        for _ in range(rng.randint(2, 4)):
            x = rng.randint(2, TILE_SIZE - 6)
            y = rng.randint(2, TILE_SIZE - 6)
            lighter = tuple(min(255, c + 25) for c in COL_STONE)
            pygame.draw.rect(surf, lighter, (x, y, rng.randint(3, 6), 2))

    def _draw_water(self, surf, rng):
        """Vẽ tile nước với hiệu ứng sóng."""
        surf.fill(COL_WATER)
        for i in range(4):
            y = 8 + i * 12 + rng.randint(-2, 2)
            points = []
            for x in range(0, TILE_SIZE + 4, 4):
                points.append((x, y + rng.randint(-2, 2)))
            if len(points) >= 2:
                pygame.draw.lines(surf, COL_WATER_LIGHT, False, points, 1)

    def _draw_flower_fallback(self, surf, rng):
        """Vẽ tile cỏ với hoa."""
        flower_colors = [COL_FLOWER_1, COL_FLOWER_2, COL_FLOWER_3]
        for _ in range(rng.randint(1, 3)):
            fx = rng.randint(8, TILE_SIZE - 8)
            fy = rng.randint(8, TILE_SIZE - 8)
            fc = rng.choice(flower_colors)
            r = rng.randint(2, 4)
            pygame.draw.circle(surf, fc, (fx, fy), r)
            pygame.draw.circle(surf, (255, 255, 200), (fx, fy), 1)

    def _draw_tree_fallback(self, surf, rng):
        """Vẽ tile cây."""
        cx = TILE_SIZE // 2
        cy = TILE_SIZE // 2
        trunk_w = rng.randint(6, 10)
        trunk_h = rng.randint(14, 20)
        pygame.draw.rect(surf, COL_TREE_TRUNK,
                         (cx - trunk_w // 2, cy, trunk_w, trunk_h))
        leaf_r = rng.randint(12, 16)
        pygame.draw.circle(surf, COL_TREE_LEAVES, (cx, cy - 2), leaf_r)
        pygame.draw.circle(surf, COL_TREE_LEAVES_2,
                           (cx - 4, cy - 5), leaf_r - 3)
        pygame.draw.circle(surf, COL_TREE_LEAVES,
                           (cx + 3, cy - 6), leaf_r - 4)

    @classmethod
    def clear_cache(cls):
        """Xóa cache khi cần (ví dụ: thay đổi theme)."""
        cls._surface_cache.clear()

    def __repr__(self):
        type_names = {
            TILE_GRASS: "Grass", TILE_STONE: "Stone", TILE_WATER: "Water",
            TILE_FLOWER: "Flower", TILE_TREE: "Tree", TILE_DARK_GRASS: "DarkGrass",
            TILE_PATH: "Path",
        }
        name = type_names.get(self.tile_type, "Unknown")
        return f"Tile({name}, {self.grid_x}, {self.grid_y})"
