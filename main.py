import os
from kivy.app import App
from kivy.clock import Clock
from kivy.utils import platform, get_color_from_hex
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserIconView
from kivy.uix.image import Image

from engine import LocalChessEngine
from ui_widgets import DarkCard, SplashOverlay
from overlay_bridge import set_service_paused, sync_from_service, send_arrow_to_service

Window.clearcolor = get_color_from_hex("#121214")

class ChessAssistantApp(App):
    def build(self):
        self.is_paused = False
        self.root_layout = FloatLayout()
        self.main_box = BoxLayout(orientation="vertical", padding=16, spacing=12)

        header = BoxLayout(orientation="horizontal", size_hint_y=0.09, spacing=10)
        if os.path.exists("icon.png"):
            header.add_widget(Image(source="icon.png", size_hint_x=0.14))

        title_lbl = Label(
            text="[b]Chess Assistant[/b] [color=#E8B968]by SMN[/color]",
            markup=True, font_size="18sp", halign="left", valign="middle",
            color=get_color_from_hex("#F5F0E6")
        )
        title_lbl.bind(size=title_lbl.setter("text_size"))
        header.add_widget(title_lbl)

        self.status_badge = Label(
            text="Запуск...", size_hint_x=0.42, font_size="13sp",
            color=get_color_from_hex("#4ADE80")
        )
        header.add_widget(self.status_badge)
        self.main_box.add_widget(header)

        side_card = DarkCard(orientation="horizontal", size_hint_y=0.09, padding=6, spacing=8)
        self.btn_white = ToggleButton(
            text="Белые", group="side", state="down", allow_no_selection=False,
            background_normal="", background_down="",
            background_color=get_color_from_hex("#E8B968"),
            color=get_color_from_hex("#121214"), bold=True
        )
        self.btn_black = ToggleButton(
            text="Черные", group="side", allow_no_selection=False,
            background_normal="", background_down="",
            background_color=get_color_from_hex("#2A2A32"),
            color=get_color_from_hex("#F5F0E6"), bold=True
        )
        self.btn_white.bind(state=self._update_side_colors)
        self.btn_black.bind(state=self._update_side_colors)
        side_card.add_widget(self.btn_white)
        side_card.add_widget(self.btn_black)
        self.main_box.add_widget(side_card)

        game_card = DarkCard(orientation="horizontal", size_hint_y=0.09, padding=[14, 6], spacing=10)
        game_lbl = Label(text="Выбор игры:", size_hint_x=0.38, halign="left", color=get_color_from_hex("#A1A1AA"))
        game_lbl.bind(size=game_lbl.setter("text_size"))
        self.profile_spinner = Spinner(
            text="chess_com",
            values=("chess_com", "chess_club", "chess_heroes", "chessis"),
            size_hint_x=0.62, background_normal="",
            background_color=get_color_from_hex("#2A2A32"),
            color=get_color_from_hex("#E8B968"), bold=True
        )
        self.profile_spinner.bind(text=self.on_profile_selected)
        game_card.add_widget(game_lbl)
        game_card.add_widget(self.profile_spinner)
        self.main_box.add_widget(game_card)

        depth_card = DarkCard(orientation="vertical", size_hint_y=0.14, padding=[14, 8], spacing=4)
        self.depth_label = Label(
            text="Глубина: 14 (~2850 ELO)", font_size="15sp",
            color=get_color_from_hex("#F5F0E6"), bold=True
        )
        self.depth_slider = Slider(
            min=6, max=20, value=14, step=1, cursor_size=(24, 24),
            value_track=True, value_track_color=get_color_from_hex("#E8B968")
        )
        self.depth_slider.bind(value=self._on_depth_change)
        depth_card.add_widget(self.depth_label)
        depth_card.add_widget(self.depth_slider)
        self.main_box.add_widget(depth_card)

        res_card = DarkCard(orientation="vertical", size_hint_y=0.34, padding=14, spacing=8)
        res_title = Label(
            text="ЛУЧШИЙ ХОД", size_hint_y=0.2, font_size="12sp",
            color=get_color_from_hex("#A1A1AA"), bold=True
        )
        self.move_big_label = Label(
            text="—", size_hint_y=0.45, font_size="32sp",
            color=get_color_from_hex("#E8B968"), bold=True
        )
        self.eval_label = Label(
            text="Оценка: 0.00 | Ожидание позиции", size_hint_y=0.35,
            font_size="14sp", color=get_color_from_hex("#4ADE80")
        )
        res_card.add_widget(res_title)
        res_card.add_widget(self.move_big_label)
        res_card.add_widget(self.eval_label)
        self.main_box.add_widget(res_card)

        actions_box = BoxLayout(orientation="horizontal", size_hint_y=0.11, spacing=10)
        self.pause_btn = Button(
            text="Пауза авто-сканирования", size_hint_x=0.65,
            background_normal="", background_color=get_color_from_hex("#E8B968"),
            color=get_color_from_hex("#121214"), bold=True,
            on_press=self.toggle_pause
        )
        self.test_btn = Button(
            text="Тест фото", size_hint_x=0.35,
            background_normal="", background_color=get_color_from_hex("#2A2A32"),
            color=get_color_from_hex("#F5F0E6"),
            on_press=self.open_file_chooser
        )
        actions_box.add_widget(self.pause_btn)
        actions_box.add_widget(self.test_btn)
        self.main_box.add_widget(actions_box)

        self.fen_input = TextInput(
            text="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
            multiline=False, size_hint_y=0.07,
            background_color=get_color_from_hex("#1E1E24"),
            foreground_color=get_color_from_hex("#A1A1AA"), font_size="12sp"
        )
        self.main_box.add_widget(self.fen_input)
        self.root_layout.add_widget(self.main_box)

        self.splash_overlay = SplashOverlay()
        self.root_layout.add_widget(self.splash_overlay)

        self.engine = LocalChessEngine(
            on_move_found=self.update_result,
            on_status_update=self.update_status
        )

        Clock.schedule_once(self._hide_splash, 1.8)
        if platform == "android":
            Clock.schedule_interval(lambda dt: sync_from_service(self), 0.8)

        return self.root_layout

    def _hide_splash(self, dt):
        if self.splash_overlay in self.root_layout.children:
            self.root_layout.remove_widget(self.splash_overlay)

    def _update_side_colors(self, *args):
        gold = get_color_from_hex("#E8B968")
        dark = get_color_from_hex("#2A2A32")
        txt_dark = get_color_from_hex("#121214")
        txt_light = get_color_from_hex("#F5F0E6")

        if self.btn_white.state == "down":
            self.btn_white.background_color, self.btn_white.color = gold, txt_dark
            self.btn_black.background_color, self.btn_black.color = dark, txt_light
        else:
            self.btn_black.background_color, self.btn_black.color = gold, txt_dark
            self.btn_white.background_color, self.btn_white.color = dark, txt_light

    def _on_depth_change(self, instance, val):
        d = int(val)
        elo = 1800 + d * 75
        self.depth_label.text = f"Глубина: {d} (~{elo} ELO)"

    def toggle_pause(self, instance):
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.pause_btn.text = "Старт авто-сканирования"
            self.pause_btn.background_color = get_color_from_hex("#2A2A32")
            self.pause_btn.color = get_color_from_hex("#E8B968")
        else:
            self.pause_btn.text = "Пауза авто-сканирования"
            self.pause_btn.background_color = get_color_from_hex("#E8B968")
            self.pause_btn.color = get_color_from_hex("#121214")
        set_service_paused(self.is_paused)

    def on_profile_selected(self, spinner, profile_name):
        self.engine.load_profile(profile_name)
        self.update_status("Готов")

    def get_selected_turn(self) -> str:
        return "w" if self.btn_white.state == "down" else "b"

    def open_file_chooser(self, instance):
        chooser = FileChooserIconView(path=os.getcwd(), filters=["*.png", "*.jpg", "*.jpeg"])
        box = BoxLayout(orientation="vertical")
        btn = Button(text="Распознать", size_hint_y=0.15)
        box.add_widget(chooser)
        box.add_widget(btn)

        popup = Popup(title="Выберите скриншот", content=box, size_hint=(0.9, 0.9))

        def on_select(_):
            if chooser.selection:
                popup.dismiss()
                self.eval_label.text = "Распознаю доску..."
                with open(chooser.selection[0], "rb") as f:
                    self.engine.process_screen_bytes(
                        f.read(),
                        turn=self.get_selected_turn(),
                        depth=int(self.depth_slider.value)
                    )

        btn.bind(on_press=on_select)
        popup.open()

    def update_status(self, message: str):
        loaded_count = len(self.engine.templates)
        self.status_badge.text = f"{message} | {loaded_count}/12"
        self.splash_overlay.status_label.text = f"Статус: {message}"

    def update_result(self, move_uci: str, score_str: str, fen: str, board_box):
        loaded_count = len(self.engine.templates)
        self.status_badge.text = f"Готов | {loaded_count}/12"
        if len(move_uci) >= 4:
            self.move_big_label.text = f"{move_uci[:2]} -> {move_uci[2:4]}"
        else:
            self.move_big_label.text = move_uci
        self.eval_label.text = f"Оценка: {score_str} | Глубина: {int(self.depth_slider.value)}"
        self.fen_input.text = fen
        send_arrow_to_service(move_uci, score_str, board_box, self.get_selected_turn())

    def on_stop(self):
        self.engine.close()

if __name__ == "__main__":
    ChessAssistantApp().run()
