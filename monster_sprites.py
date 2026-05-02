"""
monster_sprites.py — Hệ thống sprite cho monsters.
Hỗ trợ load asset từ file, fallback vẽ bằng code nếu không có asset.
"""

import pygame
import os
import math
from settings import ASSETS_DIR, MONSTER_TYPES


class MonsterSpriteManager:
    """
    Quản lý sprite cho tất cả loại quái.
    - Nếu có file asset → load và cache
    - Nếu không → vẽ procedural sprite bằng code
    """

    _sprite_cache = {}  # {monster_type: pygame.Surface hoặc None}
    _initialized = False

    @classmethod
    def init(cls):
        """Khởi tạo: thử load tất cả asset sprites."""
        if cls._initialized:
            return
        cls._initialized = True
        for mtype, stats in MONSTER_TYPES.items():
            asset_path = os.path.join(ASSETS_DIR, stats.get("asset_path", ""))
            if os.path.isfile(asset_path):
                try:
                    img = pygame.image.load(asset_path).convert_alpha()
                    size = stats["size"] * 2
                    img = pygame.transform.scale(img, (size, size))
                    cls._sprite_cache[mtype] = img
                except Exception:
                    cls._sprite_cache[mtype] = None
            else:
                cls._sprite_cache[mtype] = None

    @classmethod
    def has_asset(cls, monster_type):
        """Kiểm tra monster type có asset sprite không."""
        cls.init()
        return cls._sprite_cache.get(monster_type) is not None

    @classmethod
    def get_asset(cls, monster_type):
        """Lấy asset sprite (hoặc None nếu không có)."""
        cls.init()
        return cls._sprite_cache.get(monster_type)

    @classmethod
    def render(cls, surface, monster_type, sx, sy, half, color, color2,
               anim_timer, flash):
        """
        Render monster sprite.
        Nếu có asset → blit asset.
        Nếu không → gọi hàm vẽ code tương ứng.
        """
        asset = cls.get_asset(monster_type)
        if asset is not None:
            # Dùng asset sprite
            img = asset
            if flash:
                img = img.copy()
                img.fill((255, 255, 255, 100), special_flags=pygame.BLEND_RGBA_ADD)
            surface.blit(img, (sx - img.get_width() // 2,
                               sy - img.get_height() // 2))
            return

        # Fallback: vẽ bằng code
        bob = math.sin(anim_timer / 300) * 3
        y = sy + bob
        c = (255, 255, 255) if flash else color
        c2 = (230, 230, 230) if flash else color2

        draw_fn = _DRAW_FUNCTIONS.get(monster_type, _draw_default)
        draw_fn(surface, sx, y, half, c, c2, anim_timer)


# ═══════════════════════════════════════════════════════════
# Các hàm vẽ procedural cho từng loại quái
# ═══════════════════════════════════════════════════════════

def _draw_bat(s, x, y, h, c, c2, t):
    """Bat — cánh dơi nhỏ, nhanh."""
    wing = math.sin(t / 100) * 8
    # Thân
    pygame.draw.ellipse(s, c, (x - 6, y - 5, 12, 10))
    # Cánh trái
    pygame.draw.polygon(s, c2, [
        (x - 5, y - 2), (x - h - 6, y - 10 + wing), (x - h, y + 2 + wing)])
    # Cánh phải
    pygame.draw.polygon(s, c2, [
        (x + 5, y - 2), (x + h + 6, y - 10 - wing), (x + h, y + 2 - wing)])
    # Mắt đỏ
    pygame.draw.circle(s, (255, 50, 50), (x - 3, y - 2), 2)
    pygame.draw.circle(s, (255, 50, 50), (x + 3, y - 2), 2)


def _draw_slime(s, x, y, h, c, c2, t):
    """Slime — blob tròn bouncy."""
    sq = math.sin(t / 400) * 3
    pygame.draw.ellipse(s, c2, (x - h, y - h + 4 + sq, h * 2, h * 2 - sq))
    pygame.draw.ellipse(s, c, (x - h + 3, y - h + 6 + sq, h * 2 - 6, h * 2 - 8 - sq))
    pygame.draw.circle(s, (255, 255, 255), (x - 5, int(y - 2 + sq)), 4)
    pygame.draw.circle(s, (255, 255, 255), (x + 5, int(y - 2 + sq)), 4)
    pygame.draw.circle(s, (20, 20, 30), (x - 4, int(y - 1 + sq)), 2)
    pygame.draw.circle(s, (20, 20, 30), (x + 6, int(y - 1 + sq)), 2)


def _draw_goblin(s, x, y, h, c, c2, t):
    """Goblin — nhỏ, tai nhọn, dao."""
    # Thân
    pygame.draw.ellipse(s, c2, (x - 8, y - 2, 16, 18))
    pygame.draw.ellipse(s, c, (x - 6, y, 12, 14))
    # Đầu
    pygame.draw.circle(s, c, (x, y - 6), 8)
    # Tai nhọn
    pygame.draw.polygon(s, c2, [(x - 8, y - 8), (x - 14, y - 16), (x - 4, y - 10)])
    pygame.draw.polygon(s, c2, [(x + 8, y - 8), (x + 14, y - 16), (x + 4, y - 10)])
    # Mắt
    pygame.draw.circle(s, (255, 220, 50), (x - 3, y - 7), 3)
    pygame.draw.circle(s, (255, 220, 50), (x + 3, y - 7), 3)
    pygame.draw.circle(s, (20, 10, 10), (x - 3, y - 7), 1)
    pygame.draw.circle(s, (20, 10, 10), (x + 3, y - 7), 1)
    # Dao nhỏ
    pygame.draw.line(s, (180, 180, 200), (x + 10, y), (x + 16, y - 8), 2)


def _draw_skeleton(s, x, y, h, c, c2, t):
    """Skeleton — hình người xương."""
    pygame.draw.circle(s, c, (x, y - h + 8), 8)
    pygame.draw.circle(s, (30, 10, 10), (x - 3, y - h + 7), 2)
    pygame.draw.circle(s, (30, 10, 10), (x + 3, y - h + 7), 2)
    pygame.draw.line(s, c2, (x, y - h + 16), (x, y + 4), 3)
    sway = math.sin(t / 500) * 3
    pygame.draw.line(s, c2, (x, y - h + 20), (x - 10 + sway, y - 2), 2)
    pygame.draw.line(s, c2, (x, y - h + 20), (x + 10 - sway, y - 2), 2)
    pygame.draw.line(s, c2, (x, y + 4), (x - 6, y + h - 2), 2)
    pygame.draw.line(s, c2, (x, y + 4), (x + 6, y + h - 2), 2)


def _draw_wolf(s, x, y, h, c, c2, t):
    """Wolf — bốn chân, nhanh."""
    # Thân ngang
    pygame.draw.ellipse(s, c2, (x - h, y - 6, h * 2, 14))
    pygame.draw.ellipse(s, c, (x - h + 2, y - 4, h * 2 - 4, 10))
    # Đầu
    pygame.draw.circle(s, c, (x + h - 6, y - 4), 7)
    # Tai
    pygame.draw.polygon(s, c2, [(x + h - 10, y - 10), (x + h - 6, y - 16), (x + h - 2, y - 10)])
    # Mắt
    pygame.draw.circle(s, (255, 200, 50), (x + h - 4, y - 5), 2)
    # Chân
    run = math.sin(t / 150) * 4
    for lx in [-h + 5, -4, 4, h - 5]:
        ly = 8 + (run if lx < 0 else -run)
        pygame.draw.line(s, c2, (x + lx, y + 4), (x + lx, y + int(ly)), 2)
    # Đuôi
    pygame.draw.line(s, c2, (x - h + 2, y - 2), (x - h - 6, y - 8), 2)


def _draw_spider(s, x, y, h, c, c2, t):
    """Spider — 8 chân, tròn."""
    # Thân
    pygame.draw.circle(s, c2, (x, y), h // 2 + 2)
    pygame.draw.circle(s, c, (x, y), h // 2)
    # 8 chân
    leg_move = math.sin(t / 200) * 3
    for i in range(4):
        angle_l = -30 - i * 35
        angle_r = 30 + i * 35
        al = math.radians(angle_l)
        ar = math.radians(angle_r)
        lm = leg_move if i % 2 == 0 else -leg_move
        ll = h + 4
        # Trái
        ex = x + math.cos(al) * ll
        ey = y + math.sin(al) * ll + lm
        pygame.draw.line(s, c2, (x - 4, y), (int(ex), int(ey)), 2)
        # Phải
        ex2 = x + math.cos(ar) * ll
        ey2 = y + math.sin(ar) * ll - lm
        pygame.draw.line(s, c2, (x + 4, y), (int(ex2), int(ey2)), 2)
    # Mắt (nhiều)
    for ox in [-4, -1, 2, 5]:
        pygame.draw.circle(s, (200, 30, 30), (x + ox, y - 4), 2)


def _draw_orc(s, x, y, h, c, c2, t):
    """Orc — to, cơ bắp, rìu."""
    # Thân
    pygame.draw.ellipse(s, c2, (x - h // 2 - 2, y - h // 2, h + 4, h + 6))
    pygame.draw.ellipse(s, c, (x - h // 2, y - h // 2 + 2, h, h + 2))
    # Đầu
    pygame.draw.circle(s, c, (x, y - h // 2 - 2), 10)
    # Nanh
    pygame.draw.polygon(s, (255, 255, 220), [
        (x - 4, y - h // 2 + 4), (x - 3, y - h // 2 + 10), (x - 6, y - h // 2 + 6)])
    pygame.draw.polygon(s, (255, 255, 220), [
        (x + 4, y - h // 2 + 4), (x + 3, y - h // 2 + 10), (x + 6, y - h // 2 + 6)])
    # Mắt
    pygame.draw.circle(s, (200, 50, 30), (x - 4, y - h // 2 - 3), 3)
    pygame.draw.circle(s, (200, 50, 30), (x + 4, y - h // 2 - 3), 3)
    # Rìu
    pygame.draw.line(s, (140, 100, 50), (x + h // 2 + 2, y - 10), (x + h // 2 + 2, y + 8), 3)
    pygame.draw.polygon(s, (160, 160, 170), [
        (x + h // 2 + 2, y - 10), (x + h // 2 + 12, y - 6), (x + h // 2 + 2, y - 2)])


def _draw_demon(s, x, y, h, c, c2, t):
    """Demon — sừng, mắt sáng."""
    pygame.draw.ellipse(s, c2, (x - h + 2, y - h + 8, h * 2 - 4, h * 2 - 8))
    pygame.draw.ellipse(s, c, (x - h + 5, y - h + 10, h * 2 - 10, h * 2 - 14))
    pygame.draw.polygon(s, (80, 30, 30), [
        (x - 8, y - h + 10), (x - 12, y - h - 4), (x - 4, y - h + 8)])
    pygame.draw.polygon(s, (80, 30, 30), [
        (x + 8, y - h + 10), (x + 12, y - h - 4), (x + 4, y - h + 8)])
    pygame.draw.circle(s, (255, 200, 50), (x - 6, y - 4), 4)
    pygame.draw.circle(s, (255, 200, 50), (x + 6, y - 4), 4)
    pygame.draw.circle(s, (200, 50, 0), (x - 6, y - 4), 2)
    pygame.draw.circle(s, (200, 50, 0), (x + 6, y - 4), 2)


def _draw_golem(s, x, y, h, c, c2, t):
    """Golem — đá, to, chậm."""
    # Thân vuông
    pygame.draw.rect(s, c2, (x - h // 2, y - h // 2 + 4, h, h - 4), border_radius=6)
    pygame.draw.rect(s, c, (x - h // 2 + 3, y - h // 2 + 6, h - 6, h - 10), border_radius=4)
    # Đầu
    pygame.draw.rect(s, c2, (x - 10, y - h // 2 - 8, 20, 16), border_radius=4)
    # Mắt phát sáng
    glow = abs(math.sin(t / 600)) * 50
    eye_c = (int(100 + glow), int(200 + glow * 0.5), 255)
    pygame.draw.circle(s, eye_c, (x - 5, y - h // 2 - 2), 3)
    pygame.draw.circle(s, eye_c, (x + 5, y - h // 2 - 2), 3)
    # Tay đá
    pygame.draw.rect(s, c2, (x - h // 2 - 8, y - 6, 10, 16), border_radius=3)
    pygame.draw.rect(s, c2, (x + h // 2 - 2, y - 6, 10, 16), border_radius=3)
    # Vết nứt
    pygame.draw.line(s, (60, 55, 70), (x - 4, y - h // 2 + 8), (x + 2, y + 4), 1)


def _draw_wraith(s, x, y, h, c, c2, t):
    """Wraith — hồn ma, lơ lửng, trong suốt."""
    float_y = math.sin(t / 400) * 5
    y2 = y + float_y
    # Thân mờ (dùng surface riêng với alpha)
    ws = pygame.Surface((h * 2 + 10, h * 2 + 20), pygame.SRCALPHA)
    cx, cy = h + 5, h + 5
    # Áo choàng
    pygame.draw.ellipse(ws, (*c2, 140), (cx - h // 2, cy - h // 2, h, h + 8))
    # Phần dưới mờ dần
    for i in range(5):
        alpha = 100 - i * 20
        yw = cy + h // 2 + i * 3
        ww = h - i * 3
        if ww > 4 and alpha > 0:
            pygame.draw.ellipse(ws, (*c, alpha), (cx - ww // 2, yw, ww, 4))
    # Đầu
    pygame.draw.circle(ws, (*c, 180), (cx, cy - h // 2 + 4), 8)
    # Mắt phát sáng xanh
    pygame.draw.circle(ws, (100, 200, 255, 220), (cx - 4, cy - h // 2 + 3), 3)
    pygame.draw.circle(ws, (100, 200, 255, 220), (cx + 4, cy - h // 2 + 3), 3)
    s.blit(ws, (x - h - 5, int(y2) - h - 5))


def _draw_dragon(s, x, y, h, c, c2, t):
    """Dragon — to, cánh, sừng."""
    pygame.draw.ellipse(s, c2, (x - h + 2, y - h + 10, h * 2 - 4, h * 2 - 10))
    pygame.draw.ellipse(s, c, (x - h + 6, y - h + 14, h * 2 - 12, h * 2 - 18))
    wing_c = tuple(min(255, v + 40) for v in c2)
    flap = math.sin(t / 350) * 6
    pygame.draw.polygon(s, wing_c, [
        (x - h + 4, y - 6), (x - h - 14, y - h + flap), (x - h + 2, y + 4)])
    pygame.draw.polygon(s, wing_c, [
        (x + h - 4, y - 6), (x + h + 14, y - h - flap), (x + h - 2, y + 4)])
    pygame.draw.circle(s, (255, 100, 50), (x - 6, y - 4), 5)
    pygame.draw.circle(s, (255, 100, 50), (x + 6, y - 4), 5)
    pygame.draw.circle(s, (30, 10, 10), (x - 6, y - 4), 2)
    pygame.draw.circle(s, (30, 10, 10), (x + 6, y - 4), 2)
    pygame.draw.polygon(s, c2, [
        (x - 6, y - h + 12), (x - 10, y - h - 2), (x - 2, y - h + 10)])
    pygame.draw.polygon(s, c2, [
        (x + 6, y - h + 12), (x + 10, y - h - 2), (x + 2, y - h + 10)])


def _draw_default(s, x, y, h, c, c2, t):
    """Fallback — hình tròn đơn giản."""
    pygame.draw.circle(s, c2, (x, y), h)
    pygame.draw.circle(s, c, (x, y), h - 3)
    pygame.draw.circle(s, (255, 255, 255), (x - 4, y - 3), 3)
    pygame.draw.circle(s, (255, 255, 255), (x + 4, y - 3), 3)
    pygame.draw.circle(s, (20, 20, 30), (x - 3, y - 2), 2)
    pygame.draw.circle(s, (20, 20, 30), (x + 5, y - 2), 2)


# Mapping monster_type → draw function
_DRAW_FUNCTIONS = {
    "bat": _draw_bat,
    "slime": _draw_slime,
    "goblin": _draw_goblin,
    "skeleton": _draw_skeleton,
    "wolf": _draw_wolf,
    "spider": _draw_spider,
    "orc": _draw_orc,
    "demon": _draw_demon,
    "golem": _draw_golem,
    "wraith": _draw_wraith,
    "dragon": _draw_dragon,
}
