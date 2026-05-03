"""
player.py — Class Player: nhân vật chính của game.
Di chuyển, dash, tấn công theo hướng di chuyển, level up, animation.
"""

import pygame
import math
from settings import (
    TILE_SIZE, PLAYER_SPEED, PLAYER_BASE_HP, PLAYER_BASE_ATK,
    PLAYER_BASE_DEF, PLAYER_SIZE, ATTACK_COOLDOWN,
    XP_BASE, XP_EXPONENT, LEVEL_HP_GAIN, LEVEL_ATK_GAIN,
    LEVEL_DEF_GAIN, LEVEL_SPEED_GAIN, KNOCKBACK_FORCE,
    DASH_SPEED, DASH_DURATION, DASH_COOLDOWN, DASH_INVINCIBLE,
    LEVEL_DEF_GAIN, LEVEL_SPEED_GAIN, KNOCKBACK_FORCE,
    DASH_SPEED, DASH_DURATION, DASH_COOLDOWN, DASH_INVINCIBLE,
    SCREEN_WIDTH, SCREEN_HEIGHT, ASSETS_DIR,
)
import os
from weapon import Weapon


class PlayerSpriteManager:
    """Quản lý và load spritesheet cho player."""
    def __init__(self):
        self.animations = {}
        self.load_animations()
        
    def load_animations(self):
        base_path = os.path.join(ASSETS_DIR, "player", "Swordsman_lvl3", "With_shadow")
        
        # 4 hướng di chuyển (row 0: down, row 1: up, row 2: right, row 3: left)
        anim_files = {
            'idle': 'Swordsman_lvl3_Idle_with_shadow.png',
            'run': 'Swordsman_lvl3_Run_with_shadow.png',
            'attack': 'Swordsman_lvl3_attack_with_shadow.png',
            'death': 'Swordsman_lvl3_Death_with_shadow.png',
            'hurt': 'Swordsman_lvl3_Hurt_with_shadow.png',
        }
        
        w, h = 64, 64
        dirs = ['down', 'left', 'right', 'up']
        
        for anim_name, filename in anim_files.items():
            path = os.path.join(base_path, filename)
            self.animations[anim_name] = {d: [] for d in dirs}
            if not os.path.exists(path):
                continue
                
            try:
                img = pygame.image.load(path).convert_alpha()
                frames = img.get_width() // w
                
                for row_idx, direction in enumerate(dirs):
                    for i in range(frames):
                        rect = pygame.Rect(i * w, row_idx * h, w, h)
                        surf = pygame.Surface((w, h), pygame.SRCALPHA)
                        surf.blit(img, (0, 0), rect)
                        self.animations[anim_name][direction].append(surf)
            except Exception as e:
                print(f"[PlayerSpriteManager] Lỗi load {filename}: {e}")

