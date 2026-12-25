import arcade
import random

from arcade import camera
from pyglet.graphics import Batch
from arcade.particles import FadeParticle, Emitter, EmitBurst
from sprites import Player, Gold, PlayerState
from start_view import StartView
from finish_view import FinishView

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
SCREEN_TITLE = "Tiled + Pymunk test"

TILE_SCALING = 1
GRAVITY = 1800  # пикс/с² — в Pymunk это нормальные величины, не «0.5 за кадр»
DAMPING = 1.0  # 1.0 = без потери скорости; меньше — мир «вязнет»

PLAYER_MASS = 2.0
PLAYER_FRICTION = 0.9
MOVE_FORCE_GROUND = 1800  # сила движения по земле
MOVE_FORCE_AIR = 900  # в воздухе слабее — иначе управление «якобы липнет»
JUMP_IMPULSE = 1500  # Δv = импульс / масса = 900 пикс/с вверх
MAX_H_VEL = 400
MAX_V_VEL = 2000
LADDER_CLIMB_SPEED = 200  # скорость движения по лестнице
BOX_FALL_SPEED = 700  # px/s — порог разбивания ящика
COIN_SCORE = 10
MAX_LEVEL = 2
# текстуры для взрыва
EXPLOSION_TEXTURES = tuple(arcade.make_soft_circle_texture(30, color)
                           for color in (arcade.color.YELLOW, arcade.color.ORANGE, arcade.color.RED))


