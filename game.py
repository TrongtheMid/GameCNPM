"""
game.py — Class Game: quản lý game loop, state, và tương tác giữa các hệ thống.
"""

import pygame
import random
import math
from settings import (
    SCREEN_WIDTH, SCREEN_HEIGHT, FPS, TITLE, TILE_SIZE,
    MONSTER_TYPES, MAX_MONSTERS, MONSTER_SPAWN_INTERVAL,
    MONSTER_SPAWN_RADIUS_MIN, MONSTER_SPAWN_RADIUS_MAX,
    MONSTER_DESPAWN_RADIUS,
)
from player import Player
from monster import Monster
from world import World
from camera import Camera
from fog import FogOfWar
from particles import ParticleSystem
from ui import UI, MenuButton, InventoryUI
from utils import distance
from save_manager import SaveManager
from inventory import Inventory
from items import Item, ItemType
from drop_item import DroppedItem
from settings import MONSTER_LOOT_TABLE
import random as _rnd


class Game:
    """
    Game loop chính.
    Quản lý state (MENU, PLAYING, GAME_OVER, HOW_TO_PLAY).
    """

    # Game states
    STATE_MENU = "menu"
    STATE_PLAYING = "playing"
    STATE_GAME_OVER = "game_over"
    STATE_HOWTOPLAY = "howtoplay"
    STATE_PAUSED = "paused"

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.state = self.STATE_MENU

        # Menu animation timer
        self.menu_timer = 0

        # Game systems (khởi tạo khi bắt đầu game)
        self.world = None
        self.player = None
        self.camera = None
        self.fog = None
        self.particles = None
        self.monsters = []
        self.monster_spawn_timer = 0
        self.show_full_map = False # Toggle map toàn bản đồ

        # UI
        self.ui = UI()
        self.ui.init_fonts()
        self.inv_ui = InventoryUI()
        self.inv_ui.init_fonts()
        self.show_inventory = False

        # Buttons
        self.menu_buttons = []
        self.gameover_buttons = []
        self.howtoplay_buttons = []
        self.pause_buttons = []
        self._create_menu_buttons()
        self._create_gameover_buttons()
        self._create_howtoplay_buttons()
        self._create_pause_buttons()

    def new_game(self, same_seed=False, keep_stats=False):
        """Bắt đầu game mới hoặc sang thế giới mới."""
        if same_seed and hasattr(self, 'world') and self.world:
            seed = self.world.seed
        else:
            seed = random.randint(0, 999999)
            
        # Lưu lại stats nếu cần sang thế giới mới
        old_stats = None
        if keep_stats and self.player:
            old_stats = {
                "level": self.player.level,
                "xp": self.player.xp,
                "hp": self.player.hp,
                "max_hp": self.player.max_hp,
                "atk": self.player.atk,
                "defense": self.player.defense,
                "speed": self.player.speed,
                "direction": self.player.direction
            }
            
        self.world = World(seed)
        spawn_x, spawn_y = self.world.get_spawn_position()

        self.player = Player(spawn_x, spawn_y)
        self.player.world_ref = self.world

        # Áp dụng stats cũ nếu có
        if old_stats:
            self.player.level   = old_stats["level"]
            self.player.xp      = old_stats["xp"]
            self.player.hp      = old_stats["hp"]
            self.player.max_hp  = old_stats["max_hp"]
            self.player.atk     = old_stats["atk"]
            self.player.defense = old_stats["defense"]
            self.player.speed   = old_stats["speed"]
            self.player.direction = old_stats["direction"]

        self.inventory   = Inventory()
        self.dropped_items = []
        self.show_inventory = False
        self.inv_ui.held_item = None
        self.inv_ui.held_src  = None

        self.camera = Camera()
        self.fog = FogOfWar()
        self.particles = ParticleSystem()
        self.monsters = []
        self.monster_spawn_timer = 0
        self.state = self.STATE_PLAYING

        # Camera snap to player
        self.camera.follow(self.player.x, self.player.y)
        self.camera.x = self.camera.target_x
        self.camera.y = self.camera.target_y

        # Initial fog reveal
        self.fog.update(self.player.grid_x, self.player.grid_y, self.world)

    def run(self):
        """Main game loop."""
        while self.running:
            dt_ms = self.clock.tick(FPS)
            dt_ms = min(dt_ms, 50)  # cap delta time

            self._handle_events()

            if self.state == self.STATE_MENU:
                self._update_menu(dt_ms)
                self._render_menu()
            elif self.state == self.STATE_PLAYING:
                self._update_playing(dt_ms)
                self._render_playing()
            elif self.state == self.STATE_GAME_OVER:
                self._update_game_over(dt_ms)
                self._render_game_over()
            elif self.state == self.STATE_PAUSED:
                self._update_paused(dt_ms)
                self._render_paused()
            elif self.state == self.STATE_HOWTOPLAY:
                self._update_howtoplay(dt_ms)
                self._render_howtoplay()

            pygame.display.flip()

        # Auto-save khi thoát game nếu đang chơi
        if self.state == self.STATE_PLAYING and hasattr(self, 'player') and self.player.alive:
            print("[Auto-Save] Saving game before exit...")
            SaveManager.save_game(self)

        pygame.quit()

    # ─── BUTTON SYSTEM ─────────────────────────────────────

    def _create_menu_buttons(self):
        cx = SCREEN_WIDTH // 2
        by = SCREEN_HEIGHT // 2 + 10
        bw, bh = 280, 48
        gap = 56

        has_save = SaveManager.has_save()
        save_sub = None
        if has_save:
            info = SaveManager.get_save_info()
            if info:
                save_sub = f"Lv.{info['level']}  HP:{info['hp']}/{info['max_hp']}"

        self.menu_buttons = [
            MenuButton(cx, by, bw, bh, "NEW GAME", "new_game",
                       color=(50, 160, 80)),
            MenuButton(cx, by + gap, bw, bh, "CONTINUE", "load_game",
                       color=(50, 120, 200), sub_text=save_sub,
                       enabled=has_save),
            MenuButton(cx, by + gap * 2, bw, bh, "NEW WORLD", "reset_map",
                       color=(180, 70, 70), sub_text="New layout, keep level"),
            MenuButton(cx, by + gap * 3, bw, bh, "HOW TO PLAY", "howtoplay",
                       color=(180, 140, 50)),
            MenuButton(cx, by + gap * 4, bw, bh, "QUIT", "quit",
                       color=(160, 60, 60)),
        ]

    def _create_gameover_buttons(self):
        cx = SCREEN_WIDTH // 2
        by = SCREEN_HEIGHT // 2 + 30
        bw, bh = 240, 48
        gap = 56
        self.gameover_buttons = [
            MenuButton(cx, by, bw, bh, "RETRY", "retry",
                       color=(50, 160, 80)),
            MenuButton(cx, by + gap, bw, bh, "MAIN MENU", "main_menu",
                       color=(50, 120, 200)),
            MenuButton(cx, by + gap * 2, bw, bh, "QUIT", "quit",
                       color=(160, 60, 60)),
        ]

    def _create_howtoplay_buttons(self):
        cx = SCREEN_WIDTH // 2
        self.howtoplay_buttons = [
            MenuButton(cx, SCREEN_HEIGHT - 60, 240, 48, "BACK", "back_to_menu",
                       color=(80, 120, 180)),
        ]

    def _create_pause_buttons(self):
        cx = SCREEN_WIDTH // 2
        by = SCREEN_HEIGHT // 2 - 20
        bw, bh = 240, 48
        gap = 56
        self.pause_buttons = [
            MenuButton(cx, by, bw, bh, "RESUME", "resume",
                       color=(50, 160, 80)),
            MenuButton(cx, by + gap, bw, bh, "MAIN MENU", "main_menu",
                       color=(160, 60, 60)),
        ]

    def _handle_menu_action(self, action):
        if action == "new_game":
            self.new_game(same_seed=False)
        elif action == "reset_map":
            self.new_game(same_seed=False, keep_stats=True)
        elif action == "load_game":
            if SaveManager.has_save() and SaveManager.load_game(self):
                self.ui.show_notification("GAME LOADED!", 1500)
        elif action == "howtoplay":
            self.state = self.STATE_HOWTOPLAY
        elif action == "quit":
            self.running = False
        elif action == "retry":
            self.new_game()
        elif action == "resume":
            self.state = self.STATE_PLAYING
        elif action == "main_menu" or action == "back_to_menu":
            self.state = self.STATE_MENU
            self._create_menu_buttons()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == self.STATE_PLAYING:
                        if self.show_inventory:
                            self.show_inventory = False
                            self.inv_ui.cancel_drag(self.inventory)
                        else:
                            self.state = self.STATE_PAUSED
                    elif self.state == self.STATE_PAUSED:
                        self.state = self.STATE_PLAYING
                    elif self.state == self.STATE_GAME_OVER:
                        self.state = self.STATE_MENU
                        self._create_menu_buttons()
                    elif self.state == self.STATE_HOWTOPLAY:
                        self.state = self.STATE_MENU
                        self._create_menu_buttons()
                    else:
                        self.running = False

                elif event.key == pygame.K_F5:
                    if self.state == self.STATE_PLAYING and self.player.alive:
                        if SaveManager.save_game(self):
                            self.ui.show_notification("GAME SAVED!", 1500)
                        else:
                            self.ui.show_notification("SAVE FAILED!", 1500)

                elif event.key == pygame.K_F9:
                    if SaveManager.has_save() and SaveManager.load_game(self):
                        self.ui.show_notification("GAME LOADED!", 1500)

                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT, pygame.K_SPACE):
                    if self.state == self.STATE_PLAYING and self.player.alive:
                        if self.player.dash():
                            self.particles.emit_slash(
                                self.player.x, self.player.y,
                                math.degrees(math.atan2(self.player.dash_vy,
                                                        self.player.dash_vx)),
                                color=(100, 180, 255), count=8)
                
                elif event.key == pygame.K_m:
                    if self.state == self.STATE_PLAYING:
                        self.show_full_map = not self.show_full_map
                        if self.show_full_map:
                            self.ui.show_notification("WORLD MAP OPENED", 1000)

                elif event.key == pygame.K_b:
                    if self.state == self.STATE_PLAYING:
                        self.show_inventory = not self.show_inventory
                        if not self.show_inventory:
                            self.inv_ui.cancel_drag(self.inventory)

                elif event.key == pygame.K_q:
                    if self.state == self.STATE_PLAYING and self.show_inventory:
                        self._handle_inventory_drop_key()

                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3,
                                   pygame.K_4, pygame.K_5):
                    if self.state == self.STATE_PLAYING and not self.show_inventory:
                        idx = event.key - pygame.K_1
                        self.inventory.selected_hotbar = idx

                elif event.key == pygame.K_f:
                    if self.state == self.STATE_PLAYING:
                        self._pickup_nearby_items()

                elif event.key == pygame.K_e:
                    if self.state == self.STATE_PLAYING and not self.show_inventory:
                        idx = self.inventory.selected_hotbar
                        notif = self.inventory.use_hotbar(idx, self.player)
                        if notif:
                            self.ui.show_notification(notif, 1200)

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == self.STATE_MENU:
                    for btn in self.menu_buttons:
                        action = btn.handle_click(event.pos)
                        if action:
                            self._handle_menu_action(action)
                            break
                elif self.state == self.STATE_GAME_OVER:
                    for btn in self.gameover_buttons:
                        action = btn.handle_click(event.pos)
                        if action:
                            self._handle_menu_action(action)
                            break
                elif self.state == self.STATE_HOWTOPLAY:
                    for btn in self.howtoplay_buttons:
                        action = btn.handle_click(event.pos)
                        if action:
                            self._handle_menu_action(action)
                            break
                elif self.state == self.STATE_PAUSED:
                    for btn in self.pause_buttons:
                        action = btn.handle_click(event.pos)
                        if action:
                            self._handle_menu_action(action)
                            break
                elif self.state == self.STATE_PLAYING and self.player.alive:
                    if self.show_inventory:
                        res = self.inv_ui.handle_click(event.pos, self.inventory, self.player)
                        if res:
                            kind, val = res
                            if kind == 'notif':
                                self.ui.show_notification(val, 1200)
                            elif kind == 'drop':
                                self._drop_item_from_player(val)
                                self.ui.show_notification(f"Vứt {val.name}", 1000)
                    else:
                        # Tính góc từ player đến chuột
                        mx, my = event.pos
                        sx, sy = self.camera.apply(self.player.x, self.player.y)
                        import math as _m
                        atk_angle = _m.degrees(_m.atan2(my - sy, mx - sx))
                        slash = self.player.attack_at_angle(atk_angle)
                        if slash:
                            self.particles.emit_slash(
                                self.player.x, self.player.y, slash.angle)

    # ─── MENU ──────────────────────────────────────────────

    def _update_menu(self, dt_ms):
        self.menu_timer += dt_ms / 1000
        # Refresh continue button info
        for btn in self.menu_buttons:
            if btn.action_id == "load_game":
                btn.enabled = SaveManager.has_save()
                if btn.enabled:
                    info = SaveManager.get_save_info()
                    if info:
                        btn.sub_text = f"Lv.{info['level']}  HP:{info['hp']}/{info['max_hp']}"
                    else:
                        btn.sub_text = None
                else:
                    btn.sub_text = None
                break
        mouse_pos = pygame.mouse.get_pos()
        for btn in self.menu_buttons:
            btn.update(dt_ms, mouse_pos)

    def _render_menu(self):
        self.ui.render_menu(self.screen, self.menu_timer)
        for btn in self.menu_buttons:
            btn.render(self.screen, self.ui.font_medium, self.ui.font_small)

    # ─── HOW TO PLAY ──────────────────────────────────────

    def _update_howtoplay(self, dt_ms):
        self.menu_timer += dt_ms / 1000
        mouse_pos = pygame.mouse.get_pos()
        for btn in self.howtoplay_buttons:
            btn.update(dt_ms, mouse_pos)

    def _render_howtoplay(self):
        self.ui.render_howtoplay(self.screen, self.menu_timer)
        for btn in self.howtoplay_buttons:
            btn.render(self.screen, self.ui.font_medium, self.ui.font_small)

    # ─── PLAYING ───────────────────────────────────────────

    def _update_playing(self, dt_ms):
        if not self.player.alive:
            self.state = self.STATE_GAME_OVER
            self._create_gameover_buttons()
            return

        # Player input & update
        keys = pygame.key.get_pressed()
        self.player.handle_input(keys)

        # Cập nhật hướng kiếm theo hướng di chuyển
        self.player.update_aim_from_movement()

        self.player.update(dt_ms, self.world)

        # Camera
        self.camera.follow(self.player.x, self.player.y)
        self.camera.update()

        # Fog of war
        self.fog.update(self.player.grid_x, self.player.grid_y, self.world)

        # Monster spawning
        self._spawn_monsters(dt_ms)

        # Monster update & combat
        self._update_monsters(dt_ms)

        # Combat: player slash → monsters
        self._check_slash_hits()

        # Combat: monsters → player
        self._check_monster_attacks()

        # Particles
        self.particles.update(dt_ms)

        # Dropped items update
        for d in self.dropped_items:
            d.update(dt_ms, self.player.x, self.player.y)
        self.dropped_items = [d for d in self.dropped_items if d.alive]

        # UI
        self.ui.update(dt_ms)

    def _spawn_monsters(self, dt_ms):
        """Spawn quái quanh player."""
        self.monster_spawn_timer += dt_ms
        if self.monster_spawn_timer < MONSTER_SPAWN_INTERVAL:
            return
        self.monster_spawn_timer = 0

        alive_count = sum(1 for m in self.monsters if m.alive)
        if alive_count >= MAX_MONSTERS:
            return

        available_types = list(MONSTER_TYPES.keys()) # Mở khóa tất cả quái vật từ level 1
        if not available_types:
            available_types = ["slime"]

        weights = []
        for t in available_types:
            min_lvl = MONSTER_TYPES[t]["min_level"]
            w = max(1, 10 - (self.player.level - min_lvl))
            weights.append(w)

        monster_type = random.choices(available_types, weights=weights, k=1)[0]

        angle = random.uniform(0, 2 * math.pi)
        dist = random.randint(
            MONSTER_SPAWN_RADIUS_MIN * TILE_SIZE,
            MONSTER_SPAWN_RADIUS_MAX * TILE_SIZE,
        )
        spawn_x = self.player.x + math.cos(angle) * dist
        spawn_y = self.player.y + math.sin(angle) * dist

        if self.world.is_walkable(spawn_x, spawn_y, 20):
            monster = Monster(spawn_x, spawn_y, monster_type)
            self.monsters.append(monster)

        self._despawn_far_monsters()

    def _despawn_far_monsters(self):
        despawn_dist = MONSTER_DESPAWN_RADIUS * TILE_SIZE
        new_list = []
        for m in self.monsters:
            if not m.alive:
                continue
            dist = distance(m.x, m.y, self.player.x, self.player.y)
            if dist < despawn_dist:
                new_list.append(m)
        self.monsters = new_list

    def _update_monsters(self, dt_ms):
        for m in self.monsters:
            if m.alive:
                m.update(dt_ms, self.player, self.world)

    def _check_slash_hits(self):
        from settings import TILE_TREE, TILE_BUSH
        for slash in self.player.weapon.active_slashes:
            # Tương tác với quái vật
            for m in self.monsters:
                if not m.alive:
                    continue
                if slash.check_hit(m.x, m.y, m.id):
                    actual_dmg = m.take_damage(slash.damage)
                    m.apply_knockback(self.player.x, self.player.y)
                    self.camera.add_shake(3)

                    self.particles.emit_hit(m.x, m.y, m.color)
                    self.ui.add_damage_number(m.x, m.y - 20, actual_dmg)

                    if not m.alive:
                        self.particles.emit_death(m.x, m.y, m.color)
                        self.particles.emit_xp(m.x, m.y)
                        leveled = self.player.gain_xp(m.xp_reward)
                        if leveled:
                            self.particles.emit_levelup(
                                self.player.x, self.player.y)
                            self.ui.show_notification(
                                f"LEVEL UP! Lv.{self.player.level}")
                            self.camera.add_shake(5)
                        # Loot drop
                        self._drop_loot(m)
            
            # Tương tác với môi trường (chặt cây, bụi rậm)
            affected_tiles = self.world.get_tiles_in_radius(slash.x, slash.y, slash.range)
            for tile in affected_tiles:
                # Dùng ID ảo cho tile (tọa độ gx, gy) để SlashEffect không chém trúng 1 tile nhiều lần trong 1 frame
                tile_id = f"tile_{tile.grid_x}_{tile.grid_y}"
                if slash.check_hit(tile.world_x + 24, tile.world_y + 24, tile_id):
                    if self.world.cut_tile(tile.grid_x, tile.grid_y):
                        # Hiệu ứng lá bay
                        self.particles.emit_hit(tile.world_x + 24, tile.world_y + 24, (60, 140, 60))
                        self.camera.add_shake(1)

    def _check_monster_attacks(self):
        for m in self.monsters:
            if not m.alive:
                continue
            if m.can_attack_player(self.player):
                dmg = m.do_attack()
                actual = self.player.take_damage(dmg)
                if actual > 0:
                    self.camera.add_shake(4)
                    self.particles.emit_hit(
                        self.player.x, self.player.y, (255, 80, 80))
                    self.ui.add_damage_number(
                        self.player.x, self.player.y - 30,
                        actual, (255, 100, 100))

    def _render_playing(self):
        self.screen.fill((18, 20, 28))
        self.world.render(self.screen, self.camera)
        # Dropped items
        for d in self.dropped_items:
            d.render(self.screen, self.camera)
        for m in self.monsters:
            if m.alive:
                if self.camera.is_visible(m.x, m.y, m.size):
                    m.render(self.screen, self.camera, self.ui.font_small)
        self.player.render(self.screen, self.camera)
        self.particles.render(self.screen, self.camera)
        self.fog.render(self.screen, self.camera,
                        self.player.grid_x, self.player.grid_y)
        self.ui.render(self.screen, self.camera, self.player,
                       self.fog, self.monsters)
        # Hotbar & buffs
        self.inv_ui.render_hotbar(self.screen, self.inventory, self.ui.font_small)
        self.inv_ui.render_buffs(self.screen, self.player, self.ui.font_small)

        if self.show_full_map:
            self.ui.render_full_map(self.screen, self.world, self.fog, self.player, self.monsters)

        if self.show_inventory:
            self.inv_ui.render(self.screen, self.inventory, self.player)

    # ── loot helpers ───────────────────────────────────────────

    def _drop_loot(self, monster):
        table = MONSTER_LOOT_TABLE.get(monster.monster_type, [])
        for item_name, chance in table:
            if _rnd.random() < chance:
                item_type = getattr(ItemType, item_name, None)
                if item_type:
                    self.dropped_items.append(
                        DroppedItem(monster.x, monster.y, Item(item_type)))

    def _pickup_nearby_items(self):
        picked = []
        notif  = None
        for d in self.dropped_items:
            if d.alive and d.can_pickup(self.player.x, self.player.y):
                if self.inventory.add_item(d.item):
                    d.alive = False
                    notif   = f"Nhặt {d.item.name}!"
                    picked.append(d)
                else:
                    self.ui.show_notification("Kho đồ đầy!", 1000)
                    break
        if notif:
            self.ui.show_notification(notif, 1000)

    def _handle_inventory_drop_key(self):
        """Xử lý phím Q để vứt item đang hover."""
        mouse_pos = pygame.mouse.get_pos()
        res = self.inv_ui.get_item_at_pos(mouse_pos, self.inventory)
        if res:
            item, kind, key = res
            if item:
                # Vứt 1 cái (nếu là stack) hoặc vứt hết
                if item.quantity > 1:
                    to_drop = item.copy(1)
                    item.quantity -= 1
                else:
                    to_drop = item
                    if kind == 'inv':
                        self.inventory.slots[key] = None
                    elif kind == 'equip':
                        self.inventory.equipment[key] = None
                        self.player.unequip_item(to_drop)
                
                self._drop_item_from_player(to_drop)
                self.ui.show_notification(f"Vứt {to_drop.name}", 1000)

    def _drop_item_from_player(self, item):
        """Tạo DroppedItem tại vị trí player."""
        self.dropped_items.append(
            DroppedItem(self.player.x, self.player.y, item))

    # ─── GAME OVER ─────────────────────────────────────────

    def _update_game_over(self, dt_ms):
        mouse_pos = pygame.mouse.get_pos()
        for btn in self.gameover_buttons:
            btn.update(dt_ms, mouse_pos)

    def _render_game_over(self):
        self._render_playing()
        self.ui.render_game_over(self.screen, self.player)
        for btn in self.gameover_buttons:
            btn.render(self.screen, self.ui.font_medium, self.ui.font_small)

    # ─── PAUSED ───────────────────────────────────────────

    def _update_paused(self, dt_ms):
        mouse_pos = pygame.mouse.get_pos()
        for btn in self.pause_buttons:
            btn.update(dt_ms, mouse_pos)

    def _render_paused(self):
        self._render_playing()
        # Semi-transparent overlay
        overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        self.screen.blit(overlay, (0, 0))
        
        # Draw PAUSED text
        title = self.ui.font_large.render("PAUSED", True, (255, 255, 255))
        self.screen.blit(title, (SCREEN_WIDTH // 2 - title.get_width() // 2, SCREEN_HEIGHT // 2 - 120))

        for btn in self.pause_buttons:
            btn.render(self.screen, self.ui.font_medium, self.ui.font_small)

