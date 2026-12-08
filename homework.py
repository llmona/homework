import pygame
import random
import math
import sys
import json
import os
from collections import OrderedDict

pygame.init()

# ============================================================
# ZOO PARK
# ============================================================

WIDTH, HEIGHT = 1234, 800
FPS = 60
SAVE_FILE = "zoo_save.json"
RESPAWN_TIME = 8
DAY_LENGTH = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("ZOO PARK — Симулятор зоопарка")
clock = pygame.time.Clock()

FONT = pygame.font.SysFont("arial", 18)
SMALL = pygame.font.SysFont("arial", 14)
TINY = pygame.font.SysFont("arial", 12)
BIG = pygame.font.SysFont("arial", 29, bold=True)
TITLE = pygame.font.SysFont("arial", 36, bold=True)

WHITE = (245, 247, 240)
GOLD = (245, 195, 85)
GREEN = (90, 175, 105)
RED = (220, 90, 85)
BLUE = (85, 175, 220)
PANEL = (35, 47, 48)
DARK = (23, 32, 34)
LIGHT_PANEL = (49, 65, 65)
BORDER = (85, 115, 105)
MUTED = (165, 180, 170)

# Оптимизация повторной отрисовки текста
TEXT_CACHE = OrderedDict()
TEXT_CACHE_LIMIT = 4096

SHOP_OVERLAY = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
SHOP_OVERLAY.fill((0, 0, 0, 175))

PAUSE_OVERLAY = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
PAUSE_OVERLAY.fill((0, 0, 0, 105))


def clamp(value, low=0, high=100):
    return max(low, min(high, value))


def get_text(value, font, color):
    key = (str(value), id(font), color)

    image = TEXT_CACHE.get(key)
    if image is not None:
        TEXT_CACHE.move_to_end(key)
        return image

    image = font.render(str(value), True, color)

    if len(TEXT_CACHE) >= TEXT_CACHE_LIMIT:
        TEXT_CACHE.popitem(last=False)

    TEXT_CACHE[key] = image
    return image


def draw_text(surface, value, x, y, font=FONT, color=WHITE):
    surface.blit(get_text(value, font, color), (int(x), int(y)))


def centered_text(surface, value, rect, font=FONT, color=WHITE):
    image = get_text(value, font, color)
    surface.blit(image, image.get_rect(center=rect.center))


def rounded_rect(surface, color, rect, radius=10, border=None):
    pygame.draw.rect(surface, color, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border, rect, 1, border_radius=radius)


def draw_bar(surface, x, y, width, value, color, height=9):
    value = clamp(value)
    pygame.draw.rect(
        surface, (63, 76, 73),
        (x, y, width, height), border_radius=5
    )

    if value > 0:
        pygame.draw.rect(
            surface, color,
            (x, y, max(1, int(width * value / 100)), height),
            border_radius=5
        )


def status_color(value):
    if value >= 70:
        return GREEN
    if value >= 40:
        return GOLD
    return RED


# ============================================================
# КНОПКИ
# ============================================================

