"""
save_manager.py — Hệ thống lưu / tải game.
Lưu dữ liệu vào file JSON, hỗ trợ nhiều slot save.
"""

import json
import os
import time
from settings import ASSETS_DIR


# Thư mục lưu save files (cùng cấp với assets)
SAVE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saves")


class SaveManager:
    """Quản lý save / load game state."""

    @staticmethod
    def _ensure_save_dir():
        """Tạo thư mục saves nếu chưa có."""
        os.makedirs(SAVE_DIR, exist_ok=True)

    @staticmethod
    def save_game(game, slot=1):
        """
        Lưu game state vào file.

        Lưu:
        - Player: vị trí, stats, level, xp, hp
        - World: seed (để tái tạo terrain)
        - Fog: danh sách tiles đã khám phá
        - Thời gian chơi

        Returns: True nếu save thành công.
        """
        SaveManager._ensure_save_dir()

        try:
            player = game.player
            world = game.world
            fog = game.fog

            save_data = {
                "version": 1,
                "timestamp": time.time(),
                "timestamp_str": time.strftime("%Y-%m-%d %H:%M:%S"),

                # Player
                "player": {
                    "x": player.x,
                    "y": player.y,
                    "level": player.level,
                    "xp": player.xp,
                    "hp": player.hp,
                    "max_hp": player.max_hp,
                    "atk": player.atk,
                    "defense": player.defense,
                    "speed": player.speed,
                    "direction": player.direction,
                },

                # World
                "world": {
                    "seed": world.seed,
                    "modified_tiles": [[gx, gy, t_type] for (gx, gy), t_type in world.modified_tiles.items()],
                },

                # Fog — chuyển set of tuples thành list of lists
                "fog": {
                    "revealed": [[gx, gy] for gx, gy in fog.revealed],
                },
            }

            filepath = os.path.join(SAVE_DIR, f"save_slot_{slot}.json")
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False)

            return True

        except Exception as e:
            print(f"[SaveManager] Lỗi khi save: {e}")
            return False

    @staticmethod
    def load_game(game, slot=1):
        """
        Tải game state từ file.
        Tái tạo world từ seed, khôi phục player stats và fog.

        Returns: True nếu load thành công.
        """
        filepath = os.path.join(SAVE_DIR, f"save_slot_{slot}.json")

        if not os.path.isfile(filepath):
            print(f"[SaveManager] Không tìm thấy file save slot {slot}")
            return False

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                save_data = json.load(f)

            # Import ở đây để tránh circular imports
            from world import World
            from player import Player
            from camera import Camera
            from fog import FogOfWar
            from particles import ParticleSystem

            # Tái tạo world từ seed và modified_tiles
            world_data = save_data["world"]
            game.world = World(world_data["seed"])
            
            modified_list = world_data.get("modified_tiles", [])
            game.world.modified_tiles = {(item[0], item[1]): item[2] for item in modified_list}
            
            # Cập nhật lại các Tile đã bị modify nếu chúng đã sinh (trong trường hợp world.init sinh ra tiles quanh spawn)
            for (gx, gy), t_type in game.world.modified_tiles.items():
                if (gx, gy) in game.world.tiles:
                    # Import Tile locally to avoid circular
                    from tile import Tile
                    game.world.tiles[(gx, gy)] = Tile(t_type, gx, gy)

            # Tái tạo player
            p_data = save_data["player"]
            game.player = Player(p_data["x"], p_data["y"])
            game.player.level = p_data["level"]
            game.player.xp = p_data["xp"]
            game.player.hp = p_data["hp"]
            game.player.max_hp = p_data["max_hp"]
            game.player.atk = p_data["atk"]
            game.player.defense = p_data["defense"]
            game.player.speed = p_data["speed"]
            game.player.direction = p_data["direction"]
            game.player.world_ref = game.world # Reference cho UI/Minimap

            # Camera
            game.camera = Camera()
            game.camera.follow(game.player.x, game.player.y)
            game.camera.x = game.camera.target_x
            game.camera.y = game.camera.target_y

            # Fog — khôi phục revealed tiles
            game.fog = FogOfWar()
            fog_data = save_data.get("fog", {})
            revealed_list = fog_data.get("revealed", [])
            game.fog.revealed = set(tuple(pos) for pos in revealed_list)

            # Reset particles & monsters
            game.particles = ParticleSystem()
            game.monsters = []
            game.monster_spawn_timer = 0

            # Đảm bảo chunks xung quanh player đã sinh
            game.world.ensure_chunks_around(game.player.x, game.player.y)

            game.state = game.STATE_PLAYING
            return True

        except Exception as e:
            print(f"[SaveManager] Lỗi khi load: {e}")
            return False

    @staticmethod
    def has_save(slot=1):
        """Kiểm tra có file save ở slot này không."""
        filepath = os.path.join(SAVE_DIR, f"save_slot_{slot}.json")
        return os.path.isfile(filepath)

    @staticmethod
    def get_save_info(slot=1):
        """Lấy thông tin save (level, thời gian...) mà không load game."""
        filepath = os.path.join(SAVE_DIR, f"save_slot_{slot}.json")
        if not os.path.isfile(filepath):
            return None
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
            return {
                "slot": slot,
                "timestamp_str": data.get("timestamp_str", "Unknown"),
                "level": data.get("player", {}).get("level", 1),
                "hp": data.get("player", {}).get("hp", 0),
                "max_hp": data.get("player", {}).get("max_hp", 0),
            }
        except Exception:
            return None

    @staticmethod
    def delete_save(slot=1):
        """Xóa file save."""
        filepath = os.path.join(SAVE_DIR, f"save_slot_{slot}.json")
        if os.path.isfile(filepath):
            os.remove(filepath)
            return True
        return False
