import pygame
import sys
import random
import math
import json
import os
import string

# Инициализация Pygame
pygame.init()

# ==========================================
# ДИСПЛЕЙ И НАСТРОЙКИ
# ==========================================
RESOLUTIONS = {
    "1920x1080 (16:9 Full HD)": (1920, 1080),
    "2560x1080 (21:9 UltraWide)": (2560, 1080)
}
RES_LIST = list(RESOLUTIONS.keys())


def get_settings_path():
    if os.name == 'nt':
        appdata = os.getenv('APPDATA') or os.path.expanduser('~')
        game_folder = os.path.join(appdata, 'DVDSurvivors')
    else:
        game_folder = os.path.join(os.path.expanduser('~'), '.dvdsurvivors')
    if not os.path.exists(game_folder): os.makedirs(game_folder)
    return game_folder


GAME_FOLDER = get_settings_path()
SETTINGS_FILE = os.path.join(GAME_FOLDER, 'settings.json')
STATS_FILE = os.path.join(GAME_FOLDER, 'stats.json')

# Базовая структура настроек
game_settings = {
    "fullscreen": False,
    "resolution": "1920x1080 (16:9 Full HD)",
    "chaos_level": 50,
    "players_count": 1,
    "p1_color_idx": 0,
    "meta_coins": 0,
    "auto_level_up": False,
    "upgrades": {
        "DAMAGE": 0,
        "HEALTH": 0,
        "RECHARGE": 0,
        "AUTOSAVE": 0,
        "WIDESCREEN": 0,
        "REFRESH": 0,
        "DUPLICATE": 0,
        "CURSOR": 0,
        "CACHE": 0,
        "SELECTION": 0
    }
}

game_stats = {
    "total_games": 0,
    "total_coins_collected": 0,
    "highest_score": 0,
    "killed_DISKETTE": 0,
    "killed_txt": 0,
    "killed_wav": 0,
    "killed_GLITCH": 0
}


def load_data():
    global game_settings, game_stats
    if os.path.exists(SETTINGS_FILE):
        try:
            with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                if "upgrades" in loaded:
                    for k in game_settings["upgrades"]:
                        if k in loaded["upgrades"]:
                            game_settings["upgrades"][k] = loaded["upgrades"][k]
                for key in game_settings:
                    if key != "upgrades" and key in loaded:
                        game_settings[key] = loaded[key]
        except:
            pass
    if os.path.exists(STATS_FILE):
        try:
            with open(STATS_FILE, 'r', encoding='utf-8') as f:
                loaded = json.load(f)
                for key in game_stats:
                    if key in loaded: game_stats[key] = loaded[key]
        except:
            pass


def save_data():
    with open(SETTINGS_FILE, 'w', encoding='utf-8') as f: json.dump(game_settings, f, indent=4, ensure_ascii=False)
    with open(STATS_FILE, 'w', encoding='utf-8') as f: json.dump(game_stats, f, indent=4, ensure_ascii=False)


load_data()
screen = None


def apply_video_settings():
    global screen
    w, h = RESOLUTIONS[game_settings["resolution"]]
    flags = pygame.DOUBLEBUF
    if game_settings["fullscreen"]: flags |= pygame.FULLSCREEN
    screen = pygame.display.set_mode((w, h), flags)


apply_video_settings()
pygame.display.set_caption("DVD Survivors")
clock = pygame.time.Clock()

# Шрифты
fonts = {
    "SMALL": pygame.font.SysFont("Courier New", 16, bold=True),
    "UI": pygame.font.SysFont("Courier New", 20, bold=True),
    "MENU": pygame.font.SysFont("Courier New", 24, bold=True),
    "LOGO": pygame.font.SysFont("Impact", 44),
    "BIG": pygame.font.SysFont("Impact", 76)
}

COLOR_LIST = [("Циан", [0, 255, 255]), ("Желтый", [255, 255, 0]), ("Пурпур", [255, 0, 255]), ("Зеленый", [0, 255, 0]),
              ("Белый", [255, 255, 255])]
COLOR_BG = (0, 128, 128)
COLOR_WINDOW = (192, 192, 192)
COLOR_TEXT = (0, 0, 0)
COLOR_WHITE = (255, 255, 255)
COLOR_DARK_GRAY = (128, 128, 128)
COLOR_BLUE_TITLE = (0, 0, 128)
COLOR_FOCUS = (0, 0, 230)

current_state = "MENU"
show_exit_popup = False
popup_focused_yes = True
popup_type = "EXIT_GAME"

WEAPON_LORE = {
    "EXPLORER": {"name": "Internet Explorer", "desc": "Стреляет медленными пакетами данных по осям X/Y.",
                 "stat_desc": "Урон и скорость сетевых пакетов."},
    "KASPERSKY": {"name": "Kaspersky Аура", "desc": "Создает вокруг DVD защитный экран сканирования.",
                  "stat_desc": "Наносит непрерывный урон в радиусе."},
    "WINRAR": {"name": "WinRAR Архиватор", "desc": "Распаковка тяжелых архивов по площади.",
               "stat_desc": "Радиус взрывного сжатия данных."},
    "CLEANER": {"name": "CCleaner Утилита", "desc": "Выметает мусорные файлы по диагоналям y=x и y=-x.",
                "stat_desc": "Количество чистящих лучей клинера."}
}

# Структура для сохранения итогов забега
session_summary_data = {
    "is_victory": False,
    "time_survived": "00:00",
    "score": 0,
    "coins_base": 0,
    "coins_reward": 0,
    "killed_total": 0,
    "killed_types": {"DISKETTE": 0, "txt": 0, "wav": 0, "GLITCH": 0},
    "weapon_damage": {"EXPLORER": 0.0, "KASPERSKY": 0.0, "WINRAR": 0.0, "CLEANER": 0.0}
}

BUFF_LORE = {
    "BUFF_DAMAGE": {"name": "Разгон Ядра", "desc": "Увеличивает весь исходящий урон софта.",
                    "stat_desc": "Бонус к атаке: +20% за уровень"},
    "BUFF_HEALTH": {"name": "Файл Подкачки", "desc": "Расширяет максимальный объем ОЗУ/ХП.",
                    "stat_desc": "Макс. здоровье: +25 ед. структуры"},
    "BUFF_RECHARGE": {"name": "Охлаждение кулера", "desc": "Снижает задержку работы оружия.",
                      "stat_desc": "Скорость обработки циклов: +10%"}
}

META_LORE = {
    "DAMAGE": {"name": "Разгон Ядра", "desc": "+20% Общий урон программ."},
    "HEALTH": {"name": "Файл Подкачки", "desc": "+25 Макс. структурной ОЗУ (HP)."},
    "RECHARGE": {"name": "Охлаждение кулера", "desc": "+10% Скорость перезапуска циклов."},
    "AUTOSAVE": {"name": "Автосохранение", "desc": "Фоновое восстановление +0.2 HP/сек."},
    "WIDESCREEN": {"name": "Широкий Формат", "desc": "+15% Область действия (радиус атак)."},
    "REFRESH": {"name": "Частота Обновления", "desc": "+20% Скорость полёта снарядов."},
    "DUPLICATE": {"name": "Дублирование процессов", "desc": "+1 снаряд к атакам Internet Explorer."},
    "CURSOR": {"name": "Скорость Курсора", "desc": "+10% Скорость движения DVD-лого."},
    "CACHE": {"name": "Объём L3-кэша", "desc": "+15% Больше опыта (EXP) из файлов."},
    "SELECTION": {"name": "Область Выделения", "desc": "+40 ед. К радиусу сбора (Магнит)."}
}

ENEMY_LORE = {
    "DISKETTE": {"name": "Floppy Disk (3.5\")", "desc": "Устаревший носитель. Медленный, но крепкий.",
                 "danger": "Низкая"},
    "txt": {"name": "Readme.txt Файл", "desc": "Текстовый спам-файл. Быстро забивает кэш памяти.", "danger": "Средняя"},
    "wav": {"name": "Sound Wave (.wav)", "desc": "Шумовой поток. Двигается волнообразно.", "danger": "Средняя"},
    "GLITCH": {"name": "Glitch Помеха", "desc": "Розово-зеленый мерцающий куб помехи с артефактами.",
               "danger": "Высокая"}
}

ALL_WEAPONS = list(WEAPON_LORE.keys())
ALL_BUFFS = list(BUFF_LORE.keys())
ALL_ENEMIES = list(ENEMY_LORE.keys())


