import random
import os
import time
import json
from enum import Enum

# ============ КОНСТАНТЫ И НАСТРОЙКИ ============
class TileType(Enum):
    EMPTY = " "
    TREE = "🌲"
    BURNING_TREE = "🔥"
    BURNED_TREE = "🪵"
    WATER = "🌊"
    HELICOPTER = "🚁"
    HOSPITAL = "🏥"
    SHOP = "🏪"
    CLOUD = "☁️"
    LIGHTNING = "⚡"

# ============ КЛАСС ИГРОВОГО ПОЛЯ ============
class GameField:
    def __init__(self, width=20, height=15):
        self.width = width
        self.height = height
        self.field = [[TileType.EMPTY for _ in range(width)] for _ in range(height)]
        self.helicopter_pos = [width // 2, height // 2]
        self.generate_rivers()
        self.generate_forest()
        self.generate_special_buildings()
        
    def is_within_bounds(self, x, y):
        """Проверка, находится ли клетка в пределах поля"""
        return 0 <= x < self.width and 0 <= y < self.height
    
    def generate_rivers(self):
        """Генерация рек на поле"""
        num_rivers = random.randint(2, 4)
        for _ in range(num_rivers):
            # Выбираем случайную точку на границе поля
            if random.choice([True, False]):
                # Горизонтальная река
                y = random.randint(0, self.height - 1)
                for x in range(self.width):
                    if random.random() < 0.7:  # 70% chance to place water
                        self.field[y][x] = TileType.WATER
            else:
                # Вертикальная река
                x = random.randint(0, self.width - 1)
                for y in range(self.height):
                    if random.random() < 0.7:
                        self.field[y][x] = TileType.WATER
    
    def generate_forest(self):
        """Генерация деревьев на поле"""
        for y in range(self.height):
            for x in range(self.width):
                if self.field[y][x] == TileType.EMPTY and random.random() < 0.3:
                    self.field[y][x] = TileType.TREE
    
    def generate_special_buildings(self):
        """Генерация госпиталя и магазина"""
        # Госпиталь
        while True:
            x, y = random.randint(0, self.width-1), random.randint(0, self.height-1)
            if self.field[y][x] == TileType.EMPTY:
                self.field[y][x] = TileType.HOSPITAL
                self.hospital_pos = (x, y)
                break
        
        # Магазин
        while True:
            x, y = random.randint(0, self.width-1), random.randint(0, self.height-1)
            if self.field[y][x] == TileType.EMPTY:
                self.field[y][x] = TileType.SHOP
                self.shop_pos = (x, y)
                break
    
    def generate_random_fire(self):
        """Создание случайного пожара"""
        trees_positions = []
        for y in range(self.height):
            for x in range(self.width):
                if self.field[y][x] == TileType.TREE:
                    trees_positions.append((x, y))
        
        if trees_positions:
            x, y = random.choice(trees_positions)
            self.field[y][x] = TileType.BURNING_TREE
            return (x, y)
        return None
    
    def spread_fire(self):
        """Распространение пожара на соседние деревья"""
        new_fires = []
        for y in range(self.height):
            for x in range(self.width):
                if self.field[y][x] == TileType.BURNING_TREE:
                    # Проверяем соседей
                    for dy in [-1, 0, 1]:
                        for dx in [-1, 0, 1]:
                            if dx == 0 and dy == 0:
                                continue
                            nx, ny = x + dx, y + dy
                            if self.is_within_bounds(nx, ny):
                                if self.field[ny][nx] == TileType.TREE and random.random() < 0.3:
                                    new_fires.append((nx, ny))
        
        for x, y in new_fires:
            self.field[y][x] = TileType.BURNING_TREE
    
    def update_burning_trees(self):
        """Обновление состояния горящих деревьев"""
        for y in range(self.height):
            for x in range(self.width):
                if self.field[y][x] == TileType.BURNING_TREE:
                    if random.random() < 0.2:  # 20% шанс сгореть полностью
                        self.field[y][x] = TileType.BURNED_TREE

# ============ КЛАСС ВЕРТОЛЕТА ============
class Helicopter:
    def __init__(self, field):
        self.field = field
        self.x, self.y = field.helicopter_pos
        self.water_tanks = 1
        self.max_water_tanks = 3
        self.water = 0
        self.health = 100
        self.max_health = 100
        self.score = 0
        self.money = 100
    
    def move(self, dx, dy):
        """Перемещение вертолета"""
        new_x, new_y = self.x + dx, self.y + dy
        
        if self.field.is_within_bounds(new_x, new_y):
            self.x, self.y = new_x, new_y
            
            # Проверяем, над чем пролетели
            current_tile = self.field.field[self.y][self.x]
            
            # Набираем воду
            if current_tile == TileType.WATER and self.water < self.water_tanks:
                self.water = self.water_tanks
                return "Забрали воду!"
            
            # Лечение в госпитале
            elif current_tile == TileType.HOSPITAL:
                if self.money >= 50 and self.health < self.max_health:
                    self.health = min(self.max_health, self.health + 30)
                    self.money -= 50
                    return "Восстановили здоровье!"
            
            # Магазин улучшений
            elif current_tile == TileType.SHOP:
                return "Добро пожаловать в магазин!"
            
            return "Переместились"
        return "Не могу выйти за пределы карты!"
    
    def extinguish_fire(self):
        """Тушение пожара"""
        if self.water > 0:
            # Проверяем клетку под вертолетом
            if self.field.field[self.y][self.x] == TileType.BURNING_TREE:
                self.field.field[self.y][self.x] = TileType.TREE
                self.water -= 1
                self.score += 10
                return "Пожар потушен! +10 очков"
            
            # Проверяем соседние клетки
            for dy in [-1, 0, 1]:
                for dx in [-1, 0, 1]:
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = self.x + dx, self.y + dy
                    if self.field.is_within_bounds(nx, ny):
                        if self.field.field[ny][nx] == TileType.BURNING_TREE:
                            self.field.field[ny][nx] = TileType.TREE
                            self.water -= 1
                            self.score += 10
                            return "Пожар потушен! +10 очков"
        
        return "Нет воды или нет пожара рядом!"
    
    def take_damage(self, damage):
        """Получение урона"""
        self.health -= damage
        if self.health <= 0:
            return "Вертолет уничтожен!"
        return f"Получено урона: {damage}"
    
    def buy_upgrade(self, upgrade_type):
        """Покупка улучшений в магазине"""
        if upgrade_type == "water_tank":
            if self.money >= 200 and self.water_tanks < self.max_water_tanks:
                self.water_tanks += 1
                self.money -= 200
                return "Куплен дополнительный резервуар!"
        elif upgrade_type == "health":
            if self.money >= 100:
                self.health = min(self.max_health, self.health + 50)
                self.money -= 100
                return "Куплено лечение!"
        
        return "Недостаточно денег или максимальный уровень!"

# ============ КЛАСС ПОГОДЫ ============
class Weather:
    def __init__(self):
        self.weather_types = ["clear", "rainy", "stormy"]
        self.current_weather = "clear"
        self.change_timer = 0
        self.lightning_positions = []
    
    def update(self):
        """Обновление погоды"""
        self.change_timer += 1
        if self.change_timer >= 10:  # Меняем погоду каждые 10 тиков
            self.change_timer = 0
            if random.random() < 0.3:  # 30% шанс сменить погоду
                self.current_weather = random.choice(self.weather_types)
                
                # Если гроза - генерируем молнии
                if self.current_weather == "stormy":
                    self.generate_lightning()
    
    def generate_lightning(self):
        """Генерация молний во время грозы"""
        self.lightning_positions = []
        num_lightnings = random.randint(1, 3)
        for _ in range(num_lightnings):
            x = random.randint(0, 19)
            y = random.randint(0, 14)
            self.lightning_positions.append((x, y))
    
    def get_weather_effect(self):
        """Получение эффекта погоды"""
        if self.current_weather == "rainy":
            return "Дождь помогает тушить пожары"
        elif self.current_weather == "stormy":
            return "Гроза! Остерегайтесь молний!"
        return "Ясная погода"

# ============ ОСНОВНОЙ КЛАСС ИГРЫ ============
class FireFighterGame:
    def __init__(self, width=20, height=15):
        self.field = GameField(width, height)
        self.helicopter = Helicopter(self.field)
        self.weather = Weather()
        self.game_over = False
        self.tick_count = 0
        self.fires = []
        self.save_file = "firefighter_save.json"
    
    def clear_screen(self):
        """Очистка экрана"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def draw_field(self):
        """Отрисовка игрового поля"""
        print("\n" + "=" * 60)
        print("ПОЖАРНЫЙ ВЕРТОЛЕТ - СИМУЛЯТОР ТУШЕНИЯ ПОЖАРОВ")
        print("=" * 60)
        
        # Отображаем погоду
        weather_effect = self.weather.get_weather_effect()
        print(f"Погода: {weather_effect}")
        if self.weather.current_weather == "stormy" and self.weather.lightning_positions:
            print(f"Молнии: {self.weather.lightning_positions}")
        
        print(f"Очки: {self.helicopter.score} | Деньги: {self.helicopter.money}")
        print(f"Здоровье: {self.helicopter.health}/{self.helicopter.health}")
        print(f"Вода: {self.helicopter.water}/{self.helicopter.water_tanks}")
        
        print("\n" + "-" * (self.field.width * 3 + 2))
        
        # Рисуем поле
        for y in range(self.field.height):
            row = "|"
            for x in range(self.field.width):
                if x == self.helicopter.x and y == self.helicopter.y:
                    row += TileType.HELICOPTER.value + " "
                else:
                    # Проверяем, нет ли здесь молнии
                    is_lightning = (x, y) in self.weather.lightning_positions
                    if is_lightning and self.weather.current_weather == "stormy":
                        row += TileType.LIGHTNING.value + " "
                    else:
                        row += self.field.field[y][x].value + " "
            row += "|"
            print(row)
        
        print("-" * (self.field.width * 3 + 2))
    
    def handle_input(self):
        """Обработка ввода пользователя"""
        print("\nУправление:")
        print("W/A/S/D - движение")
        print("E - потушить пожар")
        print("B - магазин улучшений")
        print("S - сохранить игру")
        print("L - загрузить игру")
        print("Q - выход")
        
        command = input("Введите команду: ").lower()
        
        if command == 'w':
            return self.helicopter.move(0, -1)
        elif command == 's':
            return self.helicopter.move(0, 1)
        elif command == 'a':
            return self.helicopter.move(-1, 0)
        elif command == 'd':
            return self.helicopter.move(1, 0)
        elif command == 'e':
            return self.helicopter.extinguish_fire()
        elif command == 'b':
            return self.show_shop()
        elif command == 'save' or command == 's':
            self.save_game()
            return "Игра сохранена!"
        elif command == 'load' or command == 'l':
            self.load_game()
            return "Игра загружена!"
        elif command == 'q':
            self.game_over = True
            return "Выход из игры"
        
        return "Неизвестная команда"
    
    def show_shop(self):
        """Показ магазина улучшений"""
        print("\n" + "="*40)
        print("МАГАЗИН УЛУЧШЕНИЙ")
        print("="*40)
        print(f"Ваши деньги: {self.helicopter.money}")
        print("1. Дополнительный резервуар для воды (200)")
        print("   (текущее количество: {}/{})".format(
            self.helicopter.water_tanks, self.helicopter.max_water_tanks))
        print("2. Лечение (100)")
        print("3. Выход из магазина")
        
        choice = input("Выберите улучшение: ")
        
        if choice == "1":
            return self.helicopter.buy_upgrade("water_tank")
        elif choice == "2":
            return self.helicopter.buy_upgrade("health")
        
        return "Выход из магазина"
    
    def update_game(self):
        """Обновление состояния игры"""
        self.tick_count += 1
        
        # Обновляем погоду
        self.weather.update()
        
        # Периодически создаем новые пожары
        if self.tick_count % 5 == 0:
            fire_pos = self.field.generate_random_fire()
            if fire_pos:
                self.fires.append(fire_pos)
        
        # Распространение существующих пожаров
        if self.tick_count % 3 == 0:
            self.field.spread_fire()
        
        # Обновление горящих деревьев
        if self.tick_count % 2 == 0:
            self.field.update_burning_trees()
            
            # Подсчет сгоревших деревьев (потеря очков)
            burned_trees = 0
            for y in range(self.field.height):
                for x in range(self.field.width):
                    if self.field.field[y][x] == TileType.BURNED_TREE:
                        burned_trees += 1
            
            if burned_trees > len(self.fires):
                self.helicopter.score -= 5
                self.helicopter.money -= 5
        
        # Проверка молний во время грозы
        if self.weather.current_weather == "stormy":
            for x, y in self.weather.lightning_positions:
                if (x, y) == (self.helicopter.x, self.helicopter.y):
                    self.helicopter.take_damage(20)
        
        # Проверка конца игры
        if self.helicopter.health <= 0:
            self.game_over = True
            return "Игра окончена! Вертолет уничтожен!"
        
        return "Игра продолжается"
    
    def save_game(self):
        """Сохранение игры в файл"""
        save_data = {
            'field_width': self.field.width,
            'field_height': self.field.height,
            'helicopter': {
                'x': self.helicopter.x,
                'y': self.helicopter.y,
                'water': self.helicopter.water,
                'water_tanks': self.helicopter.water_tanks,
                'health': self.helicopter.health,
                'score': self.helicopter.score,
                'money': self.helicopter.money
            },
            'tick_count': self.tick_count,
            'weather': self.weather.current_weather
        }
        
        with open(self.save_file, 'w') as f:
            json.dump(save_data, f)
    
    def load_game(self):
        """Загрузка игры из файла"""
        try:
            with open(self.save_file, 'r') as f:
                save_data = json.load(f)
            
            # Создаем новое поле
            self.field = GameField(save_data['field_width'], save_data['field_height'])
            self.helicopter = Helicopter(self.field)
            
            # Восстанавливаем состояние вертолета
            heli_data = save_data['helicopter']
            self.helicopter.x = heli_data['x']
            self.helicopter.y = heli_data['y']
            self.helicopter.water = heli_data['water']
            self.helicopter.water_tanks = heli_data['water_tanks']
            self.helicopter.health = heli_data['health']
            self.helicopter.score = heli_data['score']
            self.helicopter.money = heli_data['money']
            
            self.tick_count = save_data['tick_count']
            self.weather.current_weather = save_data['weather']
            
            return True
        except FileNotFoundError:
            return False
    
    def run(self):
        """Основной игровой цикл"""
        print("Добро пожаловать в игру 'Пожарный вертолет'!")
        print("Ваша задача - тушить пожары в лесу.")
        print("Удачи!\n")
        
        time.sleep(2)
        
        while not self.game_over:
            self.clear_screen()
            self.draw_field()
            
            # Обновление игры
            update_msg = self.update_game()
            if update_msg:
                print(f"\n{update_msg}")
            
            # Обработка ввода
            input_msg = self.handle_input()
            if input_msg:
                print(f"\n{input_msg}")
            
            if not self.game_over:
                time.sleep(0.5)
        
        print("\n" + "="*60)
        print(f"ИГРА ОКОНЧЕНА!")
        print(f"Ваш итоговый счет: {self.helicopter.score}")
        print("="*60)

# ============ ЗАПУСК ИГРЫ ============
if __name__ == "__main__":
    # Запрашиваем размер поля
    print("=== НАСТРОЙКА ИГРЫ ===")
    try:
        width = int(input("Ширина поля (рекомендуется 20-30): ") or "20")
        height = int(input("Высота поля (рекомендуется 15-20): ") or "15")
    except ValueError:
        width, height = 20, 15
        print("Использую размеры по умолчанию: 20x15")
    
    # Создаем и запускаем игру
    game = FireFighterGame(width, height)
    game.run()