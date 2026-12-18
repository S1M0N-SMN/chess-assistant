import os
from kivy.utils import get_color_from_hex
from kivy.graphics import Color, RoundedRectangle
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.image import Image

class DarkCard(BoxLayout):
    def __init__(self, bg_hex="#1E1E24", radius=16, **kwargs):
        super().__init__(**kwargs)
        self.bg_color = get_color_from_hex(bg_hex)
        self.radius = radius
        with self.canvas.before:
            Color(*self.bg_color)
            self.rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self.radius])
        self.bind(pos=self._update_rect, size=self._update_rect)

    def _update_rect(self, *args):
        self.rect.pos = self.pos
        self.rect.size = self.size

class SplashOverlay(DarkCard):
    def __init__(self, **kwargs):
        super().__init__(bg_hex="#121214", radius=0, orientation="vertical", padding=40, spacing=15, **kwargs)
        if os.path.exists("icon.png"):
            self.add_widget(Image(source="icon.png", size_hint_y=0.45))

        self.add_widget(Label(
            text="[b]Chess Assistant[/b]\n[color=#E8B968]by SMN[/color]",
            markup=True,
            font_size="24sp",
            halign="center",
            size_hint_y=0.25
        ))

        self.status_label = Label(
            text="Инициализация Stockfish...",
            font_size="14sp",
            color=get_color_from_hex("#A1A1AA"),
            size_hint_y=0.15
        )
        self.add_widget(self.status_label)
