"""
items.py — Định nghĩa toàn bộ vật phẩm trong game.
"""

from enum import Enum, auto


class ItemType(Enum):
    # Potions
    POTION_HP_S  = auto()
    POTION_HP_L  = auto()
    POTION_SPEED = auto()
    POTION_ATK   = auto()
    POTION_DEF   = auto()
    # Weapons
    SWORD_IRON   = auto()
    SWORD_SILVER = auto()
    SWORD_GOLD   = auto()
    # Armor
    ARMOR_LEATHER = auto()
    ARMOR_IRON    = auto()
    ARMOR_GOLD    = auto()
    # Gems
    GEM_RED   = auto()
    GEM_BLUE  = auto()
    GEM_GREEN = auto()


ITEM_DEFS = {
    ItemType.POTION_HP_S: {
        "name": "Potion HP nhỏ", "desc": "Hồi phục 30 HP",
        "color": (200, 50, 70), "color2": (240, 100, 120),
        "stackable": True, "max_stack": 99, "category": "consumable",
        "effect": {"type": "heal", "value": 30},
    },
    ItemType.POTION_HP_L: {
        "name": "Potion HP lớn", "desc": "Hồi phục 80 HP",
        "color": (180, 20, 50), "color2": (230, 70, 90),
        "stackable": True, "max_stack": 99, "category": "consumable",
        "effect": {"type": "heal", "value": 80},
    },
    ItemType.POTION_SPEED: {
        "name": "Potion Tốc độ", "desc": "+1.5 Tốc độ (15 giây)",
        "color": (50, 200, 160), "color2": (100, 240, 200),
        "stackable": True, "max_stack": 99, "category": "consumable",
        "effect": {"type": "buff", "stat": "speed", "value": 1.5, "duration": 15000},
    },
    ItemType.POTION_ATK: {
        "name": "Potion Sức mạnh", "desc": "+10 ATK (20 giây)",
        "color": (220, 110, 30), "color2": (255, 160, 70),
        "stackable": True, "max_stack": 99, "category": "consumable",
        "effect": {"type": "buff", "stat": "atk", "value": 10, "duration": 20000},
    },
    ItemType.POTION_DEF: {
        "name": "Potion Phòng thủ", "desc": "+8 DEF (20 giây)",
        "color": (50, 110, 210), "color2": (90, 150, 255),
        "stackable": True, "max_stack": 99, "category": "consumable",
        "effect": {"type": "buff", "stat": "def", "value": 8, "duration": 20000},
    },
    ItemType.SWORD_IRON: {
        "name": "Kiếm Sắt", "desc": "+5 ATK",
        "color": (140, 145, 155), "color2": (190, 195, 205),
        "stackable": False, "max_stack": 1, "category": "weapon", "slot": "weapon",
        "effect": {"type": "equip", "atk": 5},
    },
    ItemType.SWORD_SILVER: {
        "name": "Kiếm Bạc", "desc": "+10 ATK",
        "color": (190, 200, 220), "color2": (225, 235, 255),
        "stackable": False, "max_stack": 1, "category": "weapon", "slot": "weapon",
        "effect": {"type": "equip", "atk": 10},
    },
    ItemType.SWORD_GOLD: {
        "name": "Kiếm Vàng", "desc": "+18 ATK",
        "color": (215, 180, 25), "color2": (255, 215, 55),
        "stackable": False, "max_stack": 1, "category": "weapon", "slot": "weapon",
        "effect": {"type": "equip", "atk": 18},
    },
    ItemType.ARMOR_LEATHER: {
        "name": "Áo Da", "desc": "+3 DEF",
        "color": (130, 90, 50), "color2": (175, 130, 80),
        "stackable": False, "max_stack": 1, "category": "armor", "slot": "body",
        "effect": {"type": "equip", "def": 3},
    },
    ItemType.ARMOR_IRON: {
        "name": "Áo Sắt", "desc": "+8 DEF",
        "color": (120, 125, 140), "color2": (165, 170, 185),
        "stackable": False, "max_stack": 1, "category": "armor", "slot": "body",
        "effect": {"type": "equip", "def": 8},
    },
    ItemType.ARMOR_GOLD: {
        "name": "Áo Vàng", "desc": "+15 DEF",
        "color": (195, 165, 15), "color2": (235, 205, 45),
        "stackable": False, "max_stack": 1, "category": "armor", "slot": "body",
        "effect": {"type": "equip", "def": 15},
    },
    ItemType.GEM_RED: {
        "name": "Đá Phép Đỏ", "desc": "+5 ATK khi đeo",
        "color": (210, 40, 70), "color2": (255, 80, 110),
        "stackable": False, "max_stack": 1, "category": "gem", "slot": "ring",
        "effect": {"type": "equip", "atk": 5},
    },
    ItemType.GEM_BLUE: {
        "name": "Đá Phép Xanh", "desc": "+5 DEF khi đeo",
        "color": (40, 90, 210), "color2": (70, 130, 255),
        "stackable": False, "max_stack": 1, "category": "gem", "slot": "accessory",
        "effect": {"type": "equip", "def": 5},
    },
    ItemType.GEM_GREEN: {
        "name": "Đá Phép Lục", "desc": "Hồi 2 HP/giây khi đeo",
        "color": (30, 190, 90), "color2": (70, 235, 130),
        "stackable": False, "max_stack": 1, "category": "gem", "slot": "accessory",
        "effect": {"type": "equip", "regen": 2},
    },
}


class Item:
    """Một vật phẩm trong game."""

    def __init__(self, item_type, quantity=1):
        self.item_type = item_type
        self.quantity  = quantity
        self._def      = ITEM_DEFS[item_type]

    # ── shortcuts ──────────────────────────────
    @property
    def name(self):      return self._def["name"]
    @property
    def desc(self):      return self._def["desc"]
    @property
    def color(self):     return self._def["color"]
    @property
    def color2(self):    return self._def["color2"]
    @property
    def stackable(self): return self._def["stackable"]
    @property
    def max_stack(self): return self._def["max_stack"]
    @property
    def category(self):  return self._def["category"]
    @property
    def effect(self):    return self._def["effect"]
    @property
    def slot(self):      return self._def.get("slot", None)

    def copy(self, qty=1):
        return Item(self.item_type, qty)

    def use(self, player):
        """Tiêu thụ / áp dụng hiệu ứng. Trả về True nếu bị consumed."""
        eff = self.effect
        if eff["type"] == "heal":
            player.hp = min(player.max_hp, player.hp + eff["value"])
            return True
        elif eff["type"] == "buff":
            player.apply_buff(eff["stat"], eff["value"], eff["duration"])
            return True
        return False