class Button:
    def __init__(
        self, rect, title, action,
        hotkey="", color=(57, 82, 83)
    ):
        self.rect = pygame.Rect(rect)
        self.title = title
        self.action = action
        self.hotkey = hotkey
        self.color = color
        self.disabled = False

    def draw(self, surface):
        hovered = self.rect.collidepoint(pygame.mouse.get_pos())

        color = self.color

        if self.disabled:
            color = (55, 62, 60)
        elif hovered:
            color = tuple(min(255, c + 22) for c in color)

        rounded_rect(surface, color, self.rect, 9, BORDER)

        image = get_text(self.title, SMALL, WHITE)
        surface.blit(
            image,
            (self.rect.x + 12,
             self.rect.centery - image.get_height() // 2)
        )

        if self.hotkey:
            key_rect = pygame.Rect(
                self.rect.right - 48,
                self.rect.y + 5,
                39,
                self.rect.height - 10
            )
            rounded_rect(surface, DARK, key_rect, 6)
            centered_text(surface, self.hotkey, key_rect, TINY, GOLD)

    def click(self, position):
        if not self.disabled and self.rect.collidepoint(position):
            self.action()
            return True
        return False


# ============================================================
# ЖИВОТНЫЕ
# ============================================================

class Animal:
    def __init__(
        self, name, species, x, y, color,
        hunger=20, thirst=20, health=100, happiness=75
    ):
        self.name = name
        self.species = species
        self.x = x
        self.y = y
        self.color = color
        self.hunger = hunger
        self.thirst = thirst
        self.health = health
        self.happiness = happiness

    def update(self, dt, comfort=0, caretaker=False):
        if self.species != "Лев":
            return

        self.hunger = clamp(self.hunger + 1.05 * dt)
        self.thirst = clamp(self.thirst + 1.35 * dt)

        if caretaker:
            self.hunger = clamp(self.hunger - 0.12 * dt)
            self.thirst = clamp(self.thirst - 0.12 * dt)

        if self.hunger > 82 or self.thirst > 82:
            self.health = clamp(self.health - 2 * dt)
        else:
            self.health = clamp(
                self.health + (0.35 + comfort) * dt
            )

        if self.health < 35:
            self.happiness = clamp(self.happiness - dt)
        elif self.hunger < 45 and self.thirst < 45:
            self.happiness = clamp(
                self.happiness + (0.2 + comfort) * dt
            )

    def draw(self, surface):
        x, y = int(self.x), int(self.y)

        if self.species == "Лев":
            pygame.draw.circle(
                surface, (170, 105, 40),
                (x + 18, y - 12), 23
            )

        pygame.draw.ellipse(
            surface, self.color,
            (x - 29, y - 20, 58, 40)
        )

        pygame.draw.circle(
            surface, self.color,
            (x + 22, y - 14), 15
        )

        pygame.draw.circle(
            surface, (30, 30, 30),
            (x + 27, y - 17), 3
        )

        if self.species == "Кролик":
            pygame.draw.ellipse(
                surface, self.color,
                (x + 13, y - 46, 9, 29)
            )
            pygame.draw.ellipse(
                surface, self.color,
                (x + 28, y - 46, 9, 29)
            )

        elif self.species == "Корова":
            pygame.draw.circle(
                surface, WHITE, (x - 10, y - 7), 6
            )
            pygame.draw.circle(
                surface, WHITE, (x + 9, y + 7), 5
            )

        draw_text(surface, self.name, x - 30, y + 26, SMALL)


# ============================================================
# ПОСЕТИТЕЛИ
# ============================================================

class Visitor:
    COLORS = [
        (80, 145, 210),
        (210, 125, 90),
        (145, 185, 105),
        (180, 130, 200),
        (205, 175, 95)
    ]

    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.color = random.choice(self.COLORS)
        self.money = 0.0
        self.choose_target()

    def choose_target(self):
        self.target_x = random.randint(80, 760)
        self.target_y = random.randint(140, 650)
        self.timer = random.uniform(2, 5)

    def update(self, dt, multiplier):
        self.money += dt * 0.85 * multiplier
        self.timer -= dt

        if self.timer <= 0:
            self.choose_target()

        dx = self.target_x - self.x
        dy = self.target_y - self.y
        distance_sq = dx * dx + dy * dy

        if distance_sq > 4:
            inv_distance = 1 / math.sqrt(distance_sq)
            movement = 65 * dt
            self.x += dx * inv_distance * movement
            self.y += dy * inv_distance * movement

    def draw(self, surface):
        x, y = int(self.x), int(self.y)

        pygame.draw.circle(surface, self.color, (x, y), 9)
        pygame.draw.circle(
            surface, (240, 195, 155), (x, y - 12), 7
        )

        draw_text(
            surface, f"{int(self.money)}р",
            x - 12, y + 12, TINY, GOLD
        )


# ============================================================
# МАГАЗИН
# ============================================================

SHOP_ITEMS = {
    "rabbit_meat": {
        "name": "Мясо кролика",
        "description": "Уменьшает голод льва на 35",
        "price": 40,
        "category": "Еда"
    },
    "cow_meat": {
        "name": "Мясо коровы",
        "description": "Уменьшает голод льва на 45",
        "price": 95,
        "category": "Еда"
    },
    "water_bucket": {
        "name": "Ведро воды",
        "description": "Уменьшает жажду льва на 55",
        "price": 25,
        "category": "Еда"
    },
    "bench": {
        "name": "Скамейка",
        "description": "Повышает доход посетителей",
        "price": 180,
        "category": "Декор"
    },
    "tree": {
        "name": "Дерево",
        "description": "Повышает комфорт и привлекательность",
        "price": 140,
        "category": "Декор"
    },
    "fountain": {
        "name": "Фонтан",
        "description": "Украшает территорию и повышает комфорт",
        "price": 300,
        "category": "Декор"
    },
    "flowers": {
        "name": "Цветочная клумба",
        "description": "Привлекает новых посетителей",
        "price": 260,
        "category": "Декор"
    },
    "bin": {
        "name": "Урна",
        "description": "Повышает комфорт территории",
        "price": 150,
        "category": "Декор"
    },
    "ticket_office": {
        "name": "Касса",
        "description": "Приносит дополнительный доход",
        "price": 750,
        "category": "Бизнес"
    },
    "advertising": {
        "name": "Реклама",
        "description": "Привлекает посетителей",
        "price": 600,
        "category": "Бизнес"
    },
    "caretaker": {
        "name": "Смотритель",
        "description": "Помогает поддерживать льва",
        "price": 1200,
        "category": "Персонал"
    },
    "lamp": {"name": "Фонарный столб", "description": "+4% к привлекательности зоопарка", "price": 220, "category": "Декор"},
    "statue": {"name": "Садовая статуя", "description": "+5% к доходу посетителей", "price": 450, "category": "Декор"},
    "gazebo": {"name": "Беседка", "description": "+8% к доходу посетителей", "price": 850, "category": "Декор"},
    "playground": {"name": "Детская площадка", "description": "Привлекает больше семей", "price": 1100, "category": "Декор"},
    "sign": {"name": "Информационный стенд", "description": "Повышает интерес посетителей", "price": 300, "category": "Декор"},
    "pond": {"name": "Маленький пруд", "description": "Повышает комфорт территории", "price": 650, "category": "Декор"},
    "rose_garden": {"name": "Розарий", "description": "Красивый сад для посетителей", "price": 900, "category": "Декор"},
    "sculpture": {"name": "Скульптурная композиция", "description": "Заметно повышает престиж", "price": 1500, "category": "Декор"},
    "lighting": {"name": "Подсветка дорожек", "description": "Повышает вечернюю привлекательность", "price": 1250, "category": "Декор"},
    "premium_food": {"name": "Премиальный корм", "description": "Сильно уменьшает голод льва", "price": 180, "category": "Еда"},
    "fish": {"name": "Свежая рыба", "description": "Уменьшает голод льва на 30", "price": 95, "category": "Еда"},
    "vitamins": {"name": "Витаминный комплекс", "description": "Восстанавливает здоровье льва", "price": 240, "category": "Еда"},
    "large_water": {"name": "Большая бутыль воды", "description": "Уменьшает жажду льва на 85", "price": 65, "category": "Еда"},
    "cafe": {"name": "Кафе", "description": "+15% к доходу посетителей", "price": 2200, "category": "Бизнес"},
    "souvenir_shop": {"name": "Сувенирная лавка", "description": "Приносит дополнительный доход", "price": 1800, "category": "Бизнес"},
    "food_stall": {"name": "Точка с едой", "description": "Увеличивает траты посетителей", "price": 1400, "category": "Бизнес"},
    "parking": {"name": "Автостоянка", "description": "Привлекает новых посетителей", "price": 2600, "category": "Бизнес"},
    "vip_tickets": {"name": "VIP-билеты", "description": "Увеличивают доход касс", "price": 3200, "category": "Бизнес"},
    "guided_tours": {"name": "Экскурсионная программа", "description": "Повышает доход и популярность", "price": 2100, "category": "Бизнес"},
    "online_ads": {"name": "Интернет-реклама", "description": "Регулярно приводит посетителей", "price": 1700, "category": "Бизнес"},
    "veterinarian": {"name": "Ветеринар", "description": "Постепенно восстанавливает здоровье льва", "price": 1900, "category": "Персонал"},
    "cleaners": {"name": "Команда уборщиков", "description": "Повышает комфорт и престиж", "price": 1300, "category": "Персонал"},
    "guides": {"name": "Экскурсоводы", "description": "Повышают доход посетителей", "price": 1600, "category": "Персонал"},
    "security": {"name": "Охрана", "description": "Снижает ежедневные расходы на порядок", "price": 1450, "category": "Персонал"},
    "marketing": {"name": "Маркетолог", "description": "Увеличивает поток посетителей", "price": 2300, "category": "Персонал"},
    "manager": {"name": "Управляющий", "description": "Повышает эффективность зоопарка", "price": 4200, "category": "Персонал"}
}


# ============================================================
# ИСКЛЮЧЕНИЕ: НУЛЕВОЙ БАЛАНС
# ============================================================

class BalanceDepleted(Exception):
    """Сигнализирует, что баланс зоопарка достиг нуля или ушёл в минус."""
    pass


# ============================================================
# ЗООПАРК
# ============================================================

class Zoo:
    def __init__(self):
        self.money = 500
        self.day = 1
        self.day_progress = 0.0

        self.income = 0
        self.expenses = 0
        self.daily_income = 0
        self.daily_expenses = 0

        self.paused = False
        self.speed = 1

        self.message = "Добро пожаловать в ZOO PARK!"
        self.message_timer = 5

        self.player_x = 240
        self.player_y = 430
        self.player_speed = 230

        self.inventory = {
            "rabbit_meat": 0,
            "cow_meat": 0,
            "water_bucket": 0
        }

        self.lion = Animal(
            "Лев", "Лев", 240, 245, (215, 155, 75)
        )
        self.rabbit = Animal(
            "Кролик", "Кролик", 590, 245, (195, 185, 170)
        )
        self.cow = Animal(
            "Корова", "Корова", 450, 475, (125, 135, 145)
        )

        self.animals = [self.lion, self.rabbit, self.cow]

        self.rabbit_respawn = 0.0
        self.cow_respawn = 0.0

        self.visitors = [
            Visitor(220, 550),
            Visitor(600, 500)
        ]

        self.fountain = False
        self.fountain_animation = 0.0

        self.trees = []
        self.benches = []
        self.flowerbeds = []
        self.bins = []

        self.aviary_level = 0
        self.ticket_office = 0
        self.advertising = 0
        self.caretaker = 0
        self.upgrades = {}
        self.bankrupt_popup = False
        self.bankruptcy_warning_shown = False

        self.visitor_spawn_timer = 0

        self.shop_open = False
        self.shop_category = "Все"
        self.shop_scroll = 0

        self.buttons = []
        self.create_buttons()

        self.load_game()

    # --------------------------------------------------------
    # КНОПКИ
    # --------------------------------------------------------

    def create_buttons(self):
        self.buttons = [
            Button(
                (835, 184, 350, 36),
                "Собрать деньги",
                self.collect_money,
                "E", (55, 105, 80)
            ),
            Button(
                (835, 226, 350, 36),
                "Получить мясо",
                self.hunt,
                "R", (115, 75, 65)
            ),
            Button(
                (835, 268, 350, 36),
                "Набрать воду",
                self.collect_water,
                "G", (55, 110, 145)
            ),
            Button(
                (835, 310, 350, 36),
                "Напоить льва",
                self.water_lion,
                "T", (55, 90, 120)
            ),
            Button(
                (835, 352, 350, 36),
                "Покормить льва",
                self.feed_lion,
                "F", (100, 90, 55)
            ),
            Button(
                (835, 405, 350, 40),
                "ОТКРЫТЬ МАГАЗИН",
                self.toggle_shop,
                "B", (105, 85, 50)
            ),
            Button(
                (835, 455, 165, 36),
                "Пауза",
                self.toggle_pause,
                "SPACE"
            ),
            Button(
                (1015, 455, 170, 36),
                "Скорость x2",
                self.toggle_speed
            ),
            Button(
                (835, 505, 350, 36),
                "Улучшить вольеры",
                self.upgrade,
                "", (100, 90, 55)
            ),
            Button(
                (835, 555, 350, 36),
                "Сохранить игру",
                self.save_game,
                "", (55, 100, 90)
            )
        ]

    # --------------------------------------------------------
    # УВЕДОМЛЕНИЯ И ПОКУПКИ
    # --------------------------------------------------------

    def notify(self, message):
        self.message = message
        self.message_timer = 3.5

    def purchase(self, price, name):
        if self.money < price:
            self.notify("Недостаточно денег!")
            return False

        self.money -= price
        self.expenses += price
        self.daily_expenses += price

        self.notify(f"Покупка: {name}. Потрачено {price} рублей.")
        return True

    def buy_item(self, item_id):
        if item_id not in SHOP_ITEMS:
            return

        item = SHOP_ITEMS[item_id]
        price = item["price"]

        if item_id == "fountain" and self.fountain:
            self.notify("Фонтан уже построен!")
            return

        if item_id == "ticket_office" and self.ticket_office >= 3:
            self.notify("Достигнут максимум касс!")
            return

        if item_id == "advertising" and self.advertising >= 5:
            self.notify("Достигнут максимум рекламных кампаний!")
            return

        if item_id == "caretaker" and self.caretaker:
            self.notify("Смотритель уже нанят!")
            return

        limits = {"lamp": 8, "statue": 3, "gazebo": 2, "playground": 1,
                  "sign": 4, "pond": 2, "rose_garden": 2, "sculpture": 1,
                  "lighting": 2, "cafe": 2, "souvenir_shop": 3,
                  "food_stall": 3, "parking": 1, "vip_tickets": 3,
                  "guided_tours": 3, "online_ads": 5, "veterinarian": 1,
                  "cleaners": 3, "guides": 5, "security": 1,
                  "marketing": 2, "manager": 1}
        if item_id in limits and self.upgrades.get(item_id, 0) >= limits[item_id]:
            self.notify("Достигнут лимит этой покупки!")
            return

        if item_id in ("tree", "bench", "flowers", "bin"):
            if not self.has_building_space(item_id):
                self.notify("Для этой постройки нет места!")
                return

        if not self.purchase(price, item["name"]):
            return

        if item_id in self.inventory:
            self.inventory[item_id] += 1

        elif item_id == "fountain":
            self.fountain = True

        elif item_id in ("tree", "bench", "flowers", "bin"):
            self.add_building(item_id)

        elif item_id == "ticket_office":
            self.ticket_office += 1

        elif item_id == "advertising":
            self.advertising += 1
            self.spawn_visitors(1)

        elif item_id == "caretaker":
            self.caretaker = 1

        elif item_id == "premium_food":
            self.lion.hunger = clamp(self.lion.hunger - 65)
            self.lion.health = clamp(self.lion.health + 8)
        elif item_id == "fish":
            self.lion.hunger = clamp(self.lion.hunger - 30)
            self.lion.health = clamp(self.lion.health + 3)
        elif item_id == "vitamins":
            self.lion.health = clamp(self.lion.health + 35)
            self.lion.happiness = clamp(self.lion.happiness + 10)
        elif item_id == "large_water":
            self.lion.thirst = clamp(self.lion.thirst - 85)
        else:
            self.upgrades[item_id] = self.upgrades.get(item_id, 0) + 1

    def has_building_space(self, item_id):
        positions = {
            "tree": [
                (105, 195), (720, 195), (110, 610),
                (735, 610), (385, 610), (760, 390)
            ],
            "bench": [
                (190, 610), (340, 610),
                (660, 610), (700, 540)
            ],
            "flowers": [
                (150, 350), (350, 350),
                (690, 350), (740, 600)
            ],
            "bin": [
                (260, 610), (520, 610),
                (740, 480), (100, 480)
            ]
        }

        used = {
            "tree": self.trees,
            "bench": self.benches,
            "flowers": self.flowerbeds,
            "bin": self.bins
        }

        return len(used[item_id]) < len(positions[item_id])

    def add_building(self, item_id):
        positions = {
            "tree": [
                (105, 195), (720, 195), (110, 610),
                (735, 610), (385, 610), (760, 390)
            ],
            "bench": [
                (190, 610), (340, 610),
                (660, 610), (700, 540)
            ],
            "flowers": [
                (150, 350), (350, 350),
                (690, 350), (740, 600)
            ],
            "bin": [
                (260, 610), (520, 610),
                (740, 480), (100, 480)
            ]
        }

        used = {
            "tree": self.trees,
            "bench": self.benches,
            "flowers": self.flowerbeds,
            "bin": self.bins
        }

        available = [
            p for p in positions[item_id]
            if p not in used[item_id]
        ]

        if available:
            used[item_id].append(random.choice(available))

    # --------------------------------------------------------
    # МАГАЗИН
    # --------------------------------------------------------

    def toggle_shop(self):
        self.shop_open = not self.shop_open
        self.shop_scroll = 0

    def visible_shop_items(self):
        return [
            (item_id, item)
            for item_id, item in SHOP_ITEMS.items()
            if self.shop_category == "Все"
            or item["category"] == self.shop_category
        ]

    def draw_shop(self, surface):
        surface.blit(SHOP_OVERLAY, (0, 0))

        panel = pygame.Rect(170, 75, 895, 650)
        rounded_rect(surface, PANEL, panel, 18, BORDER)

        draw_text(
            surface, "МАГАЗИН ZOO PARK",
            205, 95, TITLE, GOLD
        )

        draw_text(
            surface, f"Баланс: {int(self.money)} руб.",
            820, 110, FONT, GOLD
        )

        categories = [
            "Все", "Еда", "Декор", "Бизнес", "Персонал"
        ]

        for index, category in enumerate(categories):
            rect = pygame.Rect(205 + index * 158, 155, 145, 34)
            color = (
                (105, 125, 85)
                if category == self.shop_category
                else LIGHT_PANEL
            )

            rounded_rect(surface, color, rect, 7)
            centered_text(surface, category, rect, SMALL)

        visible = self.visible_shop_items()

        clip_rect = pygame.Rect(195, 205, 845, 430)
        surface.set_clip(clip_rect)

        for index, (item_id, item) in enumerate(visible):
            y = 210 + index * 74 - self.shop_scroll

            if y < 195 or y > 650:
                continue

            rect = pygame.Rect(205, y, 825, 68)
            rounded_rect(surface, LIGHT_PANEL, rect, 9, BORDER)

            draw_text(
                surface, item["name"],
                222, y + 9, FONT, WHITE
            )

            draw_text(
                surface, item["description"],
                222, y + 37, SMALL, MUTED
            )

            draw_text(
                surface, f"{item['price']} руб.",
                760, y + 22, FONT, GOLD
            )

            buy_rect = pygame.Rect(900, y + 14, 110, 40)
            rounded_rect(surface, (65, 115, 80), buy_rect, 8)
            centered_text(surface, "КУПИТЬ", buy_rect, SMALL)

        surface.set_clip(None)

        close_rect = pygame.Rect(1000, 87, 38, 38)
        rounded_rect(surface, (125, 65, 60), close_rect, 8)
        centered_text(surface, "X", close_rect, FONT)

        draw_text(
            surface,
            "Покупки применяются сразу. Декор появляется на территории.",
            205, 680, SMALL, MUTED
        )

        # Индикатор прокрутки
        total_height = len(visible) * 74
        if total_height > 430:
            track = pygame.Rect(1030, 210, 7, 420)
            rounded_rect(surface, DARK, track, 4)

            thumb_height = max(35, int(420 * 430 / total_height))
            max_scroll = total_height - 430
            thumb_y = 210 + int(
                (self.shop_scroll / max_scroll)
                * (420 - thumb_height)
            )

            rounded_rect(
                surface, GOLD,
                pygame.Rect(1030, thumb_y, 7, thumb_height),
                4
            )

    def handle_shop_click(self, position):
        if pygame.Rect(1000, 87, 38, 38).collidepoint(position):
            self.shop_open = False
            return True

        categories = [
            "Все", "Еда", "Декор", "Бизнес", "Персонал"
        ]

        for index, category in enumerate(categories):
            rect = pygame.Rect(205 + index * 158, 155, 145, 34)

            if rect.collidepoint(position):
                self.shop_category = category
                self.shop_scroll = 0
                return True

        for index, (item_id, item) in enumerate(
            self.visible_shop_items()
        ):
            y = 210 + index * 74 - self.shop_scroll
            buy_rect = pygame.Rect(900, y + 14, 110, 40)

            if buy_rect.collidepoint(position):
                self.buy_item(item_id)
                return True

        return True

    # --------------------------------------------------------
    # ВОДА И ЖИВОТНЫЕ
    # --------------------------------------------------------

    def collect_water(self):
        # Водоём расположен в центре зоны (542, 540).
        dx = self.player_x - 542
        dy = self.player_y - 540

        if dx * dx + dy * dy > 105 ** 2:
            self.notify("Подойдите к водоёму, чтобы набрать воду!")
            return

        self.inventory["water_bucket"] += 1

        self.notify(
            f"Вода набрана! В инвентаре: "
            f"{self.inventory['water_bucket']}"
        )

    def hunt(self):
        available = [
            animal for animal in (self.rabbit, self.cow)
            if animal in self.animals
        ]

        if not available:
            self.notify("Животные пока восстанавливаются.")
            return

        target = min(
            available,
            key=lambda animal: (
                (animal.x - self.player_x) ** 2
                + (animal.y - self.player_y) ** 2
            )
        )

        distance_sq = (
            (target.x - self.player_x) ** 2
            + (target.y - self.player_y) ** 2
        )

        if distance_sq > 150 ** 2:
            self.notify("Подойдите ближе к животному!")
            return

        self.animals.remove(target)

        if target == self.rabbit:
            self.inventory["rabbit_meat"] += 1
            self.rabbit_respawn = RESPAWN_TIME
            self.notify("Получено мясо кролика. Возвращение через 8 секунд.")

        else:
            self.inventory["cow_meat"] += 2
            self.cow_respawn = RESPAWN_TIME
            self.notify("Получено 2 мяса коровы. Возвращение через 8 секунд.")

    def feed_lion(self):
        if self.inventory["rabbit_meat"] > 0:
            self.inventory["rabbit_meat"] -= 1
            self.lion.hunger = clamp(self.lion.hunger - 35)
            self.lion.health = clamp(self.lion.health + 3)
            self.notify("Лев съел мясо кролика.")

        elif self.inventory["cow_meat"] > 0:
            self.inventory["cow_meat"] -= 1
            self.lion.hunger = clamp(self.lion.hunger - 45)
            self.lion.health = clamp(self.lion.health + 5)
            self.notify("Лев съел мясо коровы.")

        else:
            self.notify("Нет мяса! Купите его или отправляйтесь на охоту.")

    def water_lion(self):
        if self.inventory["water_bucket"] <= 0:
            self.notify("Нет воды! Наберите её у водоёма или купите.")
            return

        self.inventory["water_bucket"] -= 1
        self.lion.thirst = clamp(self.lion.thirst - 55)
        self.notify("Лев напоен. Одна единица воды потрачена.")

    def update_animals(self, dt):
        comfort = (
            0.025 * len(self.trees)
            + 0.035 * self.aviary_level
            + (0.04 if self.fountain else 0)
            + self.upgrades.get("pond", 0) * 0.025
            + self.upgrades.get("rose_garden", 0) * 0.035
            + self.upgrades.get("cleaners", 0) * 0.025
        )

        self.lion.update(
            dt,
            comfort=comfort,
            caretaker=bool(self.caretaker or self.upgrades.get("veterinarian", 0))
        )
        if self.upgrades.get("veterinarian", 0):
            self.lion.health = clamp(self.lion.health + 0.12 * dt)
        if self.upgrades.get("cleaners", 0):
            self.lion.happiness = clamp(self.lion.happiness + 0.04 * self.upgrades["cleaners"] * dt)

        if self.lion.health <= 0:
            self.lion.health = 1
            self.notify("Льву требуется срочная помощь!")

    # --------------------------------------------------------
    # ЭКОНОМИКА
    # --------------------------------------------------------

    def income_multiplier(self):
        return (
            1.0
            + len(self.benches) * 0.08
            + len(self.flowerbeds) * 0.04
            + self.aviary_level * 0.05
            + self.ticket_office * 0.12
            + self.advertising * 0.06
            + self.upgrades.get("statue", 0) * 0.05
            + self.upgrades.get("gazebo", 0) * 0.08
            + self.upgrades.get("cafe", 0) * 0.15
            + self.upgrades.get("souvenir_shop", 0) * 0.10
            + self.upgrades.get("food_stall", 0) * 0.09
            + self.upgrades.get("vip_tickets", 0) * 0.12
            + self.upgrades.get("guided_tours", 0) * 0.10
            + self.upgrades.get("guides", 0) * 0.07
            + self.upgrades.get("manager", 0) * 0.20
        )

    def collect_money(self):
        collected = 0

        for visitor in self.visitors:
            amount = int(visitor.money)
            collected += amount
            visitor.money -= amount

        if collected:
            self.money += collected
            self.income += collected
            self.daily_income += collected
            self.notify(f"Собрано {collected} рублей!")
        else:
            self.notify("Посетители ещё не накопили деньги.")

    def spawn_visitors(self, amount):
        for _ in range(amount):
            if len(self.visitors) < 18:
                self.visitors.append(
                    Visitor(
                        random.randint(80, 760),
                        random.randint(450, 630)
                    )
                )

    def update_visitors(self, dt):
        multiplier = self.income_multiplier()

        for visitor in self.visitors:
            visitor.update(dt, multiplier)

        attraction = (
            len(self.flowerbeds) * 0.15
            + self.advertising * 0.3
            + self.ticket_office * 0.05
            + self.upgrades.get("playground", 0) * 0.35
            + self.upgrades.get("parking", 0) * 0.25
            + self.upgrades.get("online_ads", 0) * 0.18
            + self.upgrades.get("marketing", 0) * 0.25
            + self.upgrades.get("sign", 0) * 0.04
            + self.upgrades.get("lamp", 0) * 0.04
            + self.upgrades.get("pond", 0) * 0.08
            + self.upgrades.get("rose_garden", 0) * 0.12
            + self.upgrades.get("sculpture", 0) * 0.15
            + self.upgrades.get("lighting", 0) * 0.10
        )

        self.visitor_spawn_timer += dt
        spawn_delay = max(18, 38 - attraction * 3)

        if self.visitor_spawn_timer >= spawn_delay:
            self.visitor_spawn_timer = 0

            if len(self.visitors) < 12:
                self.spawn_visitors(1)

        passive_rate = (self.ticket_office * 0.65
                        + self.upgrades.get("souvenir_shop", 0) * 0.45
                        + self.upgrades.get("cafe", 0) * 0.55
                        + self.upgrades.get("food_stall", 0) * 0.35
                        + self.upgrades.get("vip_tickets", 0) * 0.40
                        + self.upgrades.get("manager", 0) * 0.50)
        if passive_rate:
            passive = passive_rate * dt
            self.money += passive
            self.income += passive
            self.daily_income += passive

    # --------------------------------------------------------
    # УЛУЧШЕНИЯ
    # --------------------------------------------------------

    def upgrade(self):
        price = 100 + self.aviary_level * 75

        if self.purchase(price, "улучшение вольеров"):
            self.aviary_level += 1
            self.lion.happiness = clamp(self.lion.happiness + 15)
            self.lion.health = clamp(self.lion.health + 5)

            self.notify(
                f"Вольеры улучшены до уровня {self.aviary_level}!"
            )

    # --------------------------------------------------------
    # ВРЕМЯ И РЕСПАВН
    # --------------------------------------------------------

    def toggle_pause(self):
        self.paused = not self.paused
        self.notify(
            "Игра приостановлена."
            if self.paused else "Игра продолжается."
        )

    def toggle_speed(self):
        self.speed = 1 if self.speed == 2 else 2
        self.notify(f"Скорость игры: x{self.speed}")

    def new_day(self):
        self.day += 1

        tax = max(3, 18 + self.ticket_office * 5 + self.caretaker * 18 - self.upgrades.get("security", 0) * 7)
        self.money -= tax
        self.expenses += tax
        self.daily_expenses += tax

        self.notify(
            f"Наступил день {self.day}. "
            f"Расходы на обслуживание: {tax} руб."
        )

        self.daily_income = 0
        self.daily_expenses = 0

    def update_respawns(self, dt):
        if self.rabbit_respawn > 0:
            self.rabbit_respawn -= dt

            if self.rabbit_respawn <= 0:
                self.rabbit_respawn = 0
                self.rabbit.hunger = 20
                self.rabbit.thirst = 20
                self.rabbit.health = 100
                self.animals.append(self.rabbit)
                self.notify("Кролик вернулся в зоопарк!")

        if self.cow_respawn > 0:
            self.cow_respawn -= dt

            if self.cow_respawn <= 0:
                self.cow_respawn = 0
                self.cow.hunger = 20
                self.cow.thirst = 20
                self.cow.health = 100
                self.animals.append(self.cow)
                self.notify("Корова вернулась в зоопарк!")

    def update(self, dt):
        if self.paused or self.shop_open or self.bankrupt_popup:
            return

        dt *= self.speed

        self.day_progress += dt
        self.fountain_animation += dt
        self.message_timer = max(0, self.message_timer - dt)

        self.update_animals(dt)
        self.update_visitors(dt)
        self.update_respawns(dt)

        while self.day_progress >= DAY_LENGTH:
            self.day_progress -= DAY_LENGTH
            self.new_day()

        if self.money > 0:
            self.bankruptcy_warning_shown = False
        elif not self.bankruptcy_warning_shown:
            raise BalanceDepleted("Баланс зоопарка достиг нуля")

    # --------------------------------------------------------
    # СОХРАНЕНИЕ
    # --------------------------------------------------------

    def save_game(self):
        data = {
            "money": self.money,
            "day": self.day,
            "day_progress": self.day_progress,
            "income": self.income,
            "expenses": self.expenses,
            "inventory": self.inventory,
            "lion": {
                "hunger": self.lion.hunger,
                "thirst": self.lion.thirst,
                "health": self.lion.health,
                "happiness": self.lion.happiness
            },
            "rabbit_respawn": self.rabbit_respawn,
            "cow_respawn": self.cow_respawn,
            "fountain": self.fountain,
            "trees": self.trees,
            "benches": self.benches,
            "flowerbeds": self.flowerbeds,
            "bins": self.bins,
            "aviary_level": self.aviary_level,
            "ticket_office": self.ticket_office,
            "advertising": self.advertising,
            "caretaker": self.caretaker,
            "upgrades": self.upgrades,
            "visitors": [
                {
                    "x": v.x,
                    "y": v.y,
                    "money": v.money
                }
                for v in self.visitors
            ]
        }

        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=4)

            self.notify("Игра успешно сохранена!")

        except (OSError, TypeError) as error:
            self.notify(f"Ошибка сохранения: {error}")

    def load_game(self):
        if not os.path.exists(SAVE_FILE):
            return

        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)

            self.money = data.get("money", self.money)
            self.day = data.get("day", self.day)
            self.day_progress = data.get(
                "day_progress", self.day_progress
            )
            self.income = data.get("income", self.income)
            self.expenses = data.get("expenses", self.expenses)

            self.inventory.update(data.get("inventory", {}))

            lion_data = data.get("lion", {})
            self.lion.hunger = lion_data.get("hunger", 20)
            self.lion.thirst = lion_data.get("thirst", 20)
            self.lion.health = lion_data.get("health", 100)
            self.lion.happiness = lion_data.get("happiness", 75)

            self.rabbit_respawn = data.get("rabbit_respawn", 0)
            self.cow_respawn = data.get("cow_respawn", 0)

            self.fountain = data.get("fountain", False)
            self.trees = data.get("trees", [])
            self.benches = data.get("benches", [])
            self.flowerbeds = data.get("flowerbeds", [])
            self.bins = data.get("bins", [])

            self.aviary_level = data.get("aviary_level", 0)
            self.ticket_office = data.get("ticket_office", 0)
            self.advertising = data.get("advertising", 0)
            self.caretaker = data.get("caretaker", 0)

            saved_visitors = data.get("visitors", [])

            if saved_visitors:
                self.visitors = []

                for visitor_data in saved_visitors[:12]:
                    visitor = Visitor(
                        visitor_data["x"],
                        visitor_data["y"]
                    )
                    visitor.money = visitor_data.get("money", 0)
                    self.visitors.append(visitor)

            self.animals = [self.lion]

            if self.rabbit_respawn <= 0:
                self.animals.append(self.rabbit)

            if self.cow_respawn <= 0:
                self.animals.append(self.cow)

            self.notify("Сохранение загружено!")

        except (OSError, ValueError, KeyError, TypeError):
            self.notify("Не удалось загрузить сохранение.")

    # --------------------------------------------------------
    # ГРАФИКА ДЕКОРА
    # --------------------------------------------------------

    def draw_tree(self, surface, x, y):
        pygame.draw.rect(
            surface, (100, 65, 35),
            (x - 5, y, 10, 25)
        )
        pygame.draw.circle(
            surface, (35, 105, 55),
            (x, y - 10), 23
        )
        pygame.draw.circle(
            surface, (55, 145, 65),
            (x - 10, y - 20), 13
        )

    def draw_bench(self, surface, x, y):
        pygame.draw.rect(
            surface, (120, 75, 40),
            (x - 23, y - 9, 46, 10)
        )
        pygame.draw.rect(
            surface, (145, 95, 50),
            (x - 23, y + 2, 46, 6)
        )
        pygame.draw.line(
            surface, (65, 50, 40),
            (x - 15, y + 8), (x - 15, y + 18), 4
        )
        pygame.draw.line(
            surface, (65, 50, 40),
            (x + 15, y + 8), (x + 15, y + 18), 4
        )

    def draw_fountain(self, surface):
        x, y = 565, 555

        pygame.draw.ellipse(
            surface, (65, 130, 180),
            (x - 55, y - 17, 110, 38)
        )
        pygame.draw.ellipse(
            surface, (170, 215, 230),
            (x - 55, y - 17, 110, 38), 3
        )
        pygame.draw.rect(
            surface, (145, 155, 165),
            (x - 10, y - 47, 20, 35)
        )
        pygame.draw.circle(
            surface, (185, 205, 220),
            (x, y - 48), 13
        )

        for side in (-1, 1):
            phase = self.fountain_animation * 3 + side
            water_y = y - 48 - abs(math.sin(phase)) * 20

            pygame.draw.line(
                surface, BLUE,
                (x, y - 48),
                (x + side * 19, int(water_y)),
                3
            )

        pygame.draw.circle(
            surface, (205, 230, 240),
            (x, y - 48), 4
        )

        draw_text(surface, "ФОНТАН", x - 28, y + 24, SMALL)

    def draw_flowerbed(self, surface, x, y):
        pygame.draw.ellipse(
            surface, (95, 75, 45),
            (x - 24, y - 10, 48, 22)
        )

        for dx, dy, color in [
            (-12, -5, (230, 100, 115)),
            (0, -10, (245, 205, 90)),
            (12, -5, (180, 125, 210)),
            (-5, 2, (240, 145, 85)),
            (10, 4, (225, 205, 120))
        ]:
            pygame.draw.circle(
                surface, color,
                (x + dx, y + dy), 5
            )

    def draw_bin(self, surface, x, y):
        pygame.draw.rect(
            surface, (75, 115, 110),
            (x - 9, y - 14, 18, 27),
            border_radius=3
        )
        pygame.draw.rect(
            surface, (110, 150, 140),
            (x - 11, y - 17, 22, 5),
            border_radius=2
        )

    # --------------------------------------------------------
    # ТЕРРИТОРИЯ
    # --------------------------------------------------------

    def draw_territory(self, surface):
        pygame.draw.rect(
            surface, (73, 112, 76),
            (20, 120, 780, 555),
            border_radius=20
        )

        pygame.draw.rect(
            surface, (105, 145, 95),
            (35, 135, 750, 525),
            3, border_radius=18
        )

        # Дорожки
        pygame.draw.rect(
            surface, (150, 135, 100),
            (420, 380, 45, 260),
            border_radius=15
        )

        pygame.draw.rect(
            surface, (150, 135, 100),
            (300, 475, 400, 35),
            border_radius=15
        )

        # Вольеры
        pygame.draw.rect(
            surface, (120, 150, 105),
            (65, 150, 350, 220),
            3, border_radius=15
        )

        pygame.draw.rect(
            surface, (120, 150, 105),
            (435, 150, 335, 220),
            3, border_radius=15
        )

        pygame.draw.rect(
            surface, (120, 150, 105),
            (65, 390, 705, 250),
            3, border_radius=15
        )

        draw_text(surface, "ВОЛЬЕР ЛЬВА", 80, 160, SMALL)
        draw_text(surface, "ЗОНА КРОЛИКА", 450, 160, SMALL)
        draw_text(surface, "ФЕРМА", 80, 400, SMALL)

        # Водоём
        pygame.draw.ellipse(
            surface, (55, 130, 175),
            (485, 515, 115, 50)
        )
        pygame.draw.ellipse(
            surface, (155, 205, 225),
            (485, 515, 115, 50), 3
        )
        draw_text(surface, "ВОДОЁМ", 505, 530, SMALL)

        for x, y in self.trees:
            self.draw_tree(surface, x, y)

        for x, y in self.benches:
            self.draw_bench(surface, x, y)

        for x, y in self.flowerbeds:
            self.draw_flowerbed(surface, x, y)

        for x, y in self.bins:
            self.draw_bin(surface, x, y)

        if self.fountain:
            self.draw_fountain(surface)

        for animal in self.animals:
            animal.draw(surface)

        self.draw_lion_status(surface)

        for visitor in self.visitors:
            visitor.draw(surface)

        # Игрок
        pygame.draw.circle(
            surface, (45, 75, 170),
            (int(self.player_x), int(self.player_y)), 13
        )
        pygame.draw.circle(
            surface, (240, 190, 145),
            (int(self.player_x), int(self.player_y) - 16), 8
        )

    def draw_lion_status(self, surface):
        x, y = 135, 294
        rect = pygame.Rect(x, y, 210, 66)

        rounded_rect(surface, (30, 43, 42), rect, 8, BORDER)

        draw_text(
            surface, "СОСТОЯНИЕ ЛЬВА",
            x + 9, y + 5, TINY, GOLD
        )

        draw_text(surface, "Здоровье", x + 9, y + 21, TINY)
        draw_bar(
            surface, x + 85, y + 24, 112,
            self.lion.health,
            status_color(self.lion.health), 7
        )

        draw_text(surface, "Голод", x + 9, y + 37, TINY)
        draw_bar(
            surface, x + 85, y + 40, 112,
            100 - self.lion.hunger,
            status_color(100 - self.lion.hunger), 7
        )

        draw_text(surface, "Жажда", x + 9, y + 51, TINY)
        draw_bar(
            surface, x + 85, y + 54, 112,
            100 - self.lion.thirst,
            status_color(100 - self.lion.thirst), 7
        )

    # --------------------------------------------------------
    # ВЕРХНЯЯ ПАНЕЛЬ
    # --------------------------------------------------------

    def draw_top(self, surface):
        pygame.draw.rect(surface, DARK, (0, 0, WIDTH, 105))

        draw_text(surface, "ZOO PARK", 25, 12, BIG, GOLD)
        draw_text(surface, f"День {self.day}", 270, 18)
        draw_text(surface, f"{int(self.money)} руб.", 390, 18, FONT, GOLD)
        draw_text(surface, f"+{int(self.income)}", 570, 18, FONT, GREEN)
        draw_text(surface, f"-{int(self.expenses)}", 680, 18, FONT, RED)

        draw_text(
            surface, f"Посетители: {len(self.visitors)}",
            805, 18, FONT, WHITE
        )

        draw_text(surface, "ИНВЕНТАРЬ", 25, 61, SMALL, GOLD)

        draw_text(
            surface,
            f"Мясо кролика: {self.inventory['rabbit_meat']}",
            145, 59, SMALL
        )

        draw_text(
            surface,
            f"Мясо коровы: {self.inventory['cow_meat']}",
            365, 59, SMALL
        )

        draw_text(
            surface,
            f"Вода: {self.inventory['water_bucket']}",
            565, 59, SMALL, BLUE
        )

        draw_text(
            surface, f"Вольеры: ур. {self.aviary_level}",
            730, 59, SMALL
        )

        draw_text(
            surface, f"Кассы: {self.ticket_office}",
            890, 59, SMALL
        )

        pygame.draw.rect(
            surface, (65, 75, 75),
            (25, 91, 760, 4),
            border_radius=3
        )

        progress = self.day_progress / DAY_LENGTH

        pygame.draw.rect(
            surface, GOLD,
            (25, 91, int(760 * progress), 4),
            border_radius=3
        )

    # --------------------------------------------------------
    # ПРАВАЯ ПАНЕЛЬ
    # --------------------------------------------------------

    def draw_panel(self, surface):
        pygame.draw.rect(
            surface, PANEL,
            (815, 120, 399, 555),
            border_radius=17
        )

        draw_text(surface, "УПРАВЛЕНИЕ", 835, 135, BIG)
        draw_text(surface, "ДЕЙСТВИЯ", 835, 160, SMALL, GOLD)

        for button in self.buttons:
            button.draw(surface)

        rounded_rect(
            surface, LIGHT_PANEL,
            pygame.Rect(835, 600, 350, 58),
            9, BORDER
        )

        draw_text(
            surface, "ПОКАЗАТЕЛИ ЗООПАРКА",
            850, 605, SMALL, GOLD
        )

        draw_text(
            surface,
            f"Доход посетителей: x{self.income_multiplier():.2f}",
            850, 625, SMALL
        )

        draw_text(
            surface,
            f"Декор: {len(self.trees) + len(self.benches) + len(self.flowerbeds) + len(self.bins)} объектов",
            850, 642, TINY
        )

    # --------------------------------------------------------
    # ОБЩАЯ ОТРИСОВКА
    # --------------------------------------------------------

    def draw(self, surface):
        surface.fill((27, 39, 39))

        self.draw_top(surface)
        self.draw_territory(surface)
        self.draw_panel(surface)

        pygame.draw.rect(
            surface, DARK,
            (20, 690, 1194, 34),
            border_radius=8
        )

        status = (
            self.message
            if self.message_timer > 0
            else (
                "WASD — движение | E — деньги | R — мясо | "
                "G — набрать воду | F — кормить | T — напоить | "
                "B — магазин | SPACE — пауза"
            )
        )

        draw_text(surface, status, 32, 698, SMALL, WHITE)

        if self.shop_open:
            self.draw_shop(surface)

        if self.bankrupt_popup:
            surface.blit(PAUSE_OVERLAY, (0, 0))
            popup = pygame.Rect(365, 285, 505, 220)
            rounded_rect(surface, PANEL, popup, 18, GOLD)
            centered_text(surface, "БАЛАНС ИСЧЕРПАН", pygame.Rect(385, 310, 465, 48), TITLE, GOLD)
            centered_text(surface, "На счету зоопарка 0 рублей или меньше.", pygame.Rect(390, 370, 455, 30), FONT)
            centered_text(surface, "Соберите доход или сократите расходы.", pygame.Rect(390, 405, 455, 28), SMALL, MUTED)
            ok_rect = pygame.Rect(535, 445, 165, 42)
            rounded_rect(surface, (75, 125, 85), ok_rect, 9, BORDER)
            centered_text(surface, "ПОНЯТНО", ok_rect, FONT)

        if self.paused and not self.shop_open and not self.bankrupt_popup:
            surface.blit(PAUSE_OVERLAY, (0, 0))

            pause_rect = pygame.Rect(470, 340, 295, 100)
            rounded_rect(surface, PANEL, pause_rect, 15, GOLD)

            centered_text(
                surface, "ПАУЗА",
                pygame.Rect(470, 350, 295, 50),
                TITLE, GOLD
            )

            centered_text(
                surface, "Нажмите SPACE для продолжения",
                pygame.Rect(470, 400, 295, 25),
                SMALL
            )