def draw_item_icon(surface, name, rect):
    pygame.draw.rect(surface, (0, 0, 0), rect, 2)
    cx, cy = rect.center
    if name == "EXPLORER" or name == "REFRESH" or name == "DUPLICATE":
        pygame.draw.circle(surface, (0, 100, 230), (cx, cy), 12, 3)
        pygame.draw.ellipse(surface, (230, 180, 0), (cx - 14, cy - 6, 28, 12), 2)
    elif name == "KASPERSKY" or name == "DAMAGE" or name == "BUFF_DAMAGE":
        pygame.draw.circle(surface, (0, 200, 0), (cx, cy), 12, 2)
        pygame.draw.polygon(surface, (0, 180, 0), [(cx, cy - 8), (cx + 8, cy + 4), (cx - 8, cy + 4)])
    elif name == "WINRAR" or name == "WIDESCREEN":
        for i in range(3): pygame.draw.rect(surface, (139, 69, 19) if i % 2 == 0 else (0, 100, 0),
                                            (cx - 12, cy - 12 + i * 8, 24, 6))
        pygame.draw.rect(surface, (200, 200, 0), (cx - 4, cy - 14, 8, 4))
    elif name == "CLEANER":
        pygame.draw.line(surface, (200, 0, 0), (cx - 10, cy - 10), (cx + 2, cy + 2), 4)
        pygame.draw.polygon(surface, (150, 150, 150), [(cx + 2, cy + 2), (cx + 12, cy - 2), (cx - 2, cy + 12)])
    elif name == "BUFF_HEALTH" or name == "HEALTH" or name == "AUTOSAVE":
        pygame.draw.rect(surface, (0, 180, 0), (cx - 12, cy - 4, 24, 8))
        pygame.draw.rect(surface, (0, 180, 0), (cx - 4, cy - 12, 8, 24))
    elif name == "BUFF_RECHARGE" or name == "RECHARGE":
        pygame.draw.circle(surface, (0, 120, 255), (cx, cy), 10, 2)
        pygame.draw.line(surface, (0, 120, 255), (cx, cy), (cx + 6, cy - 4), 2)
    elif name == "CURSOR":
        pygame.draw.polygon(surface, COLOR_WHITE,
                            [(cx - 8, cy - 10), (cx + 8, cy + 2), (cx + 2, cy + 4), (cx + 6, cy + 12),
                             (cx + 2, cy + 14), (cx - 2, cy + 6), (cx - 8, cy + 10)])
    elif name == "CACHE":
        pygame.draw.rect(surface, (40, 40, 40), (cx - 14, cy - 10, 28, 20))
        for i in range(4): pygame.draw.line(surface, (210, 180, 0), (cx - 10 + i * 6, cy - 10),
                                            (cx - 10 + i * 6, cy - 6), 2)
    elif name == "SELECTION":
        pygame.draw.rect(surface, (0, 100, 255), (cx - 12, cy - 12, 24, 24), 1)