class GameView(arcade.View):
    def __init__(self):
        super().__init__()
        self.background_color = arcade.color.SKY_BLUE
        self.scene = None
        self.player = None
        self.physics_engine = None
        self.score = 0
        self.camera = arcade.Camera2D()
        self.camera_gui = arcade.Camera2D()  # неподвижная камера интерфейса
        self.left_pressed = False
        self.right_pressed = False
        self.up_pressed = False
        self.down_pressed = False
        self.on_ladder_prev = False
        self.batch = Batch()
        self.emitters = []
        self.level = 1

    def setup(self):

        self.score_text = arcade.Text(f"Счет: {self.score}", 20, self.height - 10,
                                      arcade.color.WHITE, font_size=20,
                                      anchor_x="left", anchor_y="top", batch=self.batch)
        self.level_text = arcade.Text(f"Уровень: {self.level}", 200, self.height - 10,
                                      arcade.color.WHITE, font_size=20,
                                      anchor_x="left", anchor_y="top", batch=self.batch)

        map_name = f"maps/Level_{self.level:02d}.tmx"
        self.tile_map = arcade.load_tilemap(map_name, scaling=TILE_SCALING)
        self.scene = arcade.Scene.from_tilemap(self.tile_map)

        # --- движущиеся платформы ---
        self.platforms = self.tile_map.sprite_lists.get("platforms", arcade.SpriteList())
        for plat in self.platforms:
            props = plat.properties
            plat.change_x = props.get("change_x", 0)
            plat.boundary_left = props.get("boundary_left", 0) * TILE_SCALING
            plat.boundary_right = props.get("boundary_right", 0) * TILE_SCALING
            plat.change_y = props.get("change_y", 0)
            plat.boundary_top = props.get("boundary_top", 0) * TILE_SCALING
            plat.boundary_bottom = props.get("boundary_bottom", 0) * TILE_SCALING
            plat.direction = 1

        # Вычисляем границы движения камеры (чтобы не выходить за карту)
        self.compute_camera_bounds(self.tile_map)
        # map_w = tile_map.width * tile_map.tile_width * TILE_SCALING
        # map_h = tile_map.height * tile_map.tile_height * TILE_SCALING
        # half_w, half_h = self.width / 2, self.height / 2
        # if map_w <= self.width:  # карта уже окна — просто центрируем
        #     left = right = map_w / 2
        # else:
        #     left, right = half_w, map_w - half_w
        # if map_h <= self.height:
        #     bottom = top = map_h / 2
        # else:
        #     bottom, top = half_h, map_h - half_h
        # self.camera_bounds = arcade.LRBT(left, right, bottom, top)

        # --- игрок ---
        self.player = Player()
        # спавн из объектного слоя, как раньше
        spawn = self.tile_map.object_lists.get("Player Spawn", [])
        if spawn:
            self.player.center_x, self.player.center_y = spawn[0].shape
        else:
            self.player.center_x, self.player.center_y = 100, 200
        self.scene.add_sprite("Player", self.player)

        # --- физический движок: ОДИН на весь мир ---
        # ось Y у Pymunk направлена вверх, поэтому гравитация — минус.
        # К счастью, Tiled тоже считает Y снизу вверх, координаты совпадают.
        self.physics_engine = arcade.PymunkPhysicsEngine(
            damping=DAMPING,
            gravity=(0, -GRAVITY),
        )

        # игрок — DYNAMIC, с моментом инерции «не вращается»
        self.physics_engine.add_sprite(
            self.player,
            mass=PLAYER_MASS,
            friction=PLAYER_FRICTION,
            collision_type="player",
            moment_of_inertia=arcade.PymunkPhysicsEngine.MOMENT_INF,
            max_horizontal_velocity=MAX_H_VEL,
            max_vertical_velocity=MAX_V_VEL,
        )

        # стены — STATIC: не падают, но останавливают всех
        self.physics_engine.add_sprite_list(
            self.scene["walls"],
            mass=1.0, friction=1.0,
            collision_type="wall",
            body_type=arcade.PymunkPhysicsEngine.STATIC,
        )

        # движущиеся платформы, двигать надо в on_update
        self.physics_engine.add_sprite_list(
            self.scene["platforms"],
            friction=1.0,  # сцепление ног игрока с платформой
            collision_type="platform",  # имя для add_collision_handler
            body_type=arcade.PymunkPhysicsEngine.KINEMATIC,
        )

        # ящики — объекты с гравитацией
        self.boxes = self.scene.get_sprite_list("boxes")
        if len(self.boxes):
            self.physics_engine.add_sprite_list(
                self.boxes,
                mass=1.0, friction=0.6,
                collision_type="box",
                body_type=arcade.PymunkPhysicsEngine.DYNAMIC,
            )
        self.boxes_to_break = []
        self.emitters = []
        for other in ("wall", "platform"):
            self.physics_engine.add_collision_handler("box", other, begin_handler=self.on_box_impact)

        # оживляем монеты
        coin_sprites = self.scene.get_sprite_list("coins")
        new_coins = arcade.SpriteList()

        for old_coin in coin_sprites:
            # Создаём новую монету в той же позиции
            new_coin = Gold(old_coin.center_x, old_coin.center_y)
            new_coins.append(new_coin)

        # Заменяем старый список монет в сцене на новый
        self.scene.remove_sprite_list_by_name("coins")
        self.scene.add_sprite_list("coins", sprite_list=new_coins)

        # Выход
        self.doors = self.scene.get_sprite_list("doors")
        if self.doors:
            self.door = self.doors[0]
            self.door.visible = False  # ← спрятана до сбора монет
        else:
            self.door = None

    # Вычисляем границы движения камеры (чтобы не выходить за карту)
    def compute_camera_bounds(self, tile_map):
        map_w = tile_map.width * tile_map.tile_width * TILE_SCALING
        map_h = tile_map.height * tile_map.tile_height * TILE_SCALING
        half_w, half_h = self.width / 2, self.height / 2
        if map_w <= self.width:
            left = right = map_w / 2
        else:
            left, right = half_w, map_w - half_w
        if map_h <= self.height:
            bottom = top = map_h / 2
        else:
            bottom, top = half_h, map_h - half_h
        self.camera_bounds = arcade.LRBT(left, right, bottom, top)

    # Добавление упавшего ящика в список для удаления при условии достаточной скорости падения
    def on_box_impact(self, sprite_a, sprite_b, arbiter, space, data):
        box = sprite_a if sprite_a in self.boxes else sprite_b
        vy = self.physics_engine.get_physics_object(box).body.velocity.y
        if vy < -BOX_FALL_SPEED and box not in self.boxes_to_break:
            self.boxes_to_break.append(box)
        return True

    # Создание монеты на месте разбитого ящика
    def spawn_coin_from_box(self, box):
        coin = Gold(box.center_x, box.center_y)
        self.scene["coins"].append(coin)

    # Создание взрыва
    def spawn_explosion(self, x, y):
        def gravity_drag(p):  # для искр: чуть вниз и затухание скорости
            p.change_y += -0.1
            p.change_x *= 0.92
            p.change_y *= 0.92

        emitter = Emitter(
            center_xy=(x, y),
            emit_controller=EmitBurst(80),
            particle_factory=lambda e: FadeParticle(
                filename_or_texture=random.choice(EXPLOSION_TEXTURES),
                change_xy=arcade.math.rand_in_circle((0.0, 0.0), 9.0),
                lifetime=random.uniform(0.5, 1.1),
                start_alpha=255, end_alpha=0,
                scale=random.uniform(0.35, 0.6),
                mutation_callback=gravity_drag,
            ),
        )

        self.emitters.append(emitter)

    def on_resize(self, width: float, height: float):
        self.camera.match_window()  # вьюпорт + проекция под новый размер
        self.camera_gui.match_window(position=True)
        self.compute_camera_bounds(self.tile_map)
        self.score_text.y = self.height - 10
        self.level_text.y = self.height - 10
        print(self.height, self.width)

    def on_draw(self):
        self.clear()
        # Основаная сцена
        with self.camera.activate():
            self.scene.draw()
            for e in self.emitters:
                e.draw()
        # Строка статуса
        with self.camera_gui.activate():
            arcade.draw_rect_filled(arcade.rect.LBWH(0, self.height - 50, self.width, 50), (0, 255, 100, 100))
            self.batch.draw()

    def on_key_press(self, key, modifiers):
        if key == arcade.key.LEFT:
            self.left_pressed = True
        elif key == arcade.key.RIGHT:
            self.right_pressed = True
        elif key == arcade.key.DOWN:
            self.down_pressed = True
        elif key == arcade.key.UP:
            self.up_pressed = True
            if self.physics_engine.is_on_ground(self.player):  # ← наш can_jump
                self.physics_engine.apply_impulse(self.player, (0, JUMP_IMPULSE))

    def on_key_release(self, key, modifiers):
        if key == arcade.key.LEFT:
            self.left_pressed = False
        elif key == arcade.key.RIGHT:
            self.right_pressed = False
        elif key == arcade.key.DOWN:
            self.down_pressed = False
        elif key == arcade.key.UP:
            self.up_pressed = False

    def on_update(self, delta_time):
        # --- Обновление движущихся платформ ---
        for plat in self.platforms:
            if plat.change_x:
                if plat.center_x >= plat.boundary_right:
                    plat.direction = -1
                elif plat.center_x <= plat.boundary_left:
                    plat.direction = 1
                self.physics_engine.set_velocity(plat, (plat.change_x * plat.direction, 0))
            if plat.change_y:
                if plat.center_y >= plat.boundary_top:
                    plat.direction = -1
                elif plat.center_y <= plat.boundary_bottom:
                    plat.direction = 1
                self.physics_engine.set_velocity(plat, (0, plat.change_y * plat.direction))

        on_ground = self.physics_engine.is_on_ground(self.player)
        direction = -1.0 if self.left_pressed else (1.0 if self.right_pressed else 0.0)

        on_ladder = bool(arcade.check_for_collision_with_list(self.player, self.scene["ladders"]))

        if on_ladder and (self.up_pressed or self.down_pressed):
            self.player.set_state(PlayerState.CLIMB)
        elif direction != 0:
            self.player.is_walking = True
            self.player.set_state(PlayerState.WALK)

            # Поворачиваем спрайт в направлении движения
            if direction < 0:  # влево
                self.player.scale_x = -abs(self.player.scale_x)
            else:  # вправо
                self.player.scale_x = abs(self.player.scale_x)
        else:
            self.player.set_state(PlayerState.IDLE)
            self.player.is_walking = False

        if on_ground:
            if direction:
                self.physics_engine.set_friction(self.player, 0.0)
                self.physics_engine.apply_force(self.player, (direction * MOVE_FORCE_GROUND, 0))
            else:
                self.physics_engine.set_friction(self.player, PLAYER_FRICTION)
        else:
            if direction:
                self.physics_engine.apply_force(self.player, (direction * MOVE_FORCE_AIR, 0))
            self.physics_engine.set_friction(self.player, 0.0)

        if on_ladder:
            self.player.pymunk.gravity = None  # гравитация выключена
            vy = 0
            if self.up_pressed:
                vy = LADDER_CLIMB_SPEED
            elif self.down_pressed:
                vy = -LADDER_CLIMB_SPEED
            if self.left_pressed:
                vx = -LADDER_CLIMB_SPEED
            elif self.right_pressed:
                vx = LADDER_CLIMB_SPEED
            else:
                vx = 0

            self.physics_engine.set_velocity(self.player, (vx, vy))
            self.on_ladder_prev = True

        elif self.on_ladder_prev:
            # только что сошли с лестницы — возвращаем гравитацию
            self.player.pymunk.gravity = (0, -GRAVITY)
            self.on_ladder_prev = False

        self.physics_engine.step()
        self.scene.update_animation(delta_time)

        # Замена разбитых ящиков на монеты
        if self.boxes_to_break:
            for box in self.boxes_to_break:
                self.spawn_explosion(box.center_x, box.center_y)  #  взрыв
                self.spawn_coin_from_box(box)
                box.remove_from_sprite_lists()
            self.boxes_to_break.clear()

        # update взрывов
        for e in self.emitters:
            e.update(delta_time)
        self.emitters = [e for e in self.emitters if not e.can_reap()]

        # --- Сбор монет ---
        for coin in arcade.check_for_collision_with_list(self.player, self.scene["coins"]):
            coin.remove_from_sprite_lists()
            self.score += COIN_SCORE * self.level
        self.score_text.text = f"Счет: {self.score}"
        if not self.scene["coins"]:
            self.door.visible = True

        # Переход на следующий уровень
        if self.door and self.door.visible:
            if arcade.check_for_collision(self.player, self.door):
                self.next_level()
        # --- Камера ---
        self.camera.position = arcade.math.lerp_2d(
            self.camera.position, (self.player.center_x, self.player.center_y), 0.1)
        self.camera.view_data.position = arcade.camera.grips.constrain_xy(self.camera.view_data, self.camera_bounds)

    def next_level(self):
        self.level += 1
        if self.level > MAX_LEVEL:
            self.window.show_view(FinishView(self))
        else:
            self.setup()


def main():
    window = arcade.Window(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE, resizable=True)
    game = GameView()
    game.setup()
    window.show_view(StartView(game))
    arcade.run()


if __name__ == "__main__":
    main()