# ============================================================
# ГЛАВНЫЙ ЦИКЛ
# ============================================================

def main():
    zoo = Zoo()
    running = True

    while running:
        dt = min(clock.tick(FPS) / 1000, 0.05)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                zoo.save_game()
                running = False

            elif event.type == pygame.KEYDOWN:
                if zoo.bankrupt_popup:
                    if event.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_ESCAPE):
                        zoo.bankrupt_popup = False
                        zoo.paused = False
                    continue

                if event.key == pygame.K_ESCAPE:
                    if zoo.shop_open:
                        zoo.shop_open = False
                    else:
                        zoo.save_game()
                        running = False

                elif event.key == pygame.K_SPACE:
                    if not zoo.shop_open:
                        zoo.toggle_pause()

                elif event.key == pygame.K_b:
                    if not zoo.paused:
                        zoo.toggle_shop()

                elif not zoo.shop_open and not zoo.paused:
                    if event.key == pygame.K_e:
                        zoo.collect_money()

                    elif event.key == pygame.K_r:
                        zoo.hunt()

                    elif event.key == pygame.K_g:
                        zoo.collect_water()

                    elif event.key == pygame.K_t:
                        zoo.water_lion()

                    elif event.key == pygame.K_f:
                        zoo.feed_lion()

            elif (
                event.type == pygame.MOUSEBUTTONDOWN
                and event.button == 1
            ):
                if zoo.bankrupt_popup:
                    if pygame.Rect(535, 445, 165, 42).collidepoint(event.pos):
                        zoo.bankrupt_popup = False
                        zoo.paused = False
                elif zoo.shop_open:
                    zoo.handle_shop_click(event.pos)
                elif not zoo.paused:
                    for button in zoo.buttons:
                        if button.click(event.pos):
                            break

            elif event.type == pygame.MOUSEWHEEL:
                if zoo.shop_open:
                    max_scroll = max(
                        0,
                        len(zoo.visible_shop_items()) * 78 - 430
                    )

                    zoo.shop_scroll = max(
                        0,
                        min(
                            max_scroll,
                            zoo.shop_scroll - event.y * 45
                        )
                    )

        keys = pygame.key.get_pressed()

        if not zoo.paused and not zoo.shop_open:
            dx = 0
            dy = 0

            if keys[pygame.K_w]:
                dy -= 1
            if keys[pygame.K_s]:
                dy += 1
            if keys[pygame.K_a]:
                dx -= 1
            if keys[pygame.K_d]:
                dx += 1

            length_sq = dx * dx + dy * dy

            if length_sq:
                inv_length = 1 / math.sqrt(length_sq)

                zoo.player_x += (
                    dx * inv_length * zoo.player_speed * dt
                )

                zoo.player_y += (
                    dy * inv_length * zoo.player_speed * dt
                )

        zoo.player_x = clamp(zoo.player_x, 45, 790)
        zoo.player_y = clamp(zoo.player_y, 145, 650)

        try:
            zoo.update(dt)
        except BalanceDepleted:
            zoo.bankrupt_popup = True
            zoo.bankruptcy_warning_shown = True
            zoo.paused = True
            zoo.notify("Баланс исчерпан!")

        zoo.draw(screen)

        pygame.display.flip()

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
