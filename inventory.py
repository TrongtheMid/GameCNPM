"""
inventory.py — Hệ thống kho đồ của nhân vật.
27 ô chứa đồ + 4 ô trang bị + 5 hotbar.
"""

from items import Item, ItemType

INVENTORY_ROWS = 3
INVENTORY_COLS = 9
INVENTORY_SIZE = INVENTORY_ROWS * INVENTORY_COLS   # 27
HOTBAR_SIZE    = 5
EQUIPMENT_SLOTS = ["weapon", "body", "ring", "accessory"]

EQUIP_LABELS = {
    "weapon":    "KIẾM",
    "body":      "GIÁP",
    "ring":      "NHẪN",
    "accessory": "PHỤ KIỆN",
}


class Inventory:
    """Kho đồ nhân vật."""

    def __init__(self):
        self.slots     = [None] * INVENTORY_SIZE          # main grid
        self.equipment = {s: None for s in EQUIPMENT_SLOTS}
        self.hotbar_size       = HOTBAR_SIZE
        self.selected_hotbar   = 0   # 0-4

    # ── properties ──────────────────────────────────────────
    @property
    def hotbar(self):
        return self.slots[:self.hotbar_size]

    # ── adding / removing ───────────────────────────────────
    def add_item(self, item):
        """Thêm item vào kho. Trả về True nếu thành công."""
        if item.stackable:
            for slot in self.slots:
                if slot and slot.item_type == item.item_type and slot.quantity < slot.max_stack:
                    add = min(item.quantity, slot.max_stack - slot.quantity)
                    slot.quantity += add
                    item.quantity -= add
                    if item.quantity <= 0:
                        return True
        for i in range(INVENTORY_SIZE):
            if self.slots[i] is None:
                self.slots[i] = item
                return True
        return False   # kho đầy

    def remove_slot(self, idx):
        item = self.slots[idx]
        self.slots[idx] = None
        return item

    # ── using ───────────────────────────────────────────────
    def use_hotbar(self, idx, player):
        """Dùng item trong hotbar. Trả về thông báo hoặc None."""
        if not (0 <= idx < self.hotbar_size):
            return None
        item = self.slots[idx]
        if item is None:
            return None

        if item.category == "consumable":
            if item.use(player):
                item.quantity -= 1
                if item.quantity <= 0:
                    self.slots[idx] = None
                return f"Dùng {item.name}!"

        elif item.slot:
            return self._equip_from(idx, player)

        return None

    def _equip_from(self, slot_idx, player):
        """Trang bị item từ inventory vào equipment slot."""
        item = self.slots[slot_idx]
        if item is None or not item.slot:
            return None

        eq = item.slot
        old = self.equipment[eq]

        # tháo cũ
        if old:
            player.unequip_item(old)
            self.slots[slot_idx] = old
        else:
            self.slots[slot_idx] = None

        self.equipment[eq] = item
        player.equip_item(item)
        return f"Trang bị {item.name}!"

    def unequip_slot(self, eq_slot, player):
        """Tháo trang bị về kho."""
        item = self.equipment.get(eq_slot)
        if not item:
            return None
        if self.add_item(item):
            self.equipment[eq_slot] = None
            player.unequip_item(item)
            return f"Tháo {item.name}!"
        return "Kho đồ đầy!"

    # ── drag & drop helpers ──────────────────────────────────
    def swap_slots(self, i, j):
        self.slots[i], self.slots[j] = self.slots[j], self.slots[i]

    # ── stat bonus from equipment ────────────────────────────
    def equipment_bonus(self):
        atk = def_ = regen = 0
        for item in self.equipment.values():
            if item:
                e = item.effect
                if e.get("type") == "equip":
                    atk   += e.get("atk",   0)
                    def_  += e.get("def",   0)
                    regen += e.get("regen", 0)
        return {"atk": atk, "def": def_, "regen": regen}
