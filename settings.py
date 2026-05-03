"""
settings.py — Tất cả hằng số và cấu hình game.
Tập trung quản lý để dễ chỉnh sửa và cân bằng game.
"""

import pygame

# ─── Display ───────────────────────────────────────────────
SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "RPG Adventure"

# ─── Tile & World ─────────────────────────────────────────
TILE_SIZE = 48
WORLD_WIDTH = 200   # tiles
WORLD_HEIGHT = 200  # tiles
CHUNK_SIZE = 16     # tiles per chunk

# ─── Tile Types ────────────────────────────────────────────
TILE_GRASS = 0
TILE_STONE = 1
TILE_WATER = 2
TILE_FLOWER = 3
TILE_TREE = 4
TILE_DARK_GRASS = 5
TILE_PATH = 6
TILE_BUSH = 7

# Tiles mà player không đi qua được
SOLID_TILES = {TILE_STONE, TILE_WATER, TILE_TREE, TILE_BUSH}

# ─── Colors ────────────────────────────────────────────────
# Palette chính — warm fantasy theme
COL_BG = (18, 20, 28)
COL_GRASS_1 = (76, 145, 65)
COL_GRASS_2 = (62, 125, 55)
COL_DARK_GRASS = (50, 105, 45)
COL_PATH = (165, 140, 100)
COL_STONE = (120, 115, 130)
COL_STONE_DARK = (90, 85, 100)
COL_WATER = (60, 120, 190)
COL_WATER_LIGHT = (80, 150, 220)
COL_FLOWER_1 = (220, 80, 80)
COL_FLOWER_2 = (240, 200, 60)
COL_FLOWER_3 = (180, 100, 220)
COL_TREE_TRUNK = (110, 75, 45)
COL_TREE_LEAVES = (45, 120, 50)
COL_TREE_LEAVES_2 = (55, 140, 60)

# UI Colors
COL_HP_BAR = (220, 50, 50)
COL_HP_BG = (80, 30, 30)
COL_XP_BAR = (50, 180, 220)
COL_XP_BG = (30, 60, 80)
COL_UI_BG = (20, 22, 32, 200)
COL_UI_BORDER = (80, 85, 110)
COL_TEXT = (240, 235, 220)
COL_TEXT_SHADOW = (20, 20, 30)
COL_GOLD = (255, 215, 0)
COL_WHITE = (255, 255, 255)
COL_BLACK = (0, 0, 0)
COL_RED = (220, 50, 50)
COL_GREEN = (50, 200, 80)

# Fog
COL_FOG = (8, 10, 16)

# ─── Player ────────────────────────────────────────────────
PLAYER_SPEED = 3.5
PLAYER_BASE_HP = 100
PLAYER_BASE_ATK = 15
PLAYER_BASE_DEF = 5
PLAYER_SIZE = 40          # pixel size of player sprite
PLAYER_VISION_RADIUS = 9  # tiles

# Level up thresholds: XP needed = base * level^exponent
XP_BASE = 30
XP_EXPONENT = 1.5

# Stats gain per level
LEVEL_HP_GAIN = 15
LEVEL_ATK_GAIN = 3
LEVEL_DEF_GAIN = 1
LEVEL_SPEED_GAIN = 0.1

# Attack
ATTACK_RANGE = 60
ATTACK_ARC = 120       # degrees of slash arc
ATTACK_COOLDOWN = 400   # ms
ATTACK_DURATION = 250    # ms
KNOCKBACK_FORCE = 8

# Dash
DASH_SPEED = 12         # tốc độ dash (pixels/frame)
DASH_DURATION = 120     # ms thời gian dash
DASH_COOLDOWN = 800     # ms cooldown giữa các lần dash
DASH_INVINCIBLE = True  # bất tử khi dash

# ─── Monsters ──────────────────────────────────────────────
MONSTER_SPAWN_RADIUS_MIN = 12  # tiles from player
MONSTER_SPAWN_RADIUS_MAX = 20
MONSTER_DESPAWN_RADIUS = 30    # tiles from player
MAX_MONSTERS = 25
MONSTER_SPAWN_INTERVAL = 2000  # ms

# Thư mục assets — đặt sprite ảnh tại đây
# Nếu file không tồn tại, sẽ fallback vẽ bằng code
import os
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")