def draw_enemy_preview(surface, etype, rect, frame=0):
    if etype == "DISKETTE":
        pygame.draw.rect(surface, (20, 50, 160), rect)
        pygame.draw.rect(surface, COLOR_WHITE, (rect.x + 8, rect.y + 4, rect.width - 16, 14))
        pygame.draw.rect(surface, (140, 140, 140), (rect.x + 12, rect.y + 26, rect.width - 24, 16))
    elif etype == "txt":
        pygame.draw.rect(surface, COLOR_WHITE, rect)
        pygame.draw.rect(surface, (50, 50, 50), rect, 2)
        for i in range(3):
            pygame.draw.line(surface, (80, 80, 80), (rect.x + 8, rect.y + 12 + i * 10),
                             (rect.x + rect.width - 8, rect.y + 12 + i * 10), 2)
    elif etype == "wav":
        pygame.draw.rect(surface, (220, 220, 220), rect)
        pygame.draw.rect(surface, (0, 0, 130), rect, 2)
        for i in range(4):
            h = int(12 + math.sin(frame * 0.2 + i) * 8)
            pygame.draw.rect(surface, (200, 16, 16), (rect.x + 8 + i * 9, rect.centery - h // 2, 5, h))
    elif etype == "GLITCH":
        c = (255, 0, 128) if frame % 10 < 5 else (0, 255, 64)
        pygame.draw.rect(surface, c, rect)
        for _ in range(3):
            pygame.draw.rect(surface, COLOR_TEXT,
                             (rect.x + random.randint(2, 30), rect.y + random.randint(2, 30), 12, 6))


# ==========================================
# ИНТЕРФЕЙСНЫЕ КОМПОНЕНТЫ
# ==========================================
class Button:
    def __init__(self, x_ratio, y_ratio, w, h, text, callback):
        self.x_ratio, self.y_ratio, self.w, self.h = x_ratio, y_ratio, w, h
        self.text, self.callback = text, callback
        self.rect = pygame.Rect(0, 0, w, h)

    def draw(self, surface, is_focused):
        self.rect.center = (int(surface.get_width() * self.x_ratio), int(surface.get_height() * self.y_ratio))
        pygame.draw.rect(surface, COLOR_WINDOW, self.rect)
        pygame.draw.rect(surface, COLOR_FOCUS if is_focused else COLOR_DARK_GRAY, self.rect, 3 if is_focused else 1)
        ts = fonts["MENU"].render(self.text, True, COLOR_TEXT)
        surface.blit(ts, ts.get_rect(center=self.rect.center))

    def click(self):
        if self.callback: self.callback()


class Selector(Button):
    def __init__(self, x_ratio, y_ratio, w, h, text, key_type):
        super().__init__(x_ratio, y_ratio, w, h, text, None)
        self.key_type = key_type

    def get_val(self):
        if self.key_type == "RES": return game_settings["resolution"]
        if self.key_type == "MODE": return "Полный экран" if game_settings["fullscreen"] else "В окне"
        if self.key_type == "COLOR": return COLOR_LIST[game_settings["p1_color_idx"]][0]
        if self.key_type == "CHAOS": return f"{game_settings['chaos_level']} / 100"
        if self.key_type == "AUTOAI": return "ВКЛЮЧЕН" if game_settings["auto_level_up"] else "ВЫКЛЮЧЕН"
        return ""

    def change(self, direction):
        if self.key_type == "RES":
            idx = (RES_LIST.index(game_settings["resolution"]) + direction) % len(RES_LIST)
            game_settings["resolution"] = RES_LIST[idx]
            apply_video_settings()
        elif self.key_type == "MODE":
            game_settings["fullscreen"] = not game_settings["fullscreen"]
            apply_video_settings()
        elif self.key_type == "COLOR":
            game_settings["p1_color_idx"] = (game_settings["p1_color_idx"] + direction) % len(COLOR_LIST)
        elif self.key_type == "CHAOS":
            game_settings["chaos_level"] = max(1, min(100, game_settings["chaos_level"] + direction * 5))
        elif self.key_type == "AUTOAI":
            game_settings["auto_level_up"] = not game_settings["auto_level_up"]
        save_data()

    def draw(self, surface, is_focused):
        self.rect.center = (int(surface.get_width() * self.x_ratio), int(surface.get_height() * self.y_ratio))
        pygame.draw.rect(surface, COLOR_WINDOW, self.rect)
        pygame.draw.rect(surface, COLOR_FOCUS if is_focused else COLOR_DARK_GRAY, self.rect, 3 if is_focused else 1)
        full_txt = f"{self.text}: < {self.get_val()} >"
        ts = fonts["MENU"].render(full_txt, True, COLOR_TEXT)
        surface.blit(ts, ts.get_rect(center=self.rect.center))

    def click(self):
        self.change(1)


class MetaUpgradeRow:
    def __init__(self, key, rect, callback):
        self.key = key
        self.rect = rect
        self.callback = callback

    def draw(self, surface, is_focused):
        pygame.draw.rect(surface, (230, 230, 230) if is_focused else COLOR_WHITE, self.rect)
        pygame.draw.rect(surface, COLOR_FOCUS if is_focused else COLOR_DARK_GRAY, self.rect, 2 if is_focused else 1)

        draw_item_icon(surface, self.key, pygame.Rect(self.rect.x + 10, self.rect.y + 5, 40, 40))

        name_t = fonts["SMALL"].render(META_LORE[self.key]["name"], True, COLOR_TEXT)
        desc_t = fonts["SMALL"].render(META_LORE[self.key]["desc"], True, (100, 100, 100))
        surface.blit(name_t, (self.rect.x + 60, self.rect.y + 4))
        surface.blit(desc_t, (self.rect.x + 60, self.rect.y + 24))

        lvl = game_settings["upgrades"].get(self.key, 0)
        for i in range(5):
            bx = self.rect.x + 440 + i * 16
            by = self.rect.y + 16
            pygame.draw.rect(surface, (0, 180, 0) if i < lvl else (200, 200, 200), (bx, by, 12, 16))
            pygame.draw.rect(surface, COLOR_TEXT, (bx, by, 12, 16), 1)

        # --- НАЧАЛО НОВОЙ ЛОГИКИ ИНФЛЯЦИИ ---
        # Считаем суммарное количество купленных уровней по всем категориям
        total_bought = sum(game_settings["upgrades"].values())

        # Базовая цена текущего уровня для конкретного апгрейда
        base_cost = (lvl + 1) * 15

        # Глобальный множитель инфляции (например, +5% за каждую покупку в магазине)
        global_inflation_rate = 1.05

        # Итоговая цена с учетом инфляции
        cost = int(base_cost * (global_inflation_rate ** total_bought))
        # -------------------------------------

        if lvl < 5:
            cost_t = fonts["SMALL"].render(f"Цена: {cost}", True,
                                           (180, 120, 0) if game_settings["meta_coins"] >= cost else (200, 0, 0))
        else:
            cost_t = fonts["SMALL"].render("MAX", True, COLOR_BLUE_TITLE)
        surface.blit(cost_t, (self.rect.x + 550, self.rect.y + 14))

    def click(self):
        if self.callback: self.callback(self.key)


class MenuController:
    def __init__(self):
        self.menus = {}
        self.active_idx = 0

    def register(self, state, items):
        self.menus[state] = items

    def get_active(self):
        return self.menus.get(current_state, [])

    def handle_input(self, key):
        global show_exit_popup, popup_focused_yes, current_state
        if show_exit_popup:
            if key in [pygame.K_a, pygame.K_d, pygame.K_LEFT, pygame.K_RIGHT]:
                popup_focused_yes = not popup_focused_yes
            elif key in [pygame.K_RETURN, pygame.K_SPACE]:
                if popup_focused_yes:
                    if popup_type == "EXIT_GAME":
                        pygame.quit();
                        sys.exit()
                    elif popup_type == "EXIT_TO_MENU":
                        show_exit_popup = False
                        sim_manager.pause_active = False
                        current_state = "MENU"
                        self.active_idx = 0
                else:
                    show_exit_popup = False
            return

        if current_state == "SIMULATION" and sim_manager.pause_active:
            if key in [pygame.K_s, pygame.K_DOWN]:
                sim_manager.pause_btn_idx = (sim_manager.pause_btn_idx + 1) % 2
            elif key in [pygame.K_w, pygame.K_UP]:
                sim_manager.pause_btn_idx = (sim_manager.pause_btn_idx - 1) % 2
            elif key in [pygame.K_RETURN, pygame.K_SPACE]:
                if sim_manager.pause_btn_idx == 0:
                    sim_manager.pause_active = False
                else:
                    ask_exit_to_menu()
            return

        items = self.get_active()
        if not items: return
        if key in [pygame.K_s, pygame.K_DOWN]:
            self.active_idx = (self.active_idx + 1) % len(items)
        elif key in [pygame.K_w, pygame.K_UP]:
            self.active_idx = (self.active_idx - 1) % len(items)
        elif key in [pygame.K_a, pygame.K_LEFT] and hasattr(items[self.active_idx], "change"):
            items[self.active_idx].change(-1)
        elif key in [pygame.K_d, pygame.K_RIGHT] and hasattr(items[self.active_idx], "change"):
            items[self.active_idx].change(1)
        elif key in [pygame.K_RETURN, pygame.K_SPACE]:
            items[self.active_idx].click()

    def update_hover(self, mouse_pos):
        if show_exit_popup: return
        if current_state == "SIMULATION" and sim_manager.pause_active:
            for i, r in enumerate(sim_manager.pause_btn_rects):
                if r.collidepoint(mouse_pos): sim_manager.pause_btn_idx = i
            return
        for i, item in enumerate(self.get_active()):
            if item.rect.collidepoint(mouse_pos): self.active_idx = i


controller = MenuController()


# ==========================================
# ИГРОВЫЕ СНАРЯДЫ
# ==========================================
class ExplorerProjectile:
    def __init__(self, x, y, dx, dy, damage, speed_bonus):
        self.rect = pygame.Rect(x - 6, y - 6, 12, 12)
        self.dx = dx
        self.dy = dy
        self.speed = 7 * speed_bonus
        self.damage = damage

    def update(self):
        self.rect.x += self.dx * self.speed
        self.rect.y += self.dy * self.speed

    def draw(self, surface):
        pygame.draw.circle(surface, (0, 150, 255), self.rect.center, 6)
        pygame.draw.circle(surface, COLOR_WHITE, self.rect.center, 2)


# ==========================================
# ИГРОВЫЕ ПЕРСОНАЖИ И ВРАГИ
# ==========================================
class PlayerLogo:
    def __init__(self, is_p2=False):
        self.is_p2 = is_p2
        self.color = [255, 255, 0] if is_p2 else COLOR_LIST[game_settings["p1_color_idx"]][1]
        self.surf = fonts["LOGO"].render("DVD", True, self.color)
        self.rect = self.surf.get_rect(
            center=(screen.get_width() // (3 if not is_p2 else 1.5), screen.get_height() // 2))

        meta = game_settings["upgrades"]
        speed_modifier = 1.0 + (meta.get("CURSOR", 0) * 0.10)
        self.vx = 5 * speed_modifier
        self.vy = 5 * speed_modifier

        self.max_hp = 100 + (meta["HEALTH"] * 25)
        self.hp = self.max_hp

        self.weapons = ["EXPLORER"] if not is_p2 else ["WINRAR"]
        self.passive_buffs = {b: 0 for b in ALL_BUFFS}
        self.weapon_levels = {w: 0 for w in ALL_WEAPONS}
        self.weapon_levels[self.weapons[0]] = 1
        self.exp, self.level, self.exp_needed = 0, 1, 100

        self.explorer_timer = 0
        self.winrar_timer = 0
        self.cleaner_timer = 0
        self.autosave_counter = 0

        # Атрибуты для ульты Matrix Rain
        self.matrix_duration = 0
        self.matrix_rain_drops = []

    def update(self):
        self.rect.x += int(self.vx)
        self.rect.y += int(self.vy)
        sw, sh = screen.get_width(), screen.get_height()

        hit_wall = False
        if self.rect.left <= 0:
            self.rect.left = 0
            self.vx = abs(self.vx)
            hit_wall = True
        elif self.rect.right >= sw:
            self.rect.right = sw
            self.vx = -abs(self.vx)
            hit_wall = True

        if self.rect.top <= 0:
            self.rect.top = 0
            self.vy = abs(self.vy)
            hit_wall = True
        elif self.rect.bottom >= sh:
            self.rect.bottom = sh
            self.vy = -abs(self.vy)
            hit_wall = True

        if hit_wall:
            self.color = [random.randint(60, 255), random.randint(60, 255), random.randint(60, 255)]
            self.surf = fonts["LOGO"].render("DVD", True, self.color)

        lvl_autosave = game_settings["upgrades"].get("AUTOSAVE", 0)
        if lvl_autosave > 0 and self.hp < self.max_hp:
            self.autosave_counter += 1
            if self.autosave_counter >= 60:
                self.autosave_counter = 0
                self.hp = min(self.max_hp, self.hp + (lvl_autosave * 0.2))

    def draw(self, surface):
        surface.blit(self.surf, self.rect)
        pygame.draw.rect(surface, (255, 0, 0), (self.rect.x, self.rect.y - 15, self.rect.width, 6))
        pygame.draw.rect(surface, (0, 255, 0),
                         (self.rect.x, self.rect.y - 15, int(self.rect.width * (max(0, self.hp) / self.max_hp)), 6))


class EnemyFile:
    def __init__(self, elapsed_minutes):
        self.type = random.choice(ALL_ENEMIES)
        sw, sh = screen.get_width(), screen.get_height()
        self.rect = pygame.Rect(random.choice([-40, sw + 40]), random.randint(0, sh), 48, 48)

        # Вычисление множителей в зависимости от Хаоса и Времени сессии
        chaos_mod = game_settings["chaos_level"] / 50.0

        # Прогрессия от времени: Каждая минута дает +25% к хп и +20% к урону врагов
        time_hp_multiplier = 1.0 + (elapsed_minutes * 0.25)
        time_dmg_multiplier = 1.0 + (elapsed_minutes * 0.20)

        # В последнюю минуту (9+ мин) включается критический перегруз системы
        if elapsed_minutes >= 9.0:
            time_hp_multiplier *= 2.0
            time_dmg_multiplier *= 1.8

        # Установка динамических характеристик
        base_hp = (15 + random.randint(0, 10) if self.type != "GLITCH" else 30)
        self.hp = int(base_hp * chaos_mod * time_hp_multiplier)

        base_damage = 3 if self.type != "GLITCH" else 6
        self.damage = int(base_damage * (chaos_mod * 0.8) * time_dmg_multiplier)

        self.speed = (random.uniform(1.6, 2.4) if self.type != "txt" else 3.2) * (0.8 + (chaos_mod * 0.2))
        self.frame = 0
        self.wave_offset = random.uniform(0, 10)

    def update(self, targets):
        if not targets: return
        closest = min(targets,
                      key=lambda p: math.hypot(p.rect.centerx - self.rect.centerx, p.rect.centery - self.rect.centery))
        dx, dy = closest.rect.centerx - self.rect.centerx, closest.rect.centery - self.rect.centery
        dist = math.hypot(dx, dy)

        if dist > 0:
            base_x = (dx / dist) * self.speed
            base_y = (dy / dist) * self.speed

            if self.type == "wav":
                perp_x = -base_y * math.sin(self.frame * 0.15 + self.wave_offset) * 1.5
                perp_y = base_x * math.sin(self.frame * 0.15 + self.wave_offset) * 1.5
                self.rect.x += int(base_x + perp_x)
                self.rect.y += int(base_y + perp_y)
            else:
                self.rect.x += int(base_x)
                self.rect.y += int(base_y)

        self.frame += 1

    def draw(self, surface):
        draw_enemy_preview(surface, self.type, self.rect, self.frame)


class DropItem:
    def __init__(self, x, y, item_type="EXP"):
        self.rect = pygame.Rect(x, y, 14, 14)
        self.type = item_type

    def draw(self, surface):
        if self.type == "EXP":
            pygame.draw.circle(surface, (0, 0, 255), self.rect.center, 6)
        elif self.type == "COIN":
            pygame.draw.circle(surface, (255, 215, 0), self.rect.center, 7)
        elif self.type == "HEAL":  # Аптечка
            pygame.draw.rect(surface, (255, 255, 255), (self.rect.x - 2, self.rect.y - 2, 18, 18))
            pygame.draw.rect(surface, (255, 0, 0), (self.rect.x + 2, self.rect.y - 2, 10, 18))
            pygame.draw.rect(surface, (255, 0, 0), (self.rect.x - 2, self.rect.y + 2, 18, 10))
        elif self.type == "MATRIX":  # Зелёный шарик Матрицы
            pygame.draw.circle(surface, (0, 255, 0), self.rect.center, 9)
            pygame.draw.circle(surface, (0, 100, 0), self.rect.center, 5)
            # Мерцающие символы вокруг
            chars = string.ascii_letters + string.digits
            for i in range(3):
                c = random.choice(chars)
                c_surf = fonts["SMALL"].render(c, True, (0, 255, 0))
                surface.blit(c_surf, (self.rect.x + random.randint(-12, 12), self.rect.y + random.randint(-12, 12)))


class WeaponEffect:
    def __init__(self, effect_type, x, y, duration, max_size=0, extra_rects=None):
        self.type = effect_type
        self.x = x
        self.y = y
        self.duration = duration
        self.max_duration = duration
        self.max_size = max_size
        self.extra_rects = extra_rects or []


# ==========================================
# МЕНЕДЖЕР СИМУЛЯЦИИ
# ==========================================
class SimulationManager:
    def __init__(self):
        self.players = [PlayerLogo(False)]
        if game_settings["players_count"] == 2: self.players.append(PlayerLogo(True))
        self.enemies, self.drops = [], []
        self.projectiles = []
        self.effects = []
        self.spawn_timer, self.score, self.coins_collected = 0, 0, 0
        self.levelup_active = False
        self.levelup_player = None
        self.choices, self.choice_rects = [], []
        self.frame_count = 0

        self.time_total_frames = 10 * 60 * 60  # 10 минут
        self.time_left_frames = self.time_total_frames
        self.pause_active = False
        self.pause_btn_idx = 0
        self.pause_btn_rects = []

        # Таймеры спавна специальных предметов
        self.matrix_spawn_timer = 0
        self.heal_spawn_timer = 0

        # Статистика конкретно этой сессии
        self.session_killed_types = {"DISKETTE": 0, "txt": 0, "wav": 0, "GLITCH": 0}
        self.session_weapon_damage = {"EXPLORER": 0.0, "KASPERSKY": 0.0, "WINRAR": 0.0, "CLEANER": 0.0}

    def trigger_levelup(self, player):
        pool = [("WEAPON", w) for w in ALL_WEAPONS] + [("BUFF", b) for b in ALL_BUFFS]
        random.shuffle(pool)
        self.choices = pool[:3]

        if game_settings["auto_level_up"]:
            idx = random.randint(0, len(self.choices) - 1)
            ctype, name = self.choices[idx]
            if ctype == "WEAPON":
                if player.weapon_levels[name] == 0: player.weapons.append(name)
                player.weapon_levels[name] += 1
            else:
                player.passive_buffs[name] = player.passive_buffs.get(name, 0) + 1
            return

        self.levelup_active = True
        self.levelup_player = player
        sw, sh = screen.get_width(), screen.get_height()
        card_w, card_h = 440, 520
        start_x = (sw - (3 * card_w + 2 * 30)) // 2
        self.choice_rects = [pygame.Rect(start_x + i * (card_w + 30), sh // 2 - card_h // 2 - 30, card_w, card_h) for i
                             in range(len(self.choices))]

    def select_choice(self, index):
        p = self.levelup_player
        ctype, name = self.choices[index]
        if ctype == "WEAPON":
            if p.weapon_levels[name] == 0: p.weapons.append(name)
            p.weapon_levels[name] += 1
        else:
            p.passive_buffs[name] = p.passive_buffs.get(name, 0) + 1
        self.levelup_active = False

    def finalize_session_stats(self, is_victory):
        """ Сохраняет результаты сессии для экрана итогов """
        global current_state, session_summary_data

        frames_survived = self.time_total_frames - self.time_left_frames
        sec_survived = frames_survived // 60
        m, s = sec_survived // 60, sec_survived % 60

        reward = int(self.coins_collected * (1 + game_settings["chaos_level"] / 100.0))
        if is_victory: reward += 100  # Бонус за полную победу

        # Запись глобальных данных мета-прогрессии
        game_stats["total_games"] += 1
        game_settings["meta_coins"] += reward
        game_stats["total_coins_collected"] += reward
        if self.score > game_stats["highest_score"]: game_stats["highest_score"] = self.score
        save_data()

        # Формирование пакета данных для экрана итогов
        session_summary_data["is_victory"] = is_victory
        session_summary_data["time_survived"] = f"{m:02d}:{s:02d}"
        session_summary_data["score"] = self.score
        session_summary_data["coins_base"] = self.coins_collected
        session_summary_data["coins_reward"] = reward
        session_summary_data["killed_types"] = self.session_killed_types.copy()
        session_summary_data["killed_total"] = sum(self.session_killed_types.values())
        session_summary_data["weapon_damage"] = self.session_weapon_damage.copy()

        current_state = "SUMMARY"

    def update(self):
        if self.levelup_active or self.pause_active: return

        if self.time_left_frames > 0:
            self.time_left_frames -= 1
        else:
            self.finalize_session_stats(is_victory=True)
            return

        self.frame_count += 1
        living = [p for p in self.players if p.hp > 0]
        if not living:
            self.finalize_session_stats(is_victory=False)
            return

        frames_passed = self.time_total_frames - self.time_left_frames
        elapsed_minutes = frames_passed / (60 * 60)

        for p in living:
            p.update()

        # Обновление ульты Matrix Rain для всех игроков
        for p in living:
            if p.matrix_duration > 0:
                p.matrix_duration -= 1
                damage_per_drop = 15  # Урон от одной капли

                # Двигаем капли и наносим урон
                sw, sh = screen.get_width(), screen.get_height()
                for drop in p.matrix_rain_drops[:]:
                    drop['y'] += drop['speed']
                    if drop['y'] > sh:
                        drop['y'] = -20
                        drop['x'] = random.randint(0, sw)

                    # Проверяем попадание по врагам
                    drop_rect = pygame.Rect(drop['x'] - 2, drop['y'] - 2, 4, 8)
                    for e in self.enemies[:]:
                        if drop_rect.colliderect(e.rect):
                            actual_dmg = min(e.hp, damage_per_drop)
                            e.hp -= damage_per_drop

                # Конец ульты
                if p.matrix_duration <= 0:
                    p.matrix_rain_drops = []

        for fx in self.effects[:]:
            fx.duration -= 1
            if fx.duration <= 0: self.effects.remove(fx)

        for proj in self.projectiles[:]:
            proj.update()
            if not screen.get_rect().collidepoint(proj.rect.center):
                self.projectiles.remove(proj)
                continue
            for e in self.enemies:
                if proj.rect.colliderect(e.rect):
                    actual_dmg = min(e.hp, proj.damage)
                    e.hp -= proj.damage
                    self.session_weapon_damage["EXPLORER"] += actual_dmg
                    if proj in self.projectiles: self.projectiles.remove(proj)
                    break

        meta = game_settings["upgrades"]
        meta_damage_bonus = 1.0 + (meta.get("DAMAGE", 0) * 0.20)
        area_bonus = 1.0 + (meta.get("WIDESCREEN", 0) * 0.15)
        projectile_speed_bonus = 1.0 + (meta.get("REFRESH", 0) * 0.20)
        extra_projectiles = meta.get("DUPLICATE", 0)

        for p in living:
            recharge_mod = 1.0 - (p.passive_buffs.get("BUFF_RECHARGE", 0) * 0.10) - (meta.get("RECHARGE", 0) * 0.10)
            base_damage_mod = (1.0 + (p.passive_buffs.get("BUFF_DAMAGE", 0) * 0.20)) * meta_damage_bonus

            if "EXPLORER" in p.weapons:
                p.explorer_timer += 1
                cooldown = max(20, int(50 * recharge_mod))
                if p.explorer_timer >= cooldown:
                    p.explorer_timer = 0
                    lvl = p.weapon_levels["EXPLORER"]
                    damage = (12 + lvl * 6) * base_damage_mod

                    directions = [(1, 0), (-1, 0), (0, 1), (0, -1)]
                    for dx, dy in directions:
                        self.projectiles.append(
                            ExplorerProjectile(p.rect.centerx, p.rect.centery, dx, dy, damage, projectile_speed_bonus))
                        for count in range(1, extra_projectiles + 1):
                            offset_x = p.rect.centerx - dx * (count * 16)
                            offset_y = p.rect.centery - dy * (count * 16)
                            self.projectiles.append(
                                ExplorerProjectile(offset_x, offset_y, dx, dy, damage, projectile_speed_bonus))

            if "KASPERSKY" in p.weapons:
                lvl = p.weapon_levels["KASPERSKY"]
                radius = (90 + (lvl * 25)) * area_bonus
                damage = (1 + (lvl * 0.5)) * base_damage_mod
                for e in self.enemies:
                    dist = math.hypot(e.rect.centerx - p.rect.centerx, e.rect.centery - p.rect.centery)
                    if dist <= radius:
                        actual_dmg = min(e.hp, damage)
                        e.hp -= damage
                        self.session_weapon_damage["KASPERSKY"] += actual_dmg

            if "WINRAR" in p.weapons:
                p.winrar_timer += 1
                cooldown = max(20, int(90 * recharge_mod))
                if p.winrar_timer >= cooldown:
                    p.winrar_timer = 0
                    if self.enemies:
                        target_enemy = random.choice(self.enemies)
                        lvl = p.weapon_levels["WINRAR"]
                        boom_radius = (100 + (lvl * 30)) * area_bonus
                        boom_damage = (25 + (lvl * 15)) * base_damage_mod
                        self.effects.append(
                            WeaponEffect("WINRAR_BOOM", target_enemy.rect.centerx, target_enemy.rect.centery, 15,
                                         boom_radius))
                        for e in self.enemies:
                            dist = math.hypot(e.rect.centerx - target_enemy.rect.centerx,
                                              e.rect.centery - target_enemy.rect.centery)
                            if dist <= boom_radius:
                                actual_dmg = min(e.hp, boom_damage)
                                e.hp -= boom_damage
                                self.session_weapon_damage["WINRAR"] += actual_dmg

            if "CLEANER" in p.weapons:
                p.cleaner_timer += 1
                cooldown = max(15, int(60 * recharge_mod))
                if p.cleaner_timer >= cooldown:
                    p.cleaner_timer = 0
                    lvl = p.weapon_levels["CLEANER"]
                    thickness = (12 + (lvl * 4)) * area_bonus
                    clean_damage = (18 + (lvl * 8)) * base_damage_mod

                    self.effects.append(
                        WeaponEffect("CLEANER_DIAGONAL", p.rect.centerx, p.rect.centery, 12, max_size=thickness))
                    for e in self.enemies:
                        dx = e.rect.centerx - p.rect.centerx
                        dy = e.rect.centery - p.rect.centery
                        if abs(dx - dy) < thickness * 1.5 or abs(dx + dy) < thickness * 1.5:
                            actual_dmg = min(e.hp, clean_damage)
                            e.hp -= clean_damage
                            self.session_weapon_damage["CLEANER"] += actual_dmg

        # Спавн специальных предметов
        sw, sh = screen.get_width(), screen.get_height()

        # Спавн зелёного шарика Матрицы (каждые 20-30 секунд)
        self.matrix_spawn_timer += 1
        if self.matrix_spawn_timer >= random.randint(1200, 1800):  # 20-30 секунд при 60 FPS
            self.matrix_spawn_timer = 0
            spawn_x = random.randint(50, sw - 50)
            spawn_y = random.randint(50, sh - 50)
            self.drops.append(DropItem(spawn_x, spawn_y, "MATRIX"))

        # Спавн аптечки (каждые 15-25 секунд)
        self.heal_spawn_timer += 1
        if self.heal_spawn_timer >= random.randint(900, 1500):  # 15-25 секунд при 60 FPS
            self.heal_spawn_timer = 0
            spawn_x = random.randint(50, sw - 50)
            spawn_y = random.randint(50, sh - 50)
            self.drops.append(DropItem(spawn_x, spawn_y, "HEAL"))

        # Обычный спавн врагов
        self.spawn_timer += 1
        spawn_cooldown = max(10, int(45 / (0.3 + game_settings["chaos_level"] / 40.0)))
        max_enemies_limit = 65

        if elapsed_minutes >= 9.0:
            spawn_cooldown = max(3, spawn_cooldown // 3)
            max_enemies_limit = 150

        if self.spawn_timer >= spawn_cooldown and len(self.enemies) < max_enemies_limit:
            self.spawn_timer = 0
            self.enemies.append(EnemyFile(elapsed_minutes))

        for e in self.enemies[:]:
            e.update(living)
            for p in living:
                if e.rect.colliderect(p.rect):
                    p.hp -= e.damage
                    e.hp -= 5
            if e.hp <= 0:
                stat_key = f"killed_{e.type}"
                if stat_key in game_stats: game_stats[stat_key] += 1
                self.session_killed_types[e.type] += 1
                # Обычные дропы (EXP и монеты)
                if random.random() < 0.15:  # 15% шанс дропа монеты
                    self.drops.append(DropItem(e.rect.centerx, e.rect.centery, "COIN"))
                elif random.random() < 0.40:  # 40% шанс дропа опыта
                    self.drops.append(DropItem(e.rect.centerx, e.rect.centery, "EXP"))
                try:
                    self.enemies.remove(e)
                except ValueError:
                    pass
                self.score += 10

        cache_multiplier = 1.0 + (meta.get("CACHE", 0) * 0.15)
        magnet_radius = 120 + (meta.get("SELECTION", 0) * 40)

        for d in self.drops[:]:
            for p in living:
                dist = math.hypot(d.rect.centerx - p.rect.centerx, d.rect.centery - p.rect.centery)
                if dist < magnet_radius:
                    d.rect.x += int(((p.rect.centerx - d.rect.x) / dist) * 7)
                    d.rect.y += int(((p.rect.centery - d.rect.y) / dist) * 7)
                if d.rect.colliderect(p.rect):
                    if d.type == "EXP":
                        p.exp += int(35 * cache_multiplier)
                        if p.exp >= p.exp_needed:
                            p.exp = 0
                            p.level += 1
                            p.exp_needed = int(p.exp_needed * 1.3)
                            self.trigger_levelup(p)
                    elif d.type == "COIN":
                        self.coins_collected += 1
                    elif d.type == "HEAL":
                        # Восстанавливаем 25% от максимального здоровья
                        heal_amount = int(p.max_hp * 0.25)
                        p.hp = min(p.max_hp, p.hp + heal_amount)
                    elif d.type == "MATRIX":
                        # Активируем ульту Matrix Rain
                        p.matrix_duration = 240  # 4 секунды при 60 FPS
                        sw, sh = screen.get_width(), screen.get_height()
                        p.matrix_rain_drops = []
                        drop_count = 150  # Плотность дождя
                        for _ in range(drop_count):
                            drop = {
                                'x': random.randint(0, sw),
                                'y': random.randint(-sh, 0),
                                'speed': random.uniform(4, 12),
                                'char': random.choice(string.ascii_letters + string.digits),
                                'size': random.randint(10, 20)
                            }
                            p.matrix_rain_drops.append(drop)
                    self.drops.remove(d)

    def draw_pause_menu(self, surface):
        sw, sh = surface.get_width(), surface.get_height()
        overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        surface.blit(overlay, (0, 0))

        pw, ph = 680, 520
        px, py = sw // 2 - pw // 2, sh // 2 - ph // 2
        p_rect = pygame.Rect(px, py, pw, ph)
        pygame.draw.rect(surface, COLOR_WINDOW, p_rect)
        pygame.draw.rect(surface, COLOR_WHITE, p_rect, 2)

        pygame.draw.rect(surface, COLOR_BLUE_TITLE, (px + 3, py + 3, pw - 6, 32))
        surface.blit(fonts["SMALL"].render("TaskSuspended.exe - Контроль Процесса Паузы", True, COLOR_WHITE),
                     (px + 12, py + 10))

        ch_txt = f"Выбранный Уровень Хаоса: {game_settings['chaos_level']} (Множитель наград: x{1 + game_settings['chaos_level'] / 100.0:.2f})"
        surface.blit(fonts["UI"].render(ch_txt, True, COLOR_TEXT), (px + 30, py + 55))

        pygame.draw.rect(surface, COLOR_WHITE, (px + 30, py + 95, pw - 60, 250))
        pygame.draw.rect(surface, COLOR_DARK_GRAY, (px + 30, py + 95, pw - 60, 250), 1)
        surface.blit(fonts["SMALL"].render("СПИСОК УСТАНОВЛЕННЫХ ДРАЙВЕРОВ И УТИЛИТ:", True, COLOR_BLUE_TITLE),
                     (px + 40, py + 105))

        p1 = self.players[0]
        row_y = py + 140

        for w in p1.weapons:
            draw_item_icon(surface, w, pygame.Rect(px + 45, row_y, 32, 32))
            txt = f"{WEAPON_LORE[w]['name']} ----> Уровень {p1.weapon_levels[w]}"
            surface.blit(fonts["SMALL"].render(txt, True, COLOR_TEXT), (px + 90, row_y + 6))
            row_y += 42

        for b, blvl in p1.passive_buffs.items():
            if blvl > 0:
                draw_item_icon(surface, b, pygame.Rect(px + 45, row_y, 32, 32))
                txt = f"{BUFF_LORE[b]['name']} ----> Уровень {blvl}"
                surface.blit(fonts["SMALL"].render(txt, True, (0, 100, 0)), (px + 90, row_y + 6))
                row_y += 42

        b1 = pygame.Rect(px + 40, py + 390, pw // 2 - 50, 48)
        b2 = pygame.Rect(px + pw // 2 + 10, py + 390, pw // 2 - 50, 48)
        self.pause_btn_rects = [b1, b2]

        for idx, r in enumerate(self.pause_btn_rects):
            is_f = (idx == self.pause_btn_idx)
            pygame.draw.rect(surface, COLOR_WINDOW, r)
            pygame.draw.rect(surface, COLOR_FOCUS if is_f else COLOR_DARK_GRAY, r, 3 if is_f else 1)

        t1 = fonts["SMALL"].render("ПРОДОЛЖИТЬ", True, COLOR_TEXT)
        t2 = fonts["SMALL"].render("В ГЛАВНОЕ МЕНЮ", True, COLOR_TEXT)
        surface.blit(t1, t1.get_rect(center=b1.center))
        surface.blit(t2, t2.get_rect(center=b2.center))

    def draw(self, surface):
        meta = game_settings["upgrades"]
        area_bonus = 1.0 + (meta.get("WIDESCREEN", 0) * 0.15)

        for p in self.players:
            if p.hp > 0 and "KASPERSKY" in p.weapons:
                lvl = p.weapon_levels["KASPERSKY"]
                pulse = math.sin(self.frame_count * 0.1) * 5
                radius = ((90 + (lvl * 25)) * area_bonus) + int(pulse)
                pygame.draw.circle(surface, (0, 255, 64), p.rect.center, int(radius), 2)

        # Отрисовка MATRIX RAIN (ульты)
        for p in self.players:
            if p.hp > 0 and p.matrix_duration > 0:
                # Рисуем зеленоватую подсветку по краям экрана
                sw, sh = surface.get_width(), surface.get_height()
                overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
                overlay.fill((0, 255, 0, 30))  # Легкий зелёный оттенок
                surface.blit(overlay, (0, 0))

                # Рисуем падающие символы
                for drop in p.matrix_rain_drops:
                    char_surf = fonts["SMALL"].render(drop['char'], True, (0, 255, 0))
                    surface.blit(char_surf, (int(drop['x']), int(drop['y'])))

        for fx in self.effects:
            if fx.type == "WINRAR_BOOM":
                progress = 1.0 - (fx.duration / fx.max_duration)
                current_size = int(fx.max_size * progress)
                color = (139, 69, 19) if fx.duration % 4 < 2 else (0, 100, 0)
                r = pygame.Rect(0, 0, current_size * 2, current_size * 2)
                r.center = (fx.x, fx.y)
                pygame.draw.rect(surface, color, r, 3)
            elif fx.type == "CLEANER_DIAGONAL":
                pygame.draw.line(surface, (230, 40, 40), (fx.x - 2000, fx.y - 2000), (fx.x + 2000, fx.y + 2000),
                                 int(fx.max_size))
                pygame.draw.line(surface, (230, 40, 40), (fx.x - 2000, fx.y + 2000), (fx.x + 2000, fx.y - 2000),
                                 int(fx.max_size))

        for d in self.drops: d.draw(surface)
        for proj in self.projectiles: proj.draw(surface)
        for e in self.enemies: e.draw(surface)
        for p in self.players:
            if p.hp > 0: p.draw(surface)

        sw, sh = surface.get_width(), surface.get_height()
        pygame.draw.rect(surface, COLOR_DARK_GRAY, (0, 0, sw, 16))
        p1 = self.players[0]
        pygame.draw.rect(surface, (0, 120, 255), (0, 0, int(sw * (p1.exp / p1.exp_needed)), 16))

        tot_seconds = self.time_left_frames // 60
        mins, secs = tot_seconds // 60, tot_seconds % 60

        if mins == 0 and secs > 0:
            timer_str = f"ВНИМАНИЕ! КРИТИЧЕСКИЙ ПЕРЕГРУЗ КЭША: {mins:02d}:{secs:02d}"
        else:
            timer_str = f"ТАЙМЕР ДО ПОБЕДЫ: {mins:02d}:{secs:02d}"

        # Отображение динамического множителя
        chaos_mult = 1.0 + game_settings["chaos_level"] / 100.0
        info = f"ОЧКИ: {self.score} | КЭШ МЕНЕДЖЕР: {self.coins_collected} (x{chaos_mult:.2f}) | {timer_str}"

        timer_color = (255, 40, 40) if (mins == 0 and self.frame_count % 30 < 15) else COLOR_WHITE
        surface.blit(fonts["UI"].render(info, True, timer_color), (30, 40))

        pygame.draw.rect(surface, COLOR_WINDOW, (30, sh - 80, sw - 60, 60))
        pygame.draw.rect(surface, COLOR_DARK_GRAY, (30, sh - 80, sw - 60, 60), 2)
        surface.blit(fonts["SMALL"].render("АКТИВНЫЕ КЛИЕНТЫ:", True, COLOR_TEXT), (45, sh - 62))

        cur_x = 260
        for w in p1.weapons:
            draw_item_icon(surface, w, pygame.Rect(cur_x, sh - 70, 40, 40))
            surface.blit(fonts["SMALL"].render(f"Lvl {p1.weapon_levels[w]}", True, COLOR_BLUE_TITLE),
                         (cur_x + 45, sh - 62))
            cur_x += 150

        for b, blvl in p1.passive_buffs.items():
            if blvl > 0:
                draw_item_icon(surface, b, pygame.Rect(cur_x, sh - 70, 40, 40))
                surface.blit(fonts["SMALL"].render(f"Lvl {blvl}", True, (0, 100, 0)), (cur_x + 45, sh - 62))
                cur_x += 150

        if self.levelup_active:
            overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 160))
            surface.blit(overlay, (0, 0))
            for i, rect in enumerate(self.choice_rects):
                pygame.draw.rect(surface, COLOR_WINDOW, rect)
                pygame.draw.rect(surface, COLOR_WHITE, rect, 3)
                ctype, name = self.choices[i]
                lore = WEAPON_LORE[name] if ctype == "WEAPON" else BUFF_LORE[name]
                cur_lvl = p1.weapon_levels[name] if ctype == "WEAPON" else p1.passive_buffs[name]

                surface.blit(fonts["SMALL"].render("УТИЛИТА" if cur_lvl == 0 else "ОБНОВЛЕНИЕ", True,
                                                   COLOR_BLUE_TITLE if ctype == "WEAPON" else (0, 120, 0)),
                             (rect.x + 25, rect.y + 25))
                surface.blit(fonts["MENU"].render(lore["name"], True, COLOR_TEXT), (rect.x + 25, rect.y + 55))
                draw_item_icon(surface, name, pygame.Rect(rect.centerx - 30, rect.y + 110, 60, 60))
                surface.blit(fonts["SMALL"].render(lore["desc"], True, (60, 60, 60)), (rect.x + 25, rect.y + 200))
                surface.blit(fonts["SMALL"].render(lore["stat_desc"], True, (60, 60, 60)), (rect.x + 25, rect.y + 230))

                pygame.draw.rect(surface, COLOR_DARK_GRAY, (rect.x + 20, rect.y + 290, rect.width - 40, 2), 1)
                surface.blit(
                    fonts["UI"].render(f"Уровень софта: {cur_lvl}" if cur_lvl > 0 else "Статус: Не установлено", True,
                                       COLOR_TEXT), (rect.x + 25, rect.y + 315))
                surface.blit(fonts["UI"].render(f"След. версия:  {cur_lvl} -> {cur_lvl + 1}", True, COLOR_FOCUS),
                             (rect.x + 25, rect.y + 360))

                btn_r = pygame.Rect(rect.x + 40, rect.bottom - 65, rect.width - 80, 45)
                pygame.draw.rect(surface, COLOR_DARK_GRAY, btn_r)
                lbl = fonts["SMALL"].render("КЛИК ДЛЯ ИНСТАЛЛЯЦИИ", True, COLOR_WHITE)
                surface.blit(lbl, lbl.get_rect(center=btn_r.center))

        if self.pause_active:
            self.draw_pause_menu(surface)


# ==========================================
# ДОПОЛНИТЕЛЬНЫЕ ЭКРАНЫ
# ==========================================
encyclopedia_frame = 0


def draw_summary_screen(surface):
    """ Экран вывода детализированных результатов забега """
    sw, sh = surface.get_width(), surface.get_height()

    # Заголовок в зависимости от исхода
    if session_summary_data["is_victory"]:
        title_text = "СИСТЕМА СТАБИЛИЗИРОВАНА: УСПЕХ"
        title_color = (0, 200, 0)
    else:
        title_text = "СИСТЕМНЫЙ КРАХ: СЕССИЯ ПРЕРВАНА"
        title_color = (200, 0, 0)

    t = fonts["BIG"].render(title_text, True, title_color)
    surface.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.08))))

    # Левое окно: Общие параметры
    left_box = pygame.Rect(50, int(sh * 0.16), sw // 2 - 80, int(sh * 0.65))
    pygame.draw.rect(surface, COLOR_WINDOW, left_box)
    pygame.draw.rect(surface, COLOR_WHITE, left_box, 2)
    pygame.draw.rect(surface, COLOR_BLUE_TITLE, (left_box.x + 3, left_box.y + 3, left_box.width - 6, 32))
    surface.blit(fonts["SMALL"].render("SessionReport.txt - Сводный отчет", True, COLOR_WHITE),
                 (left_box.x + 12, left_box.y + 10))

    general_lines = [
        f"Время симуляции:        {session_summary_data['time_survived']}",
        f"Набрано очков (Score):  {session_summary_data['score']}",
        f"Собрано Кэша на поле:   {session_summary_data['coins_base']} ед.",
        f"Итого зачислено монет:  {session_summary_data['coins_reward']} $ (с Хаосом)",
        f"Всего угроз зачищено:   {session_summary_data['killed_total']} шт.",
    ]
    for idx, line in enumerate(general_lines):
        surface.blit(fonts["MENU"].render(line, True, COLOR_TEXT), (left_box.x + 25, left_box.y + 60 + idx * 40))

    # Под-таблица распределения по врагам
    sub_y = left_box.y + 270
    surface.blit(fonts["SMALL"].render("Спецификация уничтоженных угроз:", True, COLOR_BLUE_TITLE),
                 (left_box.x + 25, sub_y))
    for idx, (etype, count) in enumerate(session_summary_data["killed_types"].items()):
        name = ENEMY_LORE[etype]["name"]
        surface.blit(fonts["SMALL"].render(f" - {name}: {count} файлов", True, COLOR_TEXT),
                     (left_box.x + 40, sub_y + 25 + idx * 25))

    # Правое окно: Анализатор Урона оружия (Damage Meter)
    right_box = pygame.Rect(sw // 2 + 30, int(sh * 0.16), sw // 2 - 80, int(sh * 0.65))
    pygame.draw.rect(surface, COLOR_WINDOW, right_box)
    pygame.draw.rect(surface, COLOR_WHITE, right_box, 2)
    pygame.draw.rect(surface, (120, 0, 120), (right_box.x + 3, right_box.y + 3, right_box.width - 6, 32))
    surface.blit(fonts["SMALL"].render("PerfMon.dll - Распределение эффективности софта", True, COLOR_WHITE),
                 (right_box.x + 12, right_box.y + 10))

    # Высчитываем лучшее оружие забега
    dmg_dict = session_summary_data["weapon_damage"]
    max_dmg = max(dmg_dict.values()) if max(dmg_dict.values()) > 0 else 1.0
    best_weapon = max(dmg_dict, key=dmg_dict.get) if sum(dmg_dict.values()) > 0 else "Нет данных"

    surface.blit(fonts["MENU"].render("МЕТРИКА НАНЕСЕННОГО УРОНА:", True, COLOR_TEXT),
                 (right_box.x + 25, right_box.y + 55))

    for idx, (w_key, dmg) in enumerate(dmg_dict.items()):
        row_y = right_box.y + 105 + idx * 75
        draw_item_icon(surface, w_key, pygame.Rect(right_box.x + 25, row_y, 40, 40))

        # Процентное заполнение полосы урона
        pct = (dmg / max_dmg)
        bar_w = int((right_box.width - 240) * pct)

        # Самое эффективное подсвечиваем фиолетовым/золотым, остальные синим
        bar_color = (200, 150, 0) if w_key == best_weapon else (0, 100, 200)

        pygame.draw.rect(surface, (220, 220, 220), (right_box.x + 85, row_y + 20, right_box.width - 240, 16))
        if bar_w > 0:
            pygame.draw.rect(surface, bar_color, (right_box.x + 85, row_y + 20, bar_w, 16))
        pygame.draw.rect(surface, COLOR_TEXT, (right_box.x + 85, row_y + 20, right_box.width - 240, 16), 1)

        name_txt = WEAPON_LORE[w_key]["name"]
        if w_key == best_weapon: name_txt += " [BEST]"
        surface.blit(fonts["SMALL"].render(name_txt, True, bar_color if w_key == best_weapon else COLOR_TEXT),
                     (right_box.x + 85, row_y))
        surface.blit(fonts["SMALL"].render(f"{int(dmg)} DMG", True, COLOR_TEXT), (right_box.right - 140, row_y + 18))


def draw_encyclopedia_screen(surface):
    global encyclopedia_frame
    encyclopedia_frame += 1
    sw, sh = surface.get_width(), surface.get_height()
    t = fonts["BIG"].render("ИНФОРМАЦИОННАЯ БАЗА", True, COLOR_WHITE)
    surface.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.08))))

    left_rect = pygame.Rect(50, int(sh * 0.16), sw // 2 - 80, int(sh * 0.68))
    pygame.draw.rect(surface, COLOR_WINDOW, left_rect)
    pygame.draw.rect(surface, COLOR_WHITE, left_rect, 2)
    surface.blit(fonts["MENU"].render("БИБЛИОТЕКА ПРОГРАММНЫХ МОДУЛЕЙ", True, COLOR_BLUE_TITLE),
                 (left_rect.x + 20, left_rect.y + 15))

    all_items = [("WEAPON", k, v) for k, v in WEAPON_LORE.items()] + [("BUFF", k, v) for k, v in BUFF_LORE.items()]
    for idx, (itype, key, lore) in enumerate(all_items):
        iy = left_rect.y + 55 + idx * 68
        draw_item_icon(surface, key, pygame.Rect(left_rect.x + 20, iy, 40, 40))
        surface.blit(fonts["UI"].render(lore["name"], True, COLOR_TEXT), (left_rect.x + 75, iy))
        surface.blit(fonts["SMALL"].render(lore["desc"], True, (50, 50, 50)), (left_rect.x + 75, iy + 22))

    right_rect = pygame.Rect(sw // 2 + 30, int(sh * 0.16), sw // 2 - 80, int(sh * 0.68))
    pygame.draw.rect(surface, COLOR_WINDOW, right_rect)
    pygame.draw.rect(surface, COLOR_WHITE, right_rect, 2)
    surface.blit(fonts["MENU"].render("РЕЕСТР АКТИВНЫХ УГРОЗ", True, (150, 0, 0)),
                 (right_rect.x + 20, right_rect.y + 15))

    for idx, e_key in enumerate(ALL_ENEMIES):
        iy = right_rect.y + 55 + idx * 105
        killed_count = game_stats.get(f"killed_{e_key}", 0)
        draw_enemy_preview(surface, e_key, pygame.Rect(right_rect.x + 20, iy, 48, 48), encyclopedia_frame)
        lore = ENEMY_LORE[e_key]
        surface.blit(fonts["UI"].render(f"{lore['name']} [Зачищено: {killed_count}]", True, COLOR_TEXT),
                     (right_rect.x + 85, iy))
        surface.blit(fonts["SMALL"].render(lore["desc"], True, (60, 60, 60)), (right_rect.x + 85, iy + 22))
        surface.blit(fonts["SMALL"].render(f"Критичность: {lore['danger']}", True, (200, 0, 0)),
                     (right_rect.x + 85, iy + 40))


def draw_stats_screen(surface):
    sw, sh = surface.get_width(), surface.get_height()
    t = fonts["BIG"].render("АРХИВ СТАТИСТИКИ ЯДРА", True, COLOR_WHITE)
    surface.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.15))))

    box = pygame.Rect(sw // 2 - 400, sh // 2 - 220, 800, 420)
    pygame.draw.rect(surface, COLOR_WINDOW, box)
    pygame.draw.rect(surface, COLOR_WHITE, box, 2)

    pygame.draw.rect(surface, COLOR_BLUE_TITLE, (box.x + 3, box.y + 3, box.width - 6, 32))
    surface.blit(fonts["SMALL"].render("LogViewer.dll - Системный журнал логов", True, COLOR_WHITE),
                 (box.x + 12, box.y + 10))

    lines = [
        f"Всего запусков симуляции:       {game_stats['total_games']}",
        f"Всего монет заработано (нетто): {game_stats['total_coins_collected']}",
        f"Максимальный рекорд очков:      {game_stats['highest_score']}",
        f"Уничтожено дискет (Floppy):     {game_stats['killed_DISKETTE']}",
        f"Уничтожено файлов .txt:         {game_stats['killed_txt']}",
        f"Уничтожено аудио-волн .wav:     {game_stats['killed_wav']}",
        f"Ликвидировано помех GLITCH:     {game_stats['killed_GLITCH']}"
    ]

    for idx, line in enumerate(lines):
        surface.blit(fonts["MENU"].render(line, True, COLOR_TEXT), (box.x + 40, box.y + 65 + idx * 45))


def build_meta_shop():
    sw, sh = screen.get_width(), screen.get_height()
    rows = []
    keys = list(META_LORE.keys())

    start_x = sw // 2 - 340
    start_y = int(sh * 0.28)
    row_w, row_h = 680, 50

    for idx, k in enumerate(keys):
        r = pygame.Rect(start_x, start_y + idx * 54, row_w, row_h)
        rows.append(MetaUpgradeRow(k, r, process_meta_purchase))

    back_btn = Button(0.5, 0.95, 350, 50, "НАЗАД В МЕНЮ", lambda: open_sub("MENU"))
    rows.append(back_btn)

    controller.register("META", rows)


def process_meta_purchase(k):
    lvl = game_settings["upgrades"].get(k, 0)
    cost = (lvl + 1) * 15
    if game_settings["meta_coins"] >= cost and lvl < 5:
        game_settings["meta_coins"] -= cost
        game_settings["upgrades"][k] = lvl + 1
        save_data()


def ask_exit_game():
    global show_exit_popup, popup_focused_yes, popup_type
    popup_type = "EXIT_GAME"
    show_exit_popup = True
    popup_focused_yes = True


def ask_exit_to_menu():
    global show_exit_popup, popup_focused_yes, popup_type
    popup_type = "EXIT_TO_MENU"
    show_exit_popup = True
    popup_focused_yes = True


def open_setup_screen(mode_players):
    global current_state
    game_settings["players_count"] = mode_players
    current_state = "SETUP"
    controller.active_idx = 0


def launch_simulation():
    global current_state, sim_manager
    sim_manager = SimulationManager()
    current_state = "SIMULATION"


def open_sub(st):
    global current_state;
    current_state = st;
    controller.active_idx = 0
    if st == "META":
        build_meta_shop()


# ==========================================
# НАВИГАЦИЯ
# ==========================================
controller.register("MENU", [
    Button(0.5, 0.28, 550, 50, "ОДИНОЧНАЯ СИМУЛЯЦИЯ", lambda: open_setup_screen(1)),
    Button(0.5, 0.36, 550, 50, "КООПЕРАТИВНЫЙ РЕЖИМ (2P)", lambda: open_setup_screen(2)),
    Button(0.5, 0.44, 550, 50, "СПРАВКА ПО СОФТУ & УГРОЗАМ", lambda: open_sub("ENCYCLOPEDIA")),
    Button(0.5, 0.52, 550, 50, "СТАТИСТИКА СИСТЕМЫ", lambda: open_sub("STATS")),
    Button(0.5, 0.60, 550, 50, "МЕТА-ПРОКАЧКА В МАГАЗИНЕ", lambda: open_sub("META")),
    Button(0.5, 0.68, 550, 50, "НАСТРОЙКИ СИСТЕМЫ", lambda: open_sub("SETTINGS")),
    Button(0.5, 0.76, 550, 50, "ВЫХОД ИЗ ИГРЫ", ask_exit_game)
])

controller.register("SETUP", [
    Selector(0.5, 0.38, 650, 60, "УРОВЕНЬ ХАОСА (СЛОЖНОСТЬ)", "CHAOS"),
    Selector(0.5, 0.50, 650, 60, "АВТО-ВЫБОР МОДУЛЕЙ (ИИ)", "AUTOAI"),
    Button(0.5, 0.65, 450, 60, "ЗАПУСТИТЬ СИМУЛЯЦИЮ", launch_simulation),
    Button(0.5, 0.78, 450, 60, "ОТМЕНА", lambda: open_sub("MENU"))
])

controller.register("SETTINGS", [
    Selector(0.5, 0.40, 650, 60, "РАЗРЕШЕНИЕ ЭКРАНА", "RES"),
    Selector(0.5, 0.52, 650, 60, "ВИДЕОРЕЖИМ", "MODE"),
    Selector(0.5, 0.64, 650, 60, "ЦВЕТ КИНЕТИЧЕСКОГО DVD", "COLOR"),
    Button(0.5, 0.85, 350, 60, "НАЗАД В МЕНЮ", lambda: open_sub("MENU"))
])

controller.register("ENCYCLOPEDIA", [
    Button(0.5, 0.90, 450, 50, "ВЕРНУТЬСЯ В ГЛАВНОЕ МЕНЮ", lambda: open_sub("MENU"))
])

controller.register("STATS", [
    Button(0.5, 0.88, 450, 50, "ВЕРНУТЬСЯ В ГЛАВНОЕ МЕНЮ", lambda: open_sub("MENU"))
])

controller.register("SUMMARY", [
    Button(0.5, 0.88, 500, 55, "ПРИНЯТЬ И ВЕРНУТЬСЯ В МЕНЮ", lambda: open_sub("MENU"))
])

# ==========================================
# ОСНОВНОЙ ИГРОВОЙ ЦИКЛ
# ==========================================
while True:
    mouse_pos = pygame.mouse.get_pos()
    controller.update_hover(mouse_pos)

    for event in pygame.event.get():
        if event.type == pygame.QUIT: pygame.quit(); sys.exit()

        if show_exit_popup:
            if event.type == pygame.KEYDOWN:
                controller.handle_input(event.key)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                sw, sh = screen.get_width(), screen.get_height()
                popup_rect = pygame.Rect(sw // 2 - 250, sh // 2 - 100, 500, 200)
                btn_yes = pygame.Rect(popup_rect.x + 60, popup_rect.y + 120, 150, 45)
                btn_no = pygame.Rect(popup_rect.x + 290, popup_rect.y + 120, 150, 45)
                if btn_yes.collidepoint(mouse_pos):
                    if popup_type == "EXIT_GAME":
                        pygame.quit();
                        sys.exit()
                    elif popup_type == "EXIT_TO_MENU":
                        show_exit_popup = False
                        sim_manager.pause_active = False
                        current_state = "MENU"
                        controller.active_idx = 0
                if btn_no.collidepoint(mouse_pos): show_exit_popup = False
            continue

        if current_state == "SIMULATION":
            if sim_manager.levelup_active:
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    for idx, r in enumerate(sim_manager.choice_rects):
                        if r.collidepoint(mouse_pos): sim_manager.select_choice(idx)
                continue

            if sim_manager.pause_active:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        sim_manager.pause_active = False
                    else:
                        controller.handle_input(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    if sim_manager.pause_btn_rects[0].collidepoint(mouse_pos):
                        sim_manager.pause_active = False
                    elif sim_manager.pause_btn_rects[1].collidepoint(mouse_pos):
                        ask_exit_to_menu()
                continue

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                if current_state == "MENU":
                    ask_exit_game()
                elif current_state == "SIMULATION":
                    sim_manager.pause_active = True
                    sim_manager.pause_btn_idx = 0
                else:
                    open_sub("MENU")
            else:
                controller.handle_input(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for item in controller.get_active():
                if item.rect.collidepoint(mouse_pos): item.click()

    sw, sh = screen.get_width(), screen.get_height()
    screen.fill(COLOR_BG)

    if current_state == "MENU":
        t = fonts["BIG"].render("DVD SURVIVORS", True, COLOR_WHITE)
        screen.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.12))))
        for i, b in enumerate(controller.get_active()): b.draw(screen, i == controller.active_idx)

    elif current_state == "SETUP":
        t = fonts["BIG"].render("ПОДГОТОВКА СЕССИИ", True, COLOR_WHITE)
        screen.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.15))))
        for i, b in enumerate(controller.get_active()): b.draw(screen, i == controller.active_idx)

    elif current_state == "SETTINGS":
        t = fonts["BIG"].render("НАСТРОЙКИ", True, COLOR_WHITE)
        screen.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.15))))
        p_surf = fonts["LOGO"].render("DVD", True, COLOR_LIST[game_settings["p1_color_idx"]][1])
        screen.blit(p_surf, p_surf.get_rect(center=(sw // 2, int(sh * 0.75))))
        for i, e in enumerate(controller.get_active()): e.draw(screen, i == controller.active_idx)

    elif current_state == "META":
        t = fonts["BIG"].render("ПАНЕЛЬ УПРАВЛЕНИЯ МОДЕРНИЗАЦИЕЙ", True, COLOR_WHITE)
        screen.blit(t, t.get_rect(center=(sw // 2, int(sh * 0.10))))
        c_txt = fonts["MENU"].render(f"ДОСТУПНЫЙ БАЛАНС МОНЕТ: {game_settings['meta_coins']}", True, (255, 215, 0))
        screen.blit(c_txt, c_txt.get_rect(center=(sw // 2, int(sh * 0.20))))

        for i, row in enumerate(controller.get_active()):
            row.draw(screen, i == controller.active_idx)

    elif current_state == "ENCYCLOPEDIA":
        draw_encyclopedia_screen(screen)
        controller.get_active()[0].draw(screen, True)

    elif current_state == "STATS":
        draw_stats_screen(screen)
        controller.get_active()[0].draw(screen, True)

    elif current_state == "SUMMARY":
        draw_summary_screen(screen)
        controller.get_active()[0].draw(screen, True)

    elif current_state == "SIMULATION":
        sim_manager.update()
        sim_manager.draw(screen)

    if show_exit_popup:
        dark_overlay = pygame.Surface((sw, sh), pygame.SRCALPHA)
        dark_overlay.fill((0, 0, 0, 120))
        screen.blit(dark_overlay, (0, 0))

        popup_rect = pygame.Rect(sw // 2 - 250, sh // 2 - 100, 500, 200)
        pygame.draw.rect(screen, COLOR_WINDOW, popup_rect)
        pygame.draw.rect(screen, COLOR_WHITE, popup_rect, 2)

        pygame.draw.rect(screen, COLOR_BLUE_TITLE, (popup_rect.x + 3, popup_rect.y + 3, popup_rect.width - 6, 30))
        screen.blit(fonts["SMALL"].render("SysConfirm.exe", True, COLOR_WHITE), (popup_rect.x + 12, popup_rect.y + 8))

        q_text = "Завершить процесс игры?" if popup_type == "EXIT_GAME" else "Вернуться в главное меню?"
        msg = fonts["UI"].render(q_text, True, COLOR_TEXT)
        screen.blit(msg, msg.get_rect(center=(popup_rect.centerx, popup_rect.y + 75)))

        btn_yes = pygame.Rect(popup_rect.x + 60, popup_rect.y + 120, 150, 45)
        btn_no = pygame.Rect(popup_rect.x + 290, popup_rect.y + 120, 150, 45)

        pygame.draw.rect(screen, COLOR_WINDOW, btn_yes)
        pygame.draw.rect(screen, COLOR_FOCUS if popup_focused_yes else COLOR_DARK_GRAY, btn_yes,
                         3 if popup_focused_yes else 1)
        ty = fonts["MENU"].render("ДА", True, COLOR_TEXT)
        screen.blit(ty, ty.get_rect(center=btn_yes.center))

        pygame.draw.rect(screen, COLOR_WINDOW, btn_no)
        pygame.draw.rect(screen, COLOR_FOCUS if not popup_focused_yes else COLOR_DARK_GRAY, btn_no,
                         3 if not popup_focused_yes else 1)
        tn = fonts["MENU"].render("НЕТ", True, COLOR_TEXT)
        screen.blit(tn, tn.get_rect(center=btn_no.center))

    pygame.display.flip()
    clock.tick(60)
