from kivy.app import App
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.boxlayout import BoxLayout
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Rectangle
from kivy.properties import NumericProperty, BooleanProperty
import random

LANES = [100, 200, 300]
PLAYER_WIDTH = 50
PLAYER_HEIGHT = 70
TRAIN_WIDTH = 60
TRAIN_HEIGHT = 120
POLICE_WIDTH = 50
POLICE_HEIGHT = 70
BASE_SPEED = 4
SPAWN_DISTANCE = 400

class Player(Widget):
    lane = NumericProperty(1)
    y_pos = NumericProperty(100)
    is_jumping = BooleanProperty(False)
    is_sliding = BooleanProperty(False)
    jump_velocity = NumericProperty(0)
    slide_timer = NumericProperty(0)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.size = (PLAYER_WIDTH, PLAYER_HEIGHT)
        self.pos = (LANES[1] - PLAYER_WIDTH/2, self.y_pos)
        self.bind(lane=self.update_pos, y_pos=self.update_pos)
        with self.canvas:
            Color(0.2, 0.6, 1, 1)
            self.rect = Rectangle(pos=self.pos, size=self.size)

    def update_pos(self, *args):
        self.pos = (LANES[int(self.lane)] - PLAYER_WIDTH/2, self.y_pos)
        self.rect.pos = self.pos

    def move_left(self):
        if self.lane > 0:
            self.lane -= 1

    def move_right(self):
        if self.lane < 2:
            self.lane += 1

    def jump(self):
        if not self.is_jumping and not self.is_sliding:
            self.is_jumping = True
            self.jump_velocity = 15

    def slide(self):
        if not self.is_jumping:
            self.is_sliding = True
            self.slide_timer = 0.6
            self.height = PLAYER_HEIGHT * 0.5

    def update(self, dt):
        if self.is_jumping:
            self.y_pos += self.jump_velocity
            self.jump_velocity -= 1.2
            if self.y_pos <= 100:
                self.y_pos = 100
                self.is_jumping = False
                self.jump_velocity = 0

        if self.is_sliding:
            self.slide_timer -= dt
            if self.slide_timer <= 0:
                self.is_sliding = False
                self.height = PLAYER_HEIGHT

class Obstacle:
    def __init__(self, lane, obs_type, y):
        self.lane = lane
        self.type = obs_type
        self.y = y
        self.width = TRAIN_WIDTH if obs_type == 'train' else POLICE_WIDTH
        self.height = TRAIN_HEIGHT if obs_type == 'train' else POLICE_HEIGHT
        self.rect = None