# Monster definitions: {type: {stats}}
# "asset_path": đường dẫn tương đối trong ASSETS_DIR (ví dụ: "monsters/slime.png")
#               Nếu file tồn tại → load sprite, nếu không → vẽ bằng code
MONSTER_TYPES = {
    "bat": {
        "hp": 18,
        "atk": 4,
        "def": 0,
        "speed": 2.5,
        "xp": 8,
        "size": 22,
        "color": (100, 80, 120),
        "color2": (70, 55, 90),
        "detect_range": 7,
        "min_level": 1,
        "asset_path": "monsters/bat.png",
    },
    "slime": {
        "hp": 30,
        "atk": 5,
        "def": 1,
        "speed": 1.2,
        "xp": 10,
        "size": 28,
        "color": (80, 200, 100),
        "color2": (60, 160, 80),
        "detect_range": 6,
        "min_level": 1,
        "asset_path": "monsters/slime.png",
    },
    "goblin": {
        "hp": 40,
        "atk": 8,
        "def": 2,
        "speed": 2.0,
        "xp": 15,
        "size": 30,
        "color": (120, 180, 60),
        "color2": (90, 140, 40),
        "detect_range": 7,
        "min_level": 2,
        "asset_path": "monsters/goblin.png",
    },
    "skeleton": {
        "hp": 60,
        "atk": 12,
        "def": 3,
        "speed": 1.8,
        "xp": 25,
        "size": 36,
        "color": (200, 195, 180),
        "color2": (160, 155, 140),
        "detect_range": 8,
        "min_level": 3,
        "asset_path": "monsters/skeleton.png",
    },
    "wolf": {
        "hp": 50,
        "atk": 14,
        "def": 2,
        "speed": 2.8,
        "xp": 20,
        "size": 34,
        "color": (140, 130, 120),
        "color2": (100, 90, 80),
        "detect_range": 10,
        "min_level": 3,
        "asset_path": "monsters/wolf.png",
    },
    "spider": {
        "hp": 45,
        "atk": 10,
        "def": 2,
        "speed": 2.3,
        "xp": 18,
        "size": 32,
        "color": (60, 50, 50),
        "color2": (40, 30, 30),
        "detect_range": 6,
        "min_level": 4,
        "asset_path": "monsters/spider.png",
    },
    "orc": {
        "hp": 90,
        "atk": 18,
        "def": 5,
        "speed": 1.6,
        "xp": 40,
        "size": 42,
        "color": (100, 140, 70),
        "color2": (70, 100, 45),
        "detect_range": 8,
        "min_level": 5,
        "asset_path": "monsters/orc.png",
    },
    "demon": {
        "hp": 120,
        "atk": 22,
        "def": 6,
        "speed": 2.2,
        "xp": 60,
        "size": 44,
        "color": (200, 50, 60),
        "color2": (150, 30, 40),
        "detect_range": 10,
        "min_level": 6,
        "asset_path": "monsters/demon.png",
    },
    "golem": {
        "hp": 200,
        "atk": 25,
        "def": 15,
        "speed": 0.8,
        "xp": 80,
        "size": 50,
        "color": (130, 125, 140),
        "color2": (90, 85, 100),
        "detect_range": 6,
        "min_level": 7,
        "asset_path": "monsters/golem.png",
    },
    "wraith": {
        "hp": 80,
        "atk": 28,
        "def": 3,
        "speed": 2.5,
        "xp": 70,
        "size": 40,
        "color": (140, 160, 200),
        "color2": (80, 100, 150),
        "detect_range": 12,
        "min_level": 8,
        "asset_path": "monsters/wraith.png",
    },
    "dragon": {
        "hp": 250,
        "atk": 35,
        "def": 12,
        "speed": 1.5,
        "xp": 150,
        "size": 52,
        "color": (180, 60, 200),
        "color2": (130, 40, 160),
        "detect_range": 12,
        "min_level": 10,
        "asset_path": "monsters/dragon.png",
    },
}

# ─── Particles ─────────────────────────────────────────────
PARTICLE_GRAVITY = 0.15
PARTICLE_LIFETIME_MIN = 300
PARTICLE_LIFETIME_MAX = 800

# ─── Minimap ───────────────────────────────────────────────
MINIMAP_SIZE = 160
MINIMAP_MARGIN = 15
MINIMAP_SCALE = 1  # pixels per tile on minimap

# ─── Loot Tables ───────────────────────────────────────────
# Format: { monster_type: [(ItemType_name, drop_chance), ...] }
MONSTER_LOOT_TABLE = {
    "bat": [
        ("POTION_HP_S", 0.30),
    ],
    "slime": [
        ("POTION_HP_S", 0.40),
        ("GEM_GREEN",   0.02),
    ],
    "goblin": [
        ("POTION_HP_S",  0.30),
        ("POTION_ATK",   0.10),
        ("SWORD_IRON",   0.05),
    ],
    "skeleton": [
        ("POTION_HP_S",   0.20),
        ("POTION_DEF",    0.10),
        ("ARMOR_LEATHER", 0.05),
    ],
    "wolf": [
        ("POTION_HP_S",  0.30),
        ("POTION_SPEED", 0.12),
    ],
    "spider": [
        ("POTION_HP_S",  0.20),
        ("POTION_SPEED", 0.10),
        ("GEM_GREEN",    0.03),
    ],
    "orc": [
        ("POTION_HP_L",  0.20),
        ("POTION_ATK",   0.15),
        ("SWORD_IRON",   0.08),
        ("ARMOR_IRON",   0.05),
    ],
    "demon": [
        ("POTION_HP_L",  0.30),
        ("POTION_ATK",   0.20),
        ("POTION_DEF",   0.15),
        ("SWORD_SILVER", 0.06),
        ("GEM_RED",      0.04),
    ],
    "golem": [
        ("POTION_HP_L",  0.40),
        ("ARMOR_IRON",   0.10),
        ("ARMOR_GOLD",   0.04),
        ("GEM_BLUE",     0.05),
    ],
    "wraith": [
        ("POTION_HP_L",  0.30),
        ("SWORD_SILVER", 0.08),
        ("GEM_RED",      0.06),
        ("POTION_SPEED", 0.20),
    ],
    "dragon": [
        ("POTION_HP_L",  0.50),
        ("SWORD_GOLD",   0.10),
        ("ARMOR_GOLD",   0.08),
        ("GEM_RED",      0.10),
        ("GEM_BLUE",     0.10),
    ],
}
