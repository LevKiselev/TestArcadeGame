import arcade
from enum import Enum


class PlayerState(Enum):
    IDLE = "idle"
    WALK = "walk"
    CLIMB = "climb"


class Player(arcade.Sprite):

    def __init__(self):
        super().__init__()

        self.base_scale = 0.8
        self.scale = self.base_scale
        self.health = 100

        # Загружаем текстуры
        self.idle_texture = arcade.load_texture(
            ":resources:images/animated_characters/male_adventurer/maleAdventurer_idle.png")

        self.walk_textures = []
        for i in range(8):
            texture = arcade.load_texture(
                f":resources:images/animated_characters/male_adventurer/maleAdventurer_walk{i}.png")
            self.walk_textures.append(texture)

        self.climb_textures = []
        for i in range(2):
            texture = arcade.load_texture(
                f":resources:images/animated_characters/male_adventurer/maleAdventurer_climb{i}.png")
            self.climb_textures.append(texture)

        # Словарь анимаций
        self.animations = {
            PlayerState.IDLE: [self.idle_texture],
            PlayerState.WALK: self.walk_textures,
            PlayerState.CLIMB: self.climb_textures,
        }

        # Состояние анимации
        self.current_state = PlayerState.IDLE
        self.current_texture_index = 0
        self.texture_change_time = 0
        self.texture_change_delay = 0.1

        self.texture = self.idle_texture

    def set_state(self, new_state: PlayerState):
        """Переключить состояние анимации"""
        if new_state != self.current_state:
            self.current_state = new_state
            self.current_texture_index = 0
            self.texture_change_time = 0
            self.texture = self.animations[new_state][0]

    def update_animation(self, delta_time: float = 1 / 60):
        """Обновление анимации"""
        textures = self.animations[self.current_state]

        # Если анимация состоит из одного кадра (idle) - не анимируем
        if len(textures) == 1:
            return

        self.texture_change_time += delta_time
        if self.texture_change_time >= self.texture_change_delay:
            self.texture_change_time = 0
            self.current_texture_index = (self.current_texture_index + 1) % len(textures)
            self.texture = textures[self.current_texture_index]


class Gold(arcade.Sprite):

    def __init__(self, x, y):
        super().__init__()

        self.base_scale = 0.8
        self.scale = self.base_scale

        self.center_x = x
        self.center_y = y

        self.textures = []
        for i in range(1, 5):
            self.textures.append(arcade.load_texture(f":resources:images/items/gold_{i}.png"))
        self.textures.extend(self.textures[2:0:-1])
        self.texture = self.textures[0]
        self.current_texture = 0
        self.texture_change_time = 0
        self.texture_change_delay = 0.1  # секунд на кадр

    def update_animation(self, delta_time: float = 1 / 60):
        self.texture_change_time += delta_time
        if self.texture_change_time >= self.texture_change_delay:
            self.texture_change_time = 0
            self.current_texture += 1
            if self.current_texture >= len(self.textures):
                self.current_texture = 0
            self.texture = self.textures[self.current_texture]
