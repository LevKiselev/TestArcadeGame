import arcade
from pyglet.graphics import Batch

class FinishView(arcade.View):
    def __init__(self, game):
        super().__init__()
        self.game = game
        self.batch = Batch()

    def on_show_view(self):
        """Настройка начального экрана"""
        self.texture = arcade.load_texture(":resources:images/backgrounds/abstract_2.jpg")

        self.start_text = arcade.Text("ПОБЕДА!!!", self.window.width / 2, self.window.height / 2,
                                      arcade.color.RED, font_size=50, anchor_x="center",
                                      batch=self.batch)
        self.description_text = arcade.Text(f"Вы прошли все уровни и набрали {self.game.score} очков",
                                        self.window.width / 2, self.window.height / 2 - 75,
                                        arcade.color.BLUE, font_size=30, anchor_x="center",
                                        batch=self.batch)
        self.any_key_text = arcade.Text("Press any key",
                                        self.window.width / 2, self.window.height / 2 - 150,
                                        arcade.color.BLACK, font_size=20, anchor_x="center",
                                        batch=self.batch)

    def on_draw(self):
        self.clear()
        arcade.draw_texture_rect(self.texture, arcade.rect.LBWH(0, 0, self.window.width, self.window.height))
        self.batch.draw()

    def on_key_press(self, key, modifiers):
        self.window.close()
