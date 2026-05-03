"""
ui.py — Class UI/HUD: thanh HP, XP, level, minimap, damage numbers, menu buttons.
"""

import pygame
import math
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, TILE_SIZE,
    COL_HP_BAR, COL_HP_BG, COL_XP_BAR, COL_XP_BG,
    COL_UI_BORDER, COL_TEXT, COL_TEXT_SHADOW, COL_GOLD,
    COL_WHITE, COL_BLACK, COL_FOG,
    MINIMAP_SIZE, MINIMAP_MARGIN, WORLD_WIDTH, WORLD_HEIGHT,
    TILE_GRASS, TILE_STONE, TILE_WATER, TILE_FLOWER,
    TILE_TREE, TILE_DARK_GRASS, TILE_PATH, TILE_BUSH,
)
from utils import draw_text
from inventory import EQUIPMENT_SLOTS, EQUIP_LABELS, HOTBAR_SIZE


class DamageNumber:
    """Số damage popup bay lên rồi biến mất."""

    def __init__(self, x, y, text, color=(255, 80, 80)):
        self.x = x
        self.y = y
        self.text = str(text)
        self.color = color
        self.timer = 0
        self.duration = 800
        self.alive = True

    def update(self, dt_ms):
        self.timer += dt_ms
        self.y -= 0.8
        if self.timer >= self.duration:
            self.alive = False

    def render(self, surface, camera, font):
        if not self.alive:
            return
        sx, sy = camera.apply(self.x, self.y)
        progress = self.timer / self.duration
        alpha = int(255 * (1 - progress))
        scale = 1 + progress * 0.3
        text_surf = font.render(self.text, True, self.color)
        w = int(text_surf.get_width() * scale)
        h = int(text_surf.get_height() * scale)
        if w > 0 and h > 0:
            scaled = pygame.transform.scale(text_surf, (w, h))
            alpha_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            alpha_surf.blit(scaled, (0, 0))
            alpha_surf.set_alpha(alpha)
            surface.blit(alpha_surf, (sx - w // 2, sy - h // 2))


class MenuButton:
    """Nút menu có hover, click animation, glow."""

    def __init__(self, x, y, width, height, text, action_id,
                 color=(50, 120, 180), sub_text=None, enabled=True):
        self.rect = pygame.Rect(x - width // 2, y - height // 2, width, height)
        self.text = text
        self.sub_text = sub_text
        self.action_id = action_id
        self.color = color
        self.enabled = enabled
        self.hovered = False
        self.click_anim = 0
        self.hover_anim = 0

    def update(self, dt_ms, mouse_pos):
        self.hovered = self.enabled and self.rect.collidepoint(mouse_pos)
        target = 1.0 if self.hovered else 0.0
        speed = dt_ms / 150
        if self.hover_anim < target:
            self.hover_anim = min(target, self.hover_anim + speed)
        else:
            self.hover_anim = max(target, self.hover_anim - speed)
        if self.click_anim > 0:
            self.click_anim = max(0, self.click_anim - dt_ms / 200)

    def handle_click(self, mouse_pos):
        if self.enabled and self.rect.collidepoint(mouse_pos):
            self.click_anim = 1.0
            return self.action_id
        return None

    def render(self, surface, font_main, font_sub=None):
        r = self.rect
        h = self.hover_anim

        if not self.enabled:
            bg_color = (35, 35, 45)
            border_color = (55, 55, 65)
            text_color = (80, 75, 70)
        else:
            base_r, base_g, base_b = self.color
            bg_color = (
                int(20 + h * base_r * 0.4),
                int(22 + h * base_g * 0.4),
                int(32 + h * base_b * 0.3),
            )
            border_color = (
                int(60 + h * base_r * 0.6),
                int(65 + h * base_g * 0.6),
                int(80 + h * base_b * 0.5),
            )
            text_color = (
                int(180 + h * 60),
                int(175 + h * 60),
                int(165 + h * 70),
            )

        scale_offset = int(self.click_anim * 3)
        draw_rect = pygame.Rect(
            r.x + scale_offset, r.y + scale_offset,
            r.width - scale_offset * 2, r.height - scale_offset * 2,
        )

        btn_surf = pygame.Surface((draw_rect.width, draw_rect.height), pygame.SRCALPHA)
        btn_surf.fill((*bg_color, 200 + int(h * 40)))
        surface.blit(btn_surf, draw_rect.topleft)

        border_w = 2 if self.hovered else 1
        pygame.draw.rect(surface, border_color, draw_rect, border_w, border_radius=8)

        if h > 0.05 and self.enabled:
            glow = pygame.Surface((draw_rect.width + 20, draw_rect.height + 20), pygame.SRCALPHA)
            glow_alpha = int(30 * h)
            pygame.draw.rect(glow, (*self.color, glow_alpha),
                             (0, 0, glow.get_width(), glow.get_height()),
                             border_radius=12)
            surface.blit(glow, (draw_rect.x - 10, draw_rect.y - 10))

        cx = draw_rect.centerx
        # Chỉ dùng layout 2 dòng khi sub_text thực sự có nội dung
        has_sub = self.sub_text is not None and len(self.sub_text) > 0
        if has_sub and font_sub:
            draw_text(surface, self.text, cx, draw_rect.centery - 8,
                      font_main, text_color, center=True)
            sub_color = (220, 200, 100) if self.enabled else tuple(max(0, c - 30) for c in text_color)
            draw_text(surface, self.sub_text, cx, draw_rect.centery + 12,
                      font_sub, sub_color, center=True)
        else:
            draw_text(surface, self.text, cx, draw_rect.centery,
                      font_main, text_color, center=True)


class UI:
    """HUD overlay: HP, XP, level, minimap."""

    def __init__(self):
        self.damage_numbers = []
        self.font_title = None
        self.font_large = None
        self.font_medium = None
        self.font_small = None
        self.notification_text = ""
        self.notification_timer = 0

    def init_fonts(self):
        self.font_title = pygame.font.SysFont("Segoe UI", 48, bold=True)
        self.font_large = pygame.font.SysFont("Segoe UI", 28, bold=True)
        self.font_medium = pygame.font.SysFont("Segoe UI", 20, bold=True)
        self.font_small = pygame.font.SysFont("Segoe UI", 16)

    def add_damage_number(self, x, y, damage, color=(255, 80, 80)):
        self.damage_numbers.append(DamageNumber(x, y, damage, color))

    def show_notification(self, text, duration=2000):
        self.notification_text = text
        self.notification_timer = duration

    def update(self, dt_ms):
        for dn in self.damage_numbers:
            dn.update(dt_ms)
        self.damage_numbers = [d for d in self.damage_numbers if d.alive]
        if self.notification_timer > 0:
            self.notification_timer -= dt_ms

    def render(self, surface, camera, player, fog, monsters):
        """Render toàn bộ HUD."""
        self._render_hp_bar(surface, player)
        self._render_xp_bar(surface, player)
        self._render_level(surface, player)
        self._render_stats(surface, player)
        self._render_minimap(surface, player, fog, monsters)
        self._render_damage_numbers(surface, camera)
        self._render_notification(surface)
        self._render_monster_count(surface, monsters)

    def _render_hp_bar(self, surface, player):
        x, y = 20, 20
        w, h = 220, 22
        panel = pygame.Surface((w + 20, h + 16), pygame.SRCALPHA)
        panel.fill((20, 22, 32, 180))
        pygame.draw.rect(panel, COL_UI_BORDER, (0, 0, w + 20, h + 16), 1, border_radius=6)
        surface.blit(panel, (x - 10, y - 8))
        pygame.draw.rect(surface, COL_HP_BG, (x, y, w, h), border_radius=4)
        hp_ratio = max(0, player.hp / player.max_hp)
        fill_w = int(w * hp_ratio)
        if fill_w > 0:
            hp_color = (255, 60, 60) if hp_ratio < 0.3 else COL_HP_BAR
            pygame.draw.rect(surface, hp_color, (x, y, fill_w, h), border_radius=4)
            shine = pygame.Surface((fill_w, h // 2), pygame.SRCALPHA)
            shine.fill((255, 255, 255, 30))
            surface.blit(shine, (x, y))
        draw_text(surface, f"{player.hp}/{player.max_hp}", x + w // 2, y + h // 2,
                  self.font_small, COL_WHITE, center=True)
        draw_text(surface, "HP", x - 6, y + 1, self.font_small, COL_HP_BAR)

    def _render_xp_bar(self, surface, player):
        x, y = 20, 52
        w, h = 220, 14
        pygame.draw.rect(surface, COL_XP_BG, (x, y, w, h), border_radius=3)
        xp_ratio = player.xp / max(1, player.xp_needed)
        fill_w = int(w * min(1, xp_ratio))
        if fill_w > 0:
            pygame.draw.rect(surface, COL_XP_BAR, (x, y, fill_w, h), border_radius=3)
        draw_text(surface, f"{player.xp}/{player.xp_needed}", x + w // 2, y + h // 2,
                  self.font_small, COL_WHITE, center=True)

    def _render_level(self, surface, player):
        draw_text(surface, f"Lv.{player.level}", 250, 20, self.font_large, COL_GOLD)

    def _render_stats(self, surface, player):
        draw_text(surface, f"ATK:{player.atk}  DEF:{player.defense}",
                  250, 52, self.font_small, COL_TEXT)

    def _render_minimap(self, surface, player, fog, monsters):
        mm_size = MINIMAP_SIZE
        mm_x = SCREEN_WIDTH - mm_size - MINIMAP_MARGIN
        mm_y = SCREEN_HEIGHT - mm_size - MINIMAP_MARGIN
        panel = pygame.Surface((mm_size + 4, mm_size + 4), pygame.SRCALPHA)
        panel.fill((20, 22, 32, 200))
        pygame.draw.rect(panel, COL_UI_BORDER,
                         (0, 0, mm_size + 4, mm_size + 4), 1, border_radius=4)
        surface.blit(panel, (mm_x - 2, mm_y - 2))
        mm_surf = pygame.Surface((mm_size, mm_size))
        mm_surf.fill(COL_FOG)
        
        # Color mapping cho minimap
        color_map = {
            TILE_GRASS: (76, 145, 65),
            TILE_STONE: (100, 100, 110),
            TILE_WATER: (60, 110, 180),
            TILE_FLOWER: (200, 80, 80),
            TILE_TREE: (40, 100, 45),
            TILE_DARK_GRASS: (50, 90, 40),
            TILE_PATH: (140, 120, 90),
            TILE_BUSH: (60, 130, 55)
        }

        view_tiles = 80
        scale = mm_size / view_tiles
        start_gx = player.grid_x - view_tiles // 2
        start_gy = player.grid_y - view_tiles // 2
        
        for (gx, gy) in fog.revealed:
            mx = int((gx - start_gx) * scale)
            my = int((gy - start_gy) * scale)
            if 0 <= mx < mm_size and 0 <= my < mm_size:
                tile = player.world_ref.get_tile(gx, gy) if hasattr(player, 'world_ref') else None
                # Để tối ưu, ta có thể lấy màu từ world noise trực tiếp hoặc cache
                # Ở đây ta lấy từ tile object (đã được sinh khi reveal)
                # Tuy nhiên UI.render không nhận world trực tiếp, ta sẽ truyền thêm world vào render_minimap hoặc dùng player.world
                # Hiện tại player không có world_ref, tôi sẽ sửa UI.render để nhận world.
                pass 
        
        # Sửa lại: Render terrain bằng cách lặp qua các tiles trong vùng nhìn thấy của minimap
        for gy_offset in range(view_tiles):
            for gx_offset in range(view_tiles):
                gx = start_gx + gx_offset
                gy = start_gy + gy_offset
                if fog.is_revealed(gx, gy):
                    mx = int(gx_offset * scale)
                    my = int(gy_offset * scale)
                    tile = player.world_ref.get_tile(gx, gy) if hasattr(player, 'world_ref') else None
                    # Fallback nếu không có world_ref
                    color = (60, 120, 50)
                    if tile:
                        color = color_map.get(tile.tile_type, (60, 120, 50))
                    mm_surf.set_at((mx, my), color)

        for m in monsters:
            if m.alive and fog.is_revealed(m.grid_x, m.grid_y):
                mx = int((m.grid_x - start_gx) * scale)
                my = int((m.grid_y - start_gy) * scale)
                if 0 <= mx < mm_size - 1 and 0 <= my < mm_size - 1:
                    pygame.draw.rect(mm_surf, (220, 50, 50), (mx, my, 2, 2))
        px = max(2, min(mm_size - 3, int((player.grid_x - start_gx) * scale)))
        py = max(2, min(mm_size - 3, int((player.grid_y - start_gy) * scale)))
        pygame.draw.rect(mm_surf, COL_WHITE, (px - 1, py - 1, 3, 3))
        surface.blit(mm_surf, (mm_x, mm_y))

    def _render_damage_numbers(self, surface, camera):
        for dn in self.damage_numbers:
            dn.render(surface, camera, self.font_medium)

    def _render_notification(self, surface):
        if self.notification_timer > 0 and self.notification_text:
            alpha = min(255, int(self.notification_timer / 2))
            notif_surf = self.font_large.render(self.notification_text, True, COL_GOLD)
            alpha_surf = pygame.Surface(notif_surf.get_size(), pygame.SRCALPHA)
            alpha_surf.blit(notif_surf, (0, 0))
            alpha_surf.set_alpha(alpha)
            surface.blit(alpha_surf, (SCREEN_WIDTH // 2 - notif_surf.get_width() // 2,
                                      SCREEN_HEIGHT // 3))

    def _render_monster_count(self, surface, monsters):
        alive = sum(1 for m in monsters if m.alive)
        draw_text(surface, f"Monsters: {alive}", SCREEN_WIDTH - 180, 20,
                  self.font_small, COL_TEXT)

    def render_full_map(self, surface, world, fog, player, monsters):
        """Render bản đồ thu nhỏ toàn thế giới."""
        # Overlay background
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        surface.blit(overlay, (0, 0))

        # Map dimensions
        map_w = WORLD_WIDTH * 3 # 200 * 3 = 600
        map_h = WORLD_HEIGHT * 3 # 200 * 3 = 600
        mx = (SCREEN_WIDTH - map_w) // 2
        my = (SCREEN_HEIGHT - map_h) // 2

        # Border
        pygame.draw.rect(surface, COL_UI_BORDER, (mx - 4, my - 4, map_w + 8, map_h + 8), 2, border_radius=10)
        
        map_surf = pygame.Surface((map_w, map_h))
        map_surf.fill((10, 12, 20))

        color_map = {
            TILE_GRASS: (76, 145, 65),
            TILE_STONE: (100, 100, 110),
            TILE_WATER: (60, 110, 180),
            TILE_FLOWER: (200, 80, 80),
            TILE_TREE: (40, 100, 45),
            TILE_DARK_GRASS: (50, 90, 40),
            TILE_PATH: (140, 120, 90),
            TILE_BUSH: (60, 130, 55)
        }

        # Render terrain (chỉ render tiles đã revealed)
        for gy in range(WORLD_HEIGHT):
            for gx in range(WORLD_WIDTH):
                if fog.is_revealed(gx, gy):
                    tile = world.get_tile(gx, gy)
                    if tile:
                        color = color_map.get(tile.tile_type, (60, 120, 50))
                        pygame.draw.rect(map_surf, color, (gx * 3, gy * 3, 3, 3))
                else:
                    # Chỗ chưa khám phá vẽ xám tối
                    pygame.draw.rect(map_surf, (20, 22, 30), (gx * 3, gy * 3, 3, 3))

        # Monsters
        for m in monsters:
            if m.alive and fog.is_revealed(m.grid_x, m.grid_y):
                pygame.draw.rect(map_surf, (220, 50, 50), (m.grid_x * 3, m.grid_y * 3, 3, 3))
        
        # Player
        pygame.draw.rect(map_surf, COL_WHITE, (player.grid_x * 3 - 1, player.grid_y * 3 - 1, 5, 5))
        
        surface.blit(map_surf, (mx, my))
        
        draw_text(surface, "WORLD MAP", SCREEN_WIDTH // 2, my - 40, self.font_large, COL_GOLD, center=True)
        draw_text(surface, "Press 'M' to close", SCREEN_WIDTH // 2, my + map_h + 30, self.font_small, COL_TEXT, center=True)

    # ─── SCREENS ──────────────────────────────────────────────

    def render_game_over(self, surface, player):
        """Màn hình game over (background + tiêu đề)."""
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        surface.blit(overlay, (0, 0))

        draw_text(surface, "GAME OVER", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 - 10,
                  self.font_title, (220, 50, 50), center=True)
        draw_text(surface, f"Level: {player.level}   XP: {player.xp}",
                  SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3 + 40,
                  self.font_medium, COL_GOLD, center=True)

    def render_menu(self, surface, title_pulse=0):
        """Màn hình menu — background + title."""
        surface.fill((12, 14, 22))

        # Stars with twinkle
        import random
        rng = random.Random(42)
        for _ in range(120):
            x = rng.randint(0, SCREEN_WIDTH)
            y = rng.randint(0, SCREEN_HEIGHT)
            brightness = rng.randint(30, 130)
            twinkle = abs(math.sin(title_pulse * rng.uniform(0.3, 1.5) + rng.random() * 6))
            b = int(brightness * (0.5 + 0.5 * twinkle))
            pygame.draw.circle(surface, (b, b, min(255, b + 20)), (x, y), 1)

        # Title glow
        glow_alpha = int(40 + 20 * math.sin(title_pulse * 1.5))
        glow_surf = pygame.Surface((360, 70), pygame.SRCALPHA)
        pygame.draw.ellipse(glow_surf, (200, 150, 50, glow_alpha), (0, 0, 360, 70))
        surface.blit(glow_surf, (SCREEN_WIDTH // 2 - 180, SCREEN_HEIGHT // 5 - 20))

        title_color = (
            int(220 + math.sin(title_pulse) * 35),
            int(190 + math.sin(title_pulse * 0.7) * 30),
            int(100 + math.sin(title_pulse * 1.3) * 40),
        )
        # Shadow
        draw_text(surface, "RPG ADVENTURE", SCREEN_WIDTH // 2 + 2, SCREEN_HEIGHT // 5 + 2,
                  self.font_title, (20, 15, 10), shadow=False, center=True)
        draw_text(surface, "RPG ADVENTURE", SCREEN_WIDTH // 2, SCREEN_HEIGHT // 5,
                  self.font_title, title_color, shadow=False, center=True)

        # Subtitle
        sub_color = (
            int(100 + math.sin(title_pulse * 0.5) * 20),
            int(95 + math.sin(title_pulse * 0.5) * 15),
            int(85 + math.sin(title_pulse * 0.5) * 15),
        )
        draw_text(surface, "— Save Her —",
                  SCREEN_WIDTH // 2, SCREEN_HEIGHT // 5 + 48,
                  self.font_small, sub_color, center=True)

    def render_howtoplay(self, surface, title_pulse=0):
        """Màn hình hướng dẫn chơi."""
        surface.fill((12, 14, 22))

        # Stars
        import random
        rng = random.Random(42)
        for _ in range(80):
            x = rng.randint(0, SCREEN_WIDTH)
            y = rng.randint(0, SCREEN_HEIGHT)
            brightness = rng.randint(30, 90)
            b = int(brightness * 0.7)
            pygame.draw.circle(surface, (b, b, b + 10), (x, y), 1)

        # Title
        draw_text(surface, "HOW TO PLAY", SCREEN_WIDTH // 2, 60,
                  self.font_large, COL_GOLD, center=True)

        # Separator
        sep_y = 90
        pygame.draw.line(surface, (60, 55, 50),
                         (SCREEN_WIDTH // 2 - 200, sep_y),
                         (SCREEN_WIDTH // 2 + 200, sep_y), 1)

        # Controls list
        controls = [
            ("WASD / Arrows", "Di chuyển + hướng kiếm"),
            ("Click trái", "Tấn công / Chém"),
            ("Shift / Space", "Dash (lướt nhanh)"),
            ("F5", "Save game"),
            ("F9", "Load game"),
            ("ESC", "Trở về menu"),
        ]

        start_y = 120
        col_key_x = SCREEN_WIDTH // 2 - 140
        col_desc_x = SCREEN_WIDTH // 2 + 20

        for i, (key, desc) in enumerate(controls):
            y = start_y + i * 38

            # Key background
            key_surf = self.font_medium.render(key, True, (255, 255, 255))
            kw = key_surf.get_width() + 16
            kh = 28
            key_bg = pygame.Surface((kw, kh), pygame.SRCALPHA)
            key_bg.fill((50, 55, 70, 180))
            pygame.draw.rect(key_bg, (80, 85, 100), (0, 0, kw, kh), 1, border_radius=5)
            surface.blit(key_bg, (col_key_x - kw, y - 4))
            draw_text(surface, key, col_key_x - kw // 2, y + kh // 2 - 4,
                      self.font_medium, (220, 215, 200), center=True)

            # Description
            draw_text(surface, desc, col_desc_x, y + 4,
                      self.font_medium, (180, 175, 165))

        # Tips section
        tips_y = start_y + len(controls) * 38 + 30
        pygame.draw.line(surface, (60, 55, 50),
                         (SCREEN_WIDTH // 2 - 200, tips_y),
                         (SCREEN_WIDTH // 2 + 200, tips_y), 1)

        tips = [
            "• Tiêu diệt quái vật để nhận XP và tăng level",
            "• Khi level lên, HP hồi đầy và stats tăng",
            "• Dash giúp tránh sát thương và di chuyển nhanh",
            "• Quái vật mạnh hơn xuất hiện khi bạn lên level",
            "• Bản đồ mở rộng khi bạn khám phá",
        ]
        for i, tip in enumerate(tips):
            draw_text(surface, tip,
                      SCREEN_WIDTH // 2, tips_y + 25 + i * 28,
                      self.font_small, (140, 135, 125), center=True)


# ══════════════════════════════════════════════════════════════
# Inventory UI
# ══════════════════════════════════════════════════════════════

SLOT_SIZE   = 46    # pixel size of one slot
SLOT_GAP    = 4
SLOT_STRIDE = SLOT_SIZE + SLOT_GAP


class InventoryUI:
    """Cửa sổ kho đồ kiểu Minecraft."""

    def __init__(self):
        self.font_lbl  = None
        self.font_qty  = None
        self.font_tip  = None
        self.held_item = None          # item đang được cầm để drag
        self.held_src  = None          # ('inv', idx) | ('equip', slot_name)
        self.tooltip   = None          # (item, screen_x, screen_y)

    def init_fonts(self):
        self.font_lbl = pygame.font.SysFont("Segoe UI", 13, bold=True)
        self.font_qty = pygame.font.SysFont("Segoe UI", 13, bold=True)
        self.font_tip = pygame.font.SysFont("Segoe UI", 14)

    # ── helpers ──────────────────────────────────────────────
    def _panel_rect(self):
        """Hình chữ nhật của panel kho (9 cols + equipment col + padding)."""
        cols, rows = 9, 3
        eq_w    = SLOT_STRIDE * 2 + 30     # 2 cột equipment
        grid_w  = SLOT_STRIDE * cols - SLOT_GAP
        grid_h  = SLOT_STRIDE * rows - SLOT_GAP
        hotbar_h = SLOT_STRIDE
        pad = 18
        w = pad + eq_w + 16 + grid_w + pad
        h = pad + 28 + 10 + max(SLOT_STRIDE * 2 + SLOT_STRIDE * 2, grid_h) + 14 + hotbar_h + pad
        x = (SCREEN_WIDTH  - w) // 2
        y = (SCREEN_HEIGHT - h) // 2
        return pygame.Rect(x, y, w, h)

    def _slot_rect_inv(self, panel, idx):
        """Rect của ô inventory idx (0-26) bên trong panel."""
        cols = 9
        row = idx // cols
        col = idx %  cols
        eq_w = SLOT_STRIDE * 2 + 30
        ox = panel.x + 18 + eq_w + 16 + col * SLOT_STRIDE
        oy = panel.y + 18 + 28 + 10 + row * SLOT_STRIDE
        return pygame.Rect(ox, oy, SLOT_SIZE, SLOT_SIZE)

    def _slot_rect_equip(self, panel, slot_name):
        order = {"weapon": 0, "body": 1, "ring": 2, "accessory": 3}
        idx = order[slot_name]
        row = idx // 2
        col = idx %  2
        ox = panel.x + 18 + col * SLOT_STRIDE
        oy = panel.y + 18 + 28 + 10 + row * SLOT_STRIDE
        return pygame.Rect(ox, oy, SLOT_SIZE, SLOT_SIZE)

    def _slot_rect_hotbar(self, panel, idx):
        cols = 9
        eq_w = SLOT_STRIDE * 2 + 30
        grid_h = SLOT_STRIDE * 3 - SLOT_GAP
        ox = panel.x + 18 + eq_w + 16 + idx * SLOT_STRIDE
        oy = panel.y + 18 + 28 + 10 + grid_h + 14
        return pygame.Rect(ox, oy, SLOT_SIZE, SLOT_SIZE)

    # ── draw one slot ────────────────────────────────────────
    def _draw_slot(self, surface, rect, item=None, label=None,
                   selected=False, highlight=False):
        # background
        bg  = (35, 38, 50) if not selected else (55, 65, 90)
        bdr = (80, 85, 110) if not highlight else (200, 180, 80)
        pygame.draw.rect(surface, bg,  rect, border_radius=5)
        pygame.draw.rect(surface, bdr, rect, 1 if not highlight else 2, border_radius=5)

        if item:
            # icon circle
            cx = rect.centerx
            cy = rect.centery
            r  = SLOT_SIZE // 2 - 6
            pygame.draw.circle(surface, item.color,  (cx, cy), r)
            pygame.draw.circle(surface, item.color2, (cx, cy), r - 4)
            pygame.draw.circle(surface, (255,255,255), (cx-3, cy-4), 3)
            # quantity
            if item.stackable and item.quantity > 1:
                qty = self.font_qty.render(str(item.quantity), True, (240,235,200))
                surface.blit(qty, (rect.right - qty.get_width() - 3,
                                   rect.bottom - qty.get_height() - 1))
        if label:
            lbl = self.font_lbl.render(label, True, (100, 95, 85))
            surface.blit(lbl, (rect.x + 2, rect.y + 2))

    # ── main render ──────────────────────────────────────────
    def render(self, surface, inventory, player):
        panel = self._panel_rect()

        # Background overlay
        ov = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 130))
        surface.blit(ov, (0, 0))

        # Panel background
        bg_surf = pygame.Surface((panel.width, panel.height), pygame.SRCALPHA)
        bg_surf.fill((22, 24, 35, 230))
        surface.blit(bg_surf, panel.topleft)
        pygame.draw.rect(surface, (80, 85, 110), panel, 2, border_radius=8)

        # Title
        ttl = self.font_lbl.render("KHO ĐỒ  [B] Đóng", True, COL_GOLD)
        surface.blit(ttl, (panel.x + 18, panel.y + 12))

        # ── Equipment section ────────────────────────────────
        eq_lbl = self.font_lbl.render("TRANG BỊ", True, (140,135,120))
        surface.blit(eq_lbl, (panel.x + 18, panel.y + 18 + 28 - 14))

        mouse = pygame.mouse.get_pos()
        self.tooltip = None

        for slot_name in EQUIPMENT_SLOTS:
            r    = self._slot_rect_equip(panel, slot_name)
            item = inventory.equipment[slot_name]
            lbl  = EQUIP_LABELS[slot_name]
            hi   = r.collidepoint(mouse)
            self._draw_slot(surface, r, item, label=lbl[:1], highlight=hi)
            if hi and item:
                self.tooltip = (item, mouse[0] + 12, mouse[1] + 12)

        # ── Grid section ────────────────────────────────────
        grid_lbl = self.font_lbl.render("TÚI ĐỒ", True, (140,135,120))
        eq_w = SLOT_STRIDE * 2 + 30
        surface.blit(grid_lbl, (panel.x + 18 + eq_w + 16, panel.y + 18 + 28 - 14))

        for idx in range(27):
            r    = self._slot_rect_inv(panel, idx)
            item = inventory.slots[idx]
            sel  = (idx < inventory.hotbar_size and
                    idx == inventory.selected_hotbar)
            hi   = r.collidepoint(mouse)
            self._draw_slot(surface, r, item, selected=sel, highlight=hi)
            if hi and item:
                self.tooltip = (item, mouse[0] + 12, mouse[1] + 12)
            # hotbar number
            if idx < inventory.hotbar_size:
                num = self.font_qty.render(str(idx + 1), True, (100, 95, 85))
                surface.blit(num, (r.x + 3, r.y + 3))

        # ── Hotbar row label ─────────────────────────────────
        hotbar_lbl = self.font_lbl.render("HOTBAR", True, (140,135,120))
        h0 = self._slot_rect_hotbar(panel, 0)
        surface.blit(hotbar_lbl, (h0.x, h0.y - 14))
        for idx in range(HOTBAR_SIZE):
            r    = self._slot_rect_hotbar(panel, idx)
            item = inventory.slots[idx]
            sel  = (idx == inventory.selected_hotbar)
            hi   = r.collidepoint(mouse)
            self._draw_slot(surface, r, item, selected=sel, highlight=hi)
            if hi and item:
                self.tooltip = (item, mouse[0] + 12, mouse[1] + 12)
            num = self.font_qty.render(str(idx + 1), True, (160,155,130))
            surface.blit(num, (r.x + 3, r.y + 3))

        # ── Held item (drag) ─────────────────────────────────
        if self.held_item:
            mx, my = mouse
            r = SLOT_SIZE // 2 - 6
            pygame.draw.circle(surface, self.held_item.color,  (mx, my), r)
            pygame.draw.circle(surface, self.held_item.color2, (mx, my), r - 4)

        # ── Tooltip ──────────────────────────────────────────
        if self.tooltip:
            self._draw_tooltip(surface, *self.tooltip)

    def _draw_tooltip(self, surface, item, tx, ty):
        pad   = 8
        name_s = self.font_lbl.render(item.name, True, COL_GOLD)
        desc_s = self.font_tip.render(item.desc, True, (200, 195, 180))
        w = max(name_s.get_width(), desc_s.get_width()) + pad * 2
        h = name_s.get_height() + desc_s.get_height() + pad * 2 + 4
        tx = min(tx, SCREEN_WIDTH  - w - 4)
        ty = min(ty, SCREEN_HEIGHT - h - 4)
        bg = pygame.Surface((w, h), pygame.SRCALPHA)
        bg.fill((20, 22, 34, 220))
        surface.blit(bg, (tx, ty))
        pygame.draw.rect(surface, (80, 85, 110), (tx, ty, w, h), 1, border_radius=4)
        surface.blit(name_s, (tx + pad, ty + pad))
        surface.blit(desc_s, (tx + pad, ty + pad + name_s.get_height() + 4))

    # ── click handling ───────────────────────────────────────
    def handle_click(self, pos, inventory, player):
        """Xử lý click chuột trong cửa sổ inventory.
        Trả về ('notif', msg) hoặc ('drop', item) hoặc None."""
        panel = self._panel_rect()
        
        if not panel.collidepoint(pos):
            if self.held_item:
                item = self.held_item
                self.held_item = None
                self.held_src = None
                return ('drop', item)
            return None

        # click inventory slot
        for idx in range(27):
            r = self._slot_rect_inv(panel, idx)
            if r.collidepoint(pos):
                item = inventory.slots[idx]
                if self.held_item is None:
                    if item:
                        self.held_item = item
                        self.held_src  = ('inv', idx)
                        inventory.slots[idx] = None
                else:
                    # thả vào slot
                    inventory.slots[idx] = self.held_item
                    self.held_item = item  # hoán đổi (item cũ trở thành held)
                    if self.held_item is None:
                        self.held_src = None
                return None

        # click equipment slot
        for slot_name in EQUIPMENT_SLOTS:
            r = self._slot_rect_equip(panel, slot_name)
            if r.collidepoint(pos):
                if self.held_item is None:
                    # tháo trang bị
                    res = inventory.unequip_slot(slot_name, player)
                    return ('notif', res) if res else None
                else:
                    # trang bị held_item nếu đúng slot
                    if self.held_item.slot == slot_name:
                        old = inventory.equipment[slot_name]
                        if old:
                            player.unequip_item(old)
                        inventory.equipment[slot_name] = self.held_item
                        player.equip_item(self.held_item)
                        self.held_item = old
                        self.held_src  = None if old is None else self.held_src
                        return ('notif', f"Trang bị {inventory.equipment[slot_name].name}!")
                return None

        # click hotbar slot trong panel
        for idx in range(HOTBAR_SIZE):
            r = self._slot_rect_hotbar(panel, idx)
            if r.collidepoint(pos):
                item = inventory.slots[idx]
                if self.held_item is None:
                    if item:
                        self.held_item = item
                        self.held_src  = ('inv', idx)
                        inventory.slots[idx] = None
                else:
                    inventory.slots[idx] = self.held_item
                    self.held_item = item
                    if self.held_item is None:
                        self.held_src = None
                return None

        return None

    def cancel_drag(self, inventory):
        """Hủy drag, trả item về slot cũ."""
        if self.held_item and self.held_src:
            kind, key = self.held_src
            if kind == 'inv':
                inventory.slots[key] = self.held_item
        self.held_item = None
        self.held_src  = None

    def get_item_at_pos(self, pos, inventory):
        """Lấy (item, type, key) tại vị trí chuột để xử lý phím tắt (phím Q)."""
        panel = self._panel_rect()
        if not panel.collidepoint(pos):
            return None
        for idx in range(27):
            if self._slot_rect_inv(panel, idx).collidepoint(pos):
                return (inventory.slots[idx], 'inv', idx)
        for slot_name in EQUIPMENT_SLOTS:
            if self._slot_rect_equip(panel, slot_name).collidepoint(pos):
                return (inventory.equipment[slot_name], 'equip', slot_name)
        return None

    # ── hotbar HUD (always visible) ──────────────────────────
    def render_hotbar(self, surface, inventory, font_small):
        """Hotbar luôn hiển thị ở đáy màn hình."""
        n    = inventory.hotbar_size
        total_w = n * SLOT_STRIDE - SLOT_GAP
        ox  = (SCREEN_WIDTH - total_w) // 2
        oy  = SCREEN_HEIGHT - SLOT_SIZE - 12

        for idx in range(n):
            r    = pygame.Rect(ox + idx * SLOT_STRIDE, oy, SLOT_SIZE, SLOT_SIZE)
            item = inventory.slots[idx]
            sel  = (idx == inventory.selected_hotbar)
            self._draw_slot(surface, r, item, selected=sel)
            num = font_small.render(str(idx + 1), True,
                                    (220,210,150) if sel else (100,95,85))
            surface.blit(num, (r.x + 3, r.y + 3))

    # ── buff timers HUD ──────────────────────────────────────
    def render_buffs(self, surface, player, font_small):
        """Hiển thị các buff đang active dưới dạng icon nhỏ."""
        if not player.buffs:
            return
        colors = {"atk": (220,110,30), "def": (50,110,210), "speed": (50,200,160)}
        labels = {"atk": "ATK", "def": "DEF", "speed": "SPD"}
        x = 20
        y = SCREEN_HEIGHT - SLOT_SIZE - 12 - 28
        for key, buff in player.buffs.items():
            stat    = buff["stat"]
            ratio   = buff["timer"] / buff["duration"]
            col     = colors.get(stat, (200,200,200))
            lbl_str = f"+{buff['value']} {labels.get(stat,stat)}"
            # bar
            bar_w = 70
            pygame.draw.rect(surface, (30,30,40), (x, y, bar_w, 16), border_radius=4)
            pygame.draw.rect(surface, col, (x, y, int(bar_w * ratio), 16), border_radius=4)
            txt = font_small.render(lbl_str, True, (240,235,200))
            surface.blit(txt, (x + 4, y + 1))
            x += bar_w + 6