class Player:
    """Nhân vật chính — player character."""

    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.size = PLAYER_SIZE

        # Stats
        self.level = 1
        self.xp = 0
        self.max_hp = PLAYER_BASE_HP
        self.hp = self.max_hp
        self.atk = PLAYER_BASE_ATK
        self.defense = PLAYER_BASE_DEF
        self.speed = PLAYER_SPEED

        # Movement
        self.vx = 0
        self.vy = 0
        self.direction = "down"  # up, down, left, right (body facing)
        self.moving = False

        # Aim — góc kiếm theo hướng di chuyển
        self.aim_angle = 90  # degrees, 0 = right, 90 = down (default)

        # Dash
        self.dash_timer = 0       # thời gian dash còn lại (ms)
        self.dash_cooldown = 0    # cooldown giữa các lần dash (ms)
        self.dash_vx = 0          # hướng dash
        self.dash_vy = 0
        self.is_dashing = False

        # Combat
        self.weapon = Weapon()
        self.attack_cooldown = 0
        self.invincible_timer = 0
        self.invincible_duration = 500  # ms bất tử sau bị đánh

        # Animation
        self.sprite_manager = PlayerSpriteManager()
        self.anim_state = "idle"
        self.facing = "right"
        self.anim_timer = 0
        self.anim_frame = 0
        self.walk_bob = 0

        # Level up effect
        self.levelup_timer = 0

        # Dash trail effect
        self.dash_trail = []  # [(x, y, alpha), ...]

        # Buffs: key -> {stat, value, duration, timer}
        self.buffs = {}
        self.equip_bonus = {"atk": 0, "def": 0, "regen": 0}
        self.regen_timer = 0

        # Alive
        self.alive = True

    @property
    def grid_x(self):
        return int(self.x) // TILE_SIZE

    @property
    def grid_y(self):
        return int(self.y) // TILE_SIZE

    @property
    def xp_needed(self):
        return int(XP_BASE * (self.level ** XP_EXPONENT))

    @property
    def rect(self):
        half = self.size // 2
        return pygame.Rect(self.x - half, self.y - half, self.size, self.size)

    # ── total stats (base + equip + buffs) ──────────────────
    @property
    def total_atk(self):
        b = sum(v["value"] for v in self.buffs.values() if v["stat"] == "atk")
        return self.atk + self.equip_bonus["atk"] + b

    @property
    def total_def(self):
        b = sum(v["value"] for v in self.buffs.values() if v["stat"] == "def")
        return self.defense + self.equip_bonus["def"] + b

    @property
    def total_speed(self):
        b = sum(v["value"] for v in self.buffs.values() if v["stat"] == "speed")
        return self.speed + b

    # ── buff management ─────────────────────────────────────
    def apply_buff(self, stat, value, duration):
        key = f"{stat}_buff"
        self.buffs[key] = {"stat": stat, "value": value, "duration": duration, "timer": duration}

    def update_buffs(self, dt_ms):
        for v in self.buffs.values():
            v["timer"] -= dt_ms
        expired = [k for k, v in self.buffs.items() if v["timer"] <= 0]
        for k in expired:
            del self.buffs[k]

    # ── equipment callbacks ──────────────────────────────────
    def equip_item(self, item):
        e = item.effect
        if e.get("type") == "equip":
            self.equip_bonus["atk"]   += e.get("atk",   0)
            self.equip_bonus["def"]   += e.get("def",   0)
            self.equip_bonus["regen"] += e.get("regen", 0)

    def unequip_item(self, item):
        e = item.effect
        if e.get("type") == "equip":
            self.equip_bonus["atk"]   -= e.get("atk",   0)
            self.equip_bonus["def"]   -= e.get("def",   0)
            self.equip_bonus["regen"] -= e.get("regen", 0)

    def update_aim_from_movement(self):
        """Cập nhật hướng kiếm theo hướng di chuyển (WASD)."""
        if self.moving and (self.vx != 0 or self.vy != 0):
            self.aim_angle = math.degrees(math.atan2(self.vy, self.vx))

    def handle_input(self, keys):
        """Xử lý input di chuyển (WASD). Không thay đổi hướng body khi dash."""
        if self.is_dashing:
            return  # không nhận input khi đang dash

        self.vx = 0
        self.vy = 0
        self.moving = False

        spd = self.total_speed
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            self.vy = -spd
            self.direction = "up"
            self.moving = True
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            self.vy = spd
            self.direction = "down"
            self.moving = True
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            self.vx = -spd
            self.direction = "left"
            self.moving = True
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            self.vx = spd
            self.direction = "right"
            self.moving = True

        # Normalize diagonal movement
        if self.vx != 0 and self.vy != 0:
            factor = 1 / math.sqrt(2)
            self.vx *= factor
            self.vy *= factor

    def dash(self):
        """Thực hiện dash theo hướng di chuyển hiện tại (hoặc hướng body)."""
        if self.dash_cooldown > 0 or self.is_dashing:
            return False

        # Dash theo hướng di chuyển nếu đang di chuyển, ngược lại theo hướng body
        if self.moving and (self.vx != 0 or self.vy != 0):
            dist = math.sqrt(self.vx ** 2 + self.vy ** 2)
            self.dash_vx = (self.vx / dist) * DASH_SPEED
            self.dash_vy = (self.vy / dist) * DASH_SPEED
        else:
            # Dash theo hướng body
            angles = {"right": 0, "down": 90, "left": 180, "up": 270}
            rad = math.radians(angles.get(self.direction, 0))
            self.dash_vx = math.cos(rad) * DASH_SPEED
            self.dash_vy = math.sin(rad) * DASH_SPEED

        self.dash_timer = DASH_DURATION
        self.dash_cooldown = DASH_COOLDOWN
        self.is_dashing = True
        return True

    def attack_at_angle(self, angle_deg=None):
        """Tấn công theo hướng chuột. Trả về SlashEffect hoặc None."""
        if self.attack_cooldown <= 0:
            self.attack_cooldown = ATTACK_COOLDOWN
            aim = angle_deg if angle_deg is not None else self.aim_angle
            
            # Cập nhật hướng mặt theo hướng chém
            if aim is not None:
                norm_angle = aim % 360
                if 45 <= norm_angle < 135:
                    self.facing = "down"
                elif 135 <= norm_angle < 225:
                    self.facing = "left"
                elif 225 <= norm_angle < 315:
                    self.facing = "up"
                else:
                    self.facing = "right"
                    
            self.anim_state = "attack"
            self.anim_frame = 0
            self.anim_timer = 0
            return self.weapon.attack(self.x, self.y, aim, self.total_atk)
        return None

    def take_damage(self, damage):
        """Nhận sát thương. Trả về damage thực tế."""
        if self.invincible_timer > 0:
            return 0
        if DASH_INVINCIBLE and self.is_dashing:
            return 0
        actual = max(1, damage - self.total_def)
        self.hp -= actual
        self.invincible_timer = self.invincible_duration
        if self.hp > 0:
            self.anim_state = "hurt"
            self.anim_frame = 0
            self.anim_timer = 0
        if self.hp <= 0:
            self.hp = 0
            self.alive = False
            self.anim_state = "death"
            self.anim_frame = 0
            self.anim_timer = 0
        return actual

    def gain_xp(self, amount):
        """Nhận XP, tự động level up nếu đủ."""
        self.xp += amount
        leveled = False
        while self.xp >= self.xp_needed:
            self.xp -= self.xp_needed
            self._level_up()
            leveled = True
        return leveled

    def _level_up(self):
        """Tăng level và stats."""
        self.level += 1
        self.max_hp += LEVEL_HP_GAIN
        self.hp = self.max_hp  # Full heal on level up
        self.atk += LEVEL_ATK_GAIN
        self.defense += LEVEL_DEF_GAIN
        self.speed += LEVEL_SPEED_GAIN
        self.levelup_timer = 1500  # ms hiệu ứng level up

    def update(self, dt_ms, world):
        """Cập nhật player mỗi frame."""
        if not self.alive:
            return

        half = self.size // 3  # collision box nhỏ hơn sprite

        # Dash logic
        if self.is_dashing:
            self.dash_timer -= dt_ms
            # Lưu trail
            self.dash_trail.append((self.x, self.y, 200))
            # Di chuyển dash
            new_x = self.x + self.dash_vx
            new_y = self.y + self.dash_vy
            if world.is_walkable(new_x, self.y, half):
                self.x = new_x
            else:
                self.dash_timer = 0  # dừng dash khi va chạm
            if world.is_walkable(self.x, new_y, half):
                self.y = new_y
            else:
                self.dash_timer = 0
            if self.dash_timer <= 0:
                self.is_dashing = False
                self.dash_timer = 0
        else:
            # Normal movement with collision
            new_x = self.x + self.vx
            new_y = self.y + self.vy
            if world.is_walkable(new_x, self.y, half):
                self.x = new_x
            if world.is_walkable(self.x, new_y, half):
                self.y = new_y

        # Update dash trail (fade out)
        new_trail = []
        for tx, ty, ta in self.dash_trail:
            ta -= dt_ms * 0.5
            if ta > 0:
                new_trail.append((tx, ty, ta))
        self.dash_trail = new_trail

        # Timers
        if self.attack_cooldown > 0:
            self.attack_cooldown -= dt_ms
        if self.invincible_timer > 0:
            self.invincible_timer -= dt_ms
        if self.levelup_timer > 0:
            self.levelup_timer -= dt_ms
        if self.dash_cooldown > 0:
            self.dash_cooldown -= dt_ms

        # Buffs
        self.update_buffs(dt_ms)

        # HP Regen từ gem
        regen = self.equip_bonus.get("regen", 0)
        if regen > 0 and self.hp < self.max_hp:
            self.regen_timer += dt_ms
            if self.regen_timer >= 1000:
                self.regen_timer -= 1000
                self.hp = min(self.max_hp, self.hp + regen)

        # Weapon update
        self.weapon.update(dt_ms)

        # Cập nhật hướng facing
        if self.vx > 0:
            self.facing = "right"
        elif self.vx < 0:
            self.facing = "left"
        elif self.vy > 0:
            self.facing = "down"
        elif self.vy < 0:
            self.facing = "up"
            
        # Animation
        self.anim_timer += dt_ms
        
        if not self.alive:
            self.anim_state = "death"
            # Chạy animation death 1 lần rồi dừng ở frame cuối
            frames = len(self.sprite_manager.animations.get("death", {}).get(self.facing, []))
            if frames > 0:
                frame_duration = 100
                if self.anim_frame < frames - 1:
                    if self.anim_timer > frame_duration:
                        self.anim_timer = 0
                        self.anim_frame += 1
            return

        if self.anim_state == "hurt":
            frames = len(self.sprite_manager.animations.get("hurt", {}).get(self.facing, []))
            if frames > 0:
                if self.anim_timer > 80:
                    self.anim_timer = 0
                    self.anim_frame += 1
                    if self.anim_frame >= frames:
                        self.anim_state = "idle"
                        self.anim_frame = 0
        elif self.anim_state == "attack":
            frames = len(self.sprite_manager.animations.get("attack", {}).get(self.facing, []))
            if frames > 0:
                if self.anim_timer > 60:
                    self.anim_timer = 0
                    self.anim_frame += 1
                    if self.anim_frame >= frames:
                        self.anim_state = "idle"
                        self.anim_frame = 0
        else:
            if self.moving or self.is_dashing:
                self.anim_state = "run"
                if self.anim_timer > 100:
                    self.anim_timer = 0
                    frames = len(self.sprite_manager.animations.get("run", {}).get(self.facing, []))
                    if frames > 0:
                        self.anim_frame = (self.anim_frame + 1) % frames
                self.walk_bob = math.sin(self.anim_timer / 50) * 2
            else:
                self.anim_state = "idle"
                if self.anim_timer > 150:
                    self.anim_timer = 0
                    frames = len(self.sprite_manager.animations.get("idle", {}).get(self.facing, []))
                    if frames > 0:
                        self.anim_frame = (self.anim_frame + 1) % frames
                self.walk_bob = 0

        # Ensure chunks are generated around player
        world.ensure_chunks_around(self.x, self.y)

    def render(self, surface, camera):
        """Vẽ player sprite."""
        if not self.alive:
            return

        # Dash trail (ghost images)
        for tx, ty, ta in self.dash_trail:
            tsx, tsy = camera.apply(tx, ty)
            trail_surf = pygame.Surface((self.size, self.size), pygame.SRCALPHA)
            pygame.draw.circle(trail_surf, (100, 160, 255, int(ta)),
                               (self.size // 2, self.size // 2), self.size // 3)
            surface.blit(trail_surf, (tsx - self.size // 2, tsy - self.size // 2))

        sx, sy = camera.apply(self.x, self.y)
        sy += self.walk_bob

        # Blink khi invincible (nhưng không khi dash)
        if self.invincible_timer > 0 and not self.is_dashing:
            if int(self.invincible_timer / 80) % 2 == 0:
                return

        # Dash glow
        if self.is_dashing:
            glow_surf = pygame.Surface((60, 60), pygame.SRCALPHA)
            pygame.draw.circle(glow_surf, (100, 180, 255, 80), (30, 30), 25)
            surface.blit(glow_surf, (sx - 30, sy - 30))

        half = self.size // 2
        
        # === SPRITE ===
        frames = self.sprite_manager.animations.get(self.anim_state, {}).get(self.facing, [])
        if frames and self.anim_frame < len(frames):
            frame_surf = frames[self.anim_frame]
            fw, fh = frame_surf.get_size()
            # Căn chỉnh sprite 64x64 sao cho chân nhân vật chạm đất hợp lý
            # Với sprite swordsman, chân thường nằm ở vị trí y=48
            offset_y = 16 
            surface.blit(frame_surf, (sx - fw // 2, sy - offset_y - fh // 2))
        else:
            # Fallback nếu không có sprite (giữ lại 1 phần nhỏ code cũ để an toàn)
            body_color = (60, 90, 160)
            body_rect = pygame.Rect(sx - half + 8, sy - half + 14, self.size - 16, self.size - 18)
            pygame.draw.rect(surface, body_color, body_rect, border_radius=4)
            pygame.draw.rect(surface, (45, 70, 130), body_rect, 2, border_radius=4)
            head_color = (240, 210, 180)
            pygame.draw.circle(surface, head_color, (sx, int(sy - half + 12)), 10)

        # === DASH COOLDOWN indicator ===
        if self.dash_cooldown > 0:
            cd_ratio = self.dash_cooldown / DASH_COOLDOWN
            cd_w = 20
            cd_h = 3
            cd_x = sx - cd_w // 2
            cd_y = sy + half + 6
            pygame.draw.rect(surface, (40, 40, 60), (cd_x, cd_y, cd_w, cd_h))
            pygame.draw.rect(surface, (100, 180, 255),
                             (cd_x, cd_y, int(cd_w * (1 - cd_ratio)), cd_h))

        # === LEVEL UP GLOW ===
        if self.levelup_timer > 0:
            progress = self.levelup_timer / 1500
            glow_r = int(30 + 20 * progress)
            glow_surf = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
            glow_alpha = int(100 * progress)
            pygame.draw.circle(glow_surf, (255, 215, 0, glow_alpha),
                               (glow_r, glow_r), glow_r)
            surface.blit(glow_surf, (sx - glow_r, sy - glow_r))

        # Weapon effects
        self.weapon.render(surface, camera)
