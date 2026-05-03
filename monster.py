"""
monster.py — Class Monster: quái vật với AI tuần tra và đuổi theo player.
Rendering được delegate sang monster_sprites.py (hỗ trợ asset + fallback code).
"""

import pygame
import math
import random
from settings import (
    TILE_SIZE, MONSTER_TYPES, KNOCKBACK_FORCE,
)
from utils import distance
from monster_sprites import MonsterSpriteManager


class Monster:
    """Quái vật với AI cơ bản: patrol → chase → attack."""

    _next_id = 0

    def __init__(self, x, y, monster_type="slime"):
        Monster._next_id += 1
        self.id = Monster._next_id
        self.x = float(x)
        self.y = float(y)
        self.monster_type = monster_type

        # Load stats từ settings
        stats = MONSTER_TYPES[monster_type]
        self.max_hp = stats["hp"]
        self.hp = self.max_hp
        self.atk = stats["atk"]
        self.defense = stats["def"]
        self.speed = stats["speed"]
        self.xp_reward = stats["xp"]
        self.size = stats["size"]
        self.color = stats["color"]
        self.color2 = stats["color2"]
        self.detect_range = stats["detect_range"] * TILE_SIZE

        # AI state
        self.state = "patrol"  # patrol, chase, hurt
        self.patrol_target_x = x
        self.patrol_target_y = y
        self.patrol_timer = 0
        self.patrol_interval = random.randint(2000, 5000)

        # Combat
        self.hurt_timer = 0
        self.knockback_vx = 0
        self.knockback_vy = 0
        self.attack_cooldown = 0
        self.attack_interval = 1000  # ms giữa các đòn

        # Animation
        self.anim_timer = 0
        self.flash_timer = 0

        self.alive = True

    @property
    def grid_x(self):
        return int(self.x) // TILE_SIZE

    @property
    def grid_y(self):
        return int(self.y) // TILE_SIZE

    def take_damage(self, damage):
        """Nhận sát thương. Trả về damage thực."""
        actual = max(1, damage - self.defense)
        self.hp -= actual
        self.flash_timer = 150
        self.hurt_timer = 200
        self.state = "hurt"
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
        return actual

    def apply_knockback(self, from_x, from_y):
        """Bị đẩy lùi từ nguồn sát thương."""
        dx = self.x - from_x
        dy = self.y - from_y
        dist = max(1, math.sqrt(dx * dx + dy * dy))
        self.knockback_vx = (dx / dist) * KNOCKBACK_FORCE
        self.knockback_vy = (dy / dist) * KNOCKBACK_FORCE

    def update(self, dt_ms, player, world):
        """Cập nhật AI và vị trí."""
        if not self.alive:
            return

        # Timers
        self.anim_timer += dt_ms
        if self.flash_timer > 0:
            self.flash_timer -= dt_ms
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt_ms

        # Knockback
        if abs(self.knockback_vx) > 0.1 or abs(self.knockback_vy) > 0.1:
            new_x = self.x + self.knockback_vx
            new_y = self.y + self.knockback_vy
            if world.is_walkable(new_x, self.y, self.size // 3):
                self.x = new_x
            if world.is_walkable(self.x, new_y, self.size // 3):
                self.y = new_y
            self.knockback_vx *= 0.8
            self.knockback_vy *= 0.8
            return

        # Hurt recovery
        if self.hurt_timer > 0:
            self.hurt_timer -= dt_ms
            if self.hurt_timer <= 0:
                self.state = "patrol"
            return

        # Distance to player
        dist_to_player = distance(self.x, self.y, player.x, player.y)

        # State machine
        if dist_to_player < self.detect_range:
            self.state = "chase"
        elif self.state == "chase" and dist_to_player > self.detect_range * 1.5:
            self.state = "patrol"

        if self.state == "chase":
            self._chase(player, world, dt_ms)
        else:
            self._patrol(world, dt_ms)

    def _chase(self, player, world, dt_ms):
        """Đuổi theo player."""
        dx = player.x - self.x
        dy = player.y - self.y
        dist = max(1, math.sqrt(dx * dx + dy * dy))
        move_x = (dx / dist) * self.speed
        move_y = (dy / dist) * self.speed
        new_x = self.x + move_x
        new_y = self.y + move_y
        if world.is_walkable(new_x, self.y, self.size // 3):
            self.x = new_x
        if world.is_walkable(self.x, new_y, self.size // 3):
            self.y = new_y

    def _patrol(self, world, dt_ms):
        """Đi tuần tra ngẫu nhiên."""
        self.patrol_timer += dt_ms
        if self.patrol_timer >= self.patrol_interval:
            self.patrol_timer = 0
            self.patrol_interval = random.randint(2000, 5000)
            self.patrol_target_x = self.x + random.randint(-100, 100)
            self.patrol_target_y = self.y + random.randint(-100, 100)

        dx = self.patrol_target_x - self.x
        dy = self.patrol_target_y - self.y
        dist = math.sqrt(dx * dx + dy * dy)

        if dist > 5:
            move_x = (dx / dist) * self.speed * 0.5
            move_y = (dy / dist) * self.speed * 0.5
            new_x = self.x + move_x
            new_y = self.y + move_y
            if world.is_walkable(new_x, self.y, self.size // 3):
                self.x = new_x
            if world.is_walkable(self.x, new_y, self.size // 3):
                self.y = new_y

    def can_attack_player(self, player):
        """Kiểm tra có thể tấn công player không."""
        if self.attack_cooldown > 0:
            return False
        dist = distance(self.x, self.y, player.x, player.y)
        return dist < (self.size + player.size) * 0.5

    def do_attack(self):
        """Thực hiện tấn công, reset cooldown."""
        self.attack_cooldown = self.attack_interval
        return self.atk

    def render(self, surface, camera, font=None):
        """Vẽ quái vật — delegate sang MonsterSpriteManager."""
        if not self.alive:
            return

        sx, sy = camera.apply(self.x, self.y)
        half = self.size // 2
        flash = self.flash_timer > 0

        # Delegate rendering (asset hoặc code fallback)
        MonsterSpriteManager.render(
            surface, self.monster_type, sx, sy, half,
            self.color, self.color2, self.anim_timer, flash
        )

        # Vẽ tên quái vật
        if font:
            name_text = self.monster_type.capitalize()
            # Bóng đổ cho chữ
            from utils import draw_text
            draw_text(surface, name_text, sx, sy - half - 22, font, (20, 20, 30), center=True)
            draw_text(surface, name_text, sx - 1, sy - half - 23, font, (240, 240, 240), center=True)

        # HP bar (luôn vẽ bằng code)
        if self.hp < self.max_hp:
            bar_w = self.size
            bar_h = 4
            bar_x = sx - bar_w // 2
            bar_y = sy - half - 10
            pygame.draw.rect(surface, (60, 20, 20),
                             (bar_x - 1, bar_y - 1, bar_w + 2, bar_h + 2))
            hp_ratio = self.hp / self.max_hp
            pygame.draw.rect(surface, (220, 50, 50),
                             (bar_x, bar_y, int(bar_w * hp_ratio), bar_h))

    def __repr__(self):
        return f"Monster({self.monster_type}, id={self.id}, hp={self.hp}/{self.max_hp})"
