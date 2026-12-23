import arcade


class Player(arcade.Sprite):

    def __init__(self):
        super().__init__()

        self.base_scale = 0.8
        self.scale = self.base_scale
        self.health = 100

        self.idle_texture = arcade.load_texture(":resources:images/animated_characters/male_person/malePerson_idle.png")
        self.texture = self.idle_texture

        self.walk_textures = []
        for i in range(0, 8):
            texture = arcade.load_texture(f":resources:images/animated_characters/male_person/malePerson_walk{i}.png")
            self.walk_textures.append(texture)

        self.current_texture = 0
        self.texture_change_time = 0
        self.texture_change_delay = 0.1  # секунд на кадр
        self.is_walking = False

    def update_animation(self, delta_time: float = 1 / 60):
        """ Обновление анимации """
        if self.is_walking:
            self.texture_change_time += delta_time
            if self.texture_change_time >= self.texture_change_delay:
                self.texture_change_time = 0
                self.current_texture += 1
                if self.current_texture >= len(self.walk_textures):
                    self.current_texture = 0
                self.texture = self.walk_textures[self.current_texture]

        else:
            self.texture = self.idle_texture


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