class GameWidget(Widget):
    score = NumericProperty(0)
    speed = NumericProperty(BASE_SPEED)
    game_over = BooleanProperty(False)
    playing = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.player = None
        self.obstacles = []
        self.spawn_timer = 0
        self.touch_start = None
        self.create_menu()
        Clock.schedule_interval(self.update, 1/60)

    def create_menu(self):
        self.clear_widgets()
        self.canvas.clear()
        with self.canvas:
            Color(0.1, 0.1, 0.15, 1)
            Rectangle(pos=(0, 0), size=Window.size)

        layout = BoxLayout(orientation='vertical', spacing=20, padding=50)
        layout.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
        layout.size_hint = (0.8, 0.5)

        title = Label(text='[b]INDIAN RAIL RUN[/b]', markup=True,
                      font_size='32sp', color=(1, 0.8, 0.2, 1))
        layout.add_widget(title)

        start_btn = Button(text='START', font_size='24sp',
                           background_color=(0.2, 0.7, 0.2, 1))
        start_btn.bind(on_press=self.start_game)
        layout.add_widget(start_btn)
        self.add_widget(layout)

    def start_game(self, instance):
        self.clear_widgets()
        self.canvas.clear()
        self.obstacles = []
        self.score = 0
        self.speed = BASE_SPEED
        self.game_over = False
        self.playing = True
        self.spawn_timer = 0

        with self.canvas:
            Color(0.15, 0.15, 0.2, 1)
            Rectangle(pos=(0, 0), size=Window.size)
            Color(0.3, 0.3, 0.35, 1)
            for x in LANES:
                Rectangle(pos=(x - 50, 0), size=(4, Window.height))

        self.player = Player()
        self.add_widget(self.player)

        self.score_label = Label(text='Score: 0', pos=(10, Window.height - 50),
                                 size_hint=(None, None), font_size='20sp')
        self.add_widget(self.score_label)

    def spawn_obstacle(self):
        if not self.playing:
            return
        lane = random.randint(0, 2)
        obs_type = random.choice(['train', 'train', 'police', 'barrier'])
        for obs in self.obstacles:
            if obs.lane == lane and obs.y > Window.height - 100:
                return
        y = Window.height + 50
        obs = Obstacle(lane, obs_type, y)
        with self.canvas:
            if obs_type == 'train':
                Color(0.8, 0.2, 0.2, 1)
            elif obs_type == 'police':
                Color(0.9, 0.8, 0.2, 1)
            else:
                Color(0.5, 0.5, 0.5, 1)
            obs.rect = Rectangle(pos=(LANES[lane] - obs.width/2, y),
                                 size=(obs.width, obs.height))
        self.obstacles.append(obs)

    def update(self, dt):
        if not self.playing or self.game_over:
            return
        self.player.update(dt)
        for obs in self.obstacles[:]:
            obs.y -= self.speed
            if obs.rect:
                obs.rect.pos = (LANES[obs.lane] - obs.width/2, obs.y)
            if self.check_collision(obs):
                self.end_game()
                return
            if obs.y < -150:
                self.obstacles.remove(obs)
                self.canvas.remove(obs.rect)
        self.spawn_timer += self.speed
        if self.spawn_timer >= SPAWN_DISTANCE:
            self.spawn_obstacle()
            self.spawn_timer = 0
        self.score += self.speed * 0.1
        self.score_label.text = f'Score: {int(self.score)}'
        self.speed = BASE_SPEED + self.score * 0.002

    def check_collision(self, obs):
        px, py = self.player.pos
        pw, ph = self.player.size
        ox, oy = LANES[obs.lane] - obs.width/2, obs.y
        ow, oh = obs.width, obs.height
        if (px < ox + ow and px + pw > ox and
            py < oy + oh and py + ph > oy):
            if obs.type == 'barrier' and self.player.y_pos > 150:
                return False
            return True
        return False

    def end_game(self):
        self.game_over = True
        self.playing = False
        layout = BoxLayout(orientation='vertical', spacing=20, padding=50)
        layout.pos_hint = {'center_x': 0.5, 'center_y': 0.5}
        layout.size_hint = (0.8, 0.4)
        game_over_label = Label(text=f'[b]GAME OVER[/b]\nScore: {int(self.score)}',
                                markup=True, font_size='28sp',
                                color=(1, 0.3, 0.3, 1))
        layout.add_widget(game_over_label)
        retry_btn = Button(text='RETRY', font_size='22sp',
                           background_color=(0.2, 0.7, 0.2, 1))
        retry_btn.bind(on_press=self.start_game)
        layout.add_widget(retry_btn)
        self.add_widget(layout)

    def on_touch_down(self, touch):
        if self.playing and not self.game_over:
            self.touch_start = touch.pos
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.touch_start and self.playing and not self.game_over:
            dx = touch.x - self.touch_start[0]
            dy = touch.y - self.touch_start[1]
            if abs(dx) > abs(dy):
                if dx > 30:
                    self.player.move_right()
                elif dx < -30:
                    self.player.move_left()
            else:
                if dy > 30:
                    self.player.jump()
                elif dy < -30:
                    self.player.slide()
            self.touch_start = None
        return super().on_touch_up(touch)

class IndianRailRunApp(App):
    def build(self):
        return GameWidget()

if __name__ == '__main__':
    IndianRailRunApp().run()
