import arcade
from pyglet.graphics import Batch

class StartView(arcade.View):
    def __init__(self, previous_view):
        super().__init__()
        self.previous_view = previous_view  # запоминаем сцену, с которой пришли

    def on_show_view(self):
        """Настройка начального экрана"""
        self.texture = arcade.load_texture(":resources:images/backgrounds/abstract_1.jpg")

        # Текст создаём один раз — дальше экран только перерисовывается
        self.batch = Batch()
        self.start_text = arcade.Text("Учебная игра на ARCADE", self.window.width / 2, self.window.height / 2,
                                      arcade.color.WHITE, font_size=50, anchor_x="center",
                                      batch=self.batch)
        self.description_text = arcade.Text("Катры из Tiled и движок Pymunk",
                                        self.window.width / 2, self.window.height / 2 - 75,
                                        arcade.color.RED, font_size=30, anchor_x="center",
                                        batch=self.batch)
        self.any_key_text = arcade.Text("Press any key",
                                        self.window.width / 2, self.window.height / 2 - 150,
                                        arcade.color.YELLOW, font_size=20, anchor_x="center",
                                        batch=self.batch)

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(self.texture, arcade.rect.LBWH(0, 0, self.window.width, self.window.height))
        self.batch.draw()

    def on_key_press(self, key, modifiers):
        self.window.show_view(self.previous_view)
