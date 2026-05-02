"""
world.py — Class World quản lý bản đồ game.
Sinh terrain procedural bằng noise, quản lý tiles theo chunks.
"""

import random
from settings import (
    TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT, CHUNK_SIZE,
    TILE_GRASS, TILE_STONE, TILE_WATER, TILE_FLOWER,
    TILE_TREE, TILE_DARK_GRASS, TILE_PATH, TILE_BUSH,
)
from tile import Tile
from utils import SimpleNoise


class World:
    """
    Quản lý toàn bộ bản đồ game.
    Sinh terrain procedural, lưu tiles trong dict để tiết kiệm bộ nhớ.
    """

    def __init__(self, seed=None):
        self.seed = seed or random.randint(0, 999999)
        self.width = WORLD_WIDTH
        self.height = WORLD_HEIGHT

        # Noise generators cho các lớp terrain khác nhau
        self._noise_elevation = SimpleNoise(self.seed)
        self._noise_moisture = SimpleNoise(self.seed + 1000)
        self._noise_detail = SimpleNoise(self.seed + 2000)

        # Tiles dict: (grid_x, grid_y) → Tile
        self.tiles = {}

        # Tracking chunks đã sinh
        self._generated_chunks = set()
        
        # Tiles đã bị tác động (ví dụ: chặt cây) -> (gx, gy): new_type
        self.modified_tiles = {}

        # Sinh chunks ban đầu quanh spawn point
        spawn_cx = (WORLD_WIDTH // 2) // CHUNK_SIZE
        spawn_cy = (WORLD_HEIGHT // 2) // CHUNK_SIZE
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                self._generate_chunk(spawn_cx + dx, spawn_cy + dy)

    def get_spawn_position(self):
        """Trả về vị trí spawn (giữa bản đồ) theo pixel."""
        cx = WORLD_WIDTH // 2
        cy = WORLD_HEIGHT // 2
        # Tìm ô cỏ gần nhất
        for r in range(10):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    gx, gy = cx + dx, cy + dy
                    tile = self.get_tile(gx, gy)
                    if tile and not tile.is_solid:
                        return (gx * TILE_SIZE + TILE_SIZE // 2,
                                gy * TILE_SIZE + TILE_SIZE // 2)
        return (cx * TILE_SIZE, cy * TILE_SIZE)

    def get_tile(self, grid_x, grid_y):
        """Lấy tile tại vị trí grid, sinh nếu chưa có."""
        if not (0 <= grid_x < self.width and 0 <= grid_y < self.height):
            return None

        key = (grid_x, grid_y)
        if key not in self.tiles:
            # Sinh chunk chứa tile này
            cx = grid_x // CHUNK_SIZE
            cy = grid_y // CHUNK_SIZE
            self._generate_chunk(cx, cy)

        return self.tiles.get(key)

    def ensure_chunks_around(self, world_x, world_y, radius_tiles=25):
        """Đảm bảo chunks quanh vị trí đã được sinh."""
        center_cx = int(world_x / TILE_SIZE) // CHUNK_SIZE
        center_cy = int(world_y / TILE_SIZE) // CHUNK_SIZE
        chunk_radius = radius_tiles // CHUNK_SIZE + 1

        for dx in range(-chunk_radius, chunk_radius + 1):
            for dy in range(-chunk_radius, chunk_radius + 1):
                self._generate_chunk(center_cx + dx, center_cy + dy)

    def _generate_chunk(self, chunk_x, chunk_y):
        """Sinh 1 chunk terrain."""
        if (chunk_x, chunk_y) in self._generated_chunks:
            return
        self._generated_chunks.add((chunk_x, chunk_y))

        start_x = chunk_x * CHUNK_SIZE
        start_y = chunk_y * CHUNK_SIZE

        for lx in range(CHUNK_SIZE):
            for ly in range(CHUNK_SIZE):
                gx = start_x + lx
                gy = start_y + ly

                if not (0 <= gx < self.width and 0 <= gy < self.height):
                    continue
                if (gx, gy) in self.tiles:
                    continue

                if (gx, gy) in self.modified_tiles:
                    tile_type = self.modified_tiles[(gx, gy)]
                else:
                    tile_type = self._determine_tile_type(gx, gy)
                self.tiles[(gx, gy)] = Tile(tile_type, gx, gy)

    def _determine_tile_type(self, gx, gy):
        """Xác định loại tile dựa trên noise values."""
        # Noise scales
        nx = gx / 40.0
        ny = gy / 40.0

        elevation = self._noise_elevation.octave_noise(nx, ny, octaves=4)
        moisture = self._noise_moisture.octave_noise(
            nx * 0.8, ny * 0.8, octaves=3)
        detail = self._noise_detail.octave_noise(
            nx * 3, ny * 3, octaves=2)

        # Tạo đường đi quanh spawn
        cx = WORLD_WIDTH // 2
        cy = WORLD_HEIGHT // 2
        dx = abs(gx - cx)
        dy = abs(gy - cy)
        # Đường chính (hình chữ thập quanh spawn)
        if (dx < 2 and dy < 15) or (dy < 2 and dx < 15):
            return TILE_PATH

        # Biome determination
        if elevation < -0.35:
            return TILE_WATER
        elif elevation < -0.2:
            # Ven nước — đá xuất hiện vừa phải
            if detail > 0.45:
                return TILE_STONE
            return TILE_DARK_GRASS
        elif elevation < 0.3:
            # Đồng cỏ & Rừng
            # moisture quyết định "vùng" có cây, detail quyết định "mật độ" và tạo lỗ hổng
            if moisture > 0.2:
                if detail > 0.1: # Tạo khóm cây dày nhưng có lỗ hổng khi detail <= 0
                    return TILE_TREE
                elif detail > -0.1: # Gần cây mọc thêm bụi rậm
                    return TILE_BUSH
                elif detail > -0.2 and moisture > 0.5: # Vùng cực ẩm thì cây dày hơn nữa
                    return TILE_TREE
            
            # Hoa xuất hiện ở những nơi không có cây/bụi
            if detail > 0.6:
                return TILE_FLOWER
            elif detail < -0.4:
                return TILE_DARK_GRASS
            return TILE_GRASS
        elif elevation < 0.5:
            # Đồi - Cây và Đá đan xen
            if detail > 0.2:
                return TILE_STONE
            elif moisture > 0.1 and detail > -0.2:
                return TILE_TREE
            return TILE_DARK_GRASS
        else:
            # Núi - Đá dày đặc
            if detail > -0.2:
                return TILE_STONE
            return TILE_DARK_GRASS

    def cut_tile(self, gx, gy):
        """Chặt cây hoặc bụi rậm tại tọa độ grid."""
        tile = self.get_tile(gx, gy)
        if tile and tile.tile_type in (TILE_TREE, TILE_BUSH):
            # Biến thành cỏ
            self.modified_tiles[(gx, gy)] = TILE_GRASS
            # Cập nhật object tile hiện tại
            self.tiles[(gx, gy)] = Tile(TILE_GRASS, gx, gy)
            return True
        return False

    def get_tiles_in_radius(self, world_x, world_y, radius):
        """Lấy danh sách các tiles nằm trong vùng ảnh hưởng của đòn đánh."""
        gx_start = int(world_x - radius) // TILE_SIZE
        gx_end = int(world_x + radius) // TILE_SIZE
        gy_start = int(world_y - radius) // TILE_SIZE
        gy_end = int(world_y + radius) // TILE_SIZE
        
        found = []
        import math
        for gy in range(gy_start, gy_end + 1):
            for gx in range(gx_start, gx_end + 1):
                tile = self.get_tile(gx, gy)
                if tile:
                    # Kiểm tra khoảng cách pixel
                    tx = tile.world_x + TILE_SIZE // 2
                    ty = tile.world_y + TILE_SIZE // 2
                    dist = math.sqrt((tx - world_x)**2 + (ty - world_y)**2)
                    if dist <= radius + TILE_SIZE // 2:
                        found.append(tile)
        return found

    def is_walkable(self, world_x, world_y, size=20):
        """Kiểm tra vị trí pixel có đi được không (check 4 góc)."""
        half = size // 2
        corners = [
            (world_x - half, world_y - half),
            (world_x + half, world_y - half),
            (world_x - half, world_y + half),
            (world_x + half, world_y + half),
        ]
        for px, py in corners:
            gx = int(px) // TILE_SIZE
            gy = int(py) // TILE_SIZE
            tile = self.get_tile(gx, gy)
            if tile is None or tile.is_solid:
                return False
        return True

    def render(self, surface, camera):
        """Render visible tiles."""
        start_col, start_row, end_col, end_row = camera.get_visible_tile_range()

        for gy in range(start_row, end_row):
            for gx in range(start_col, end_col):
                tile = self.get_tile(gx, gy)
                if tile is None:
                    continue
                screen_x, screen_y = camera.apply(tile.world_x, tile.world_y)
                surf, ox, oy = tile.get_surface()
                surface.blit(surf, (screen_x + ox, screen_y + oy))
