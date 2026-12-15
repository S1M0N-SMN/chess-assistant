import os
from kivy.app import App
from kivy.clock import Clock
from kivy.utils import platform
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.slider import Slider
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.popup import Popup
from kivy.uix.filechooser import FileChooserIconView

from engine import LocalChessEngine

class ChessAssistantApp(App):
    def build(self):
        self.engine = LocalChessEngine(
            on_move_found=self.update_result,
            on_status_update=self.update_status
        )

        self.layout = BoxLayout(orientation="vertical", padding=15, spacing=10)

        engine_ok = "Готов" if self.engine.uci_engine else "Не найден!"
        loaded_count = len(self.engine.templates)
        self.status_label = Label(
            text=f"Движок: {engine_ok} | Шаблоны: {loaded_count}/12 | Кэш: 0/5",
            size_hint_y=0.07,
            color=(0.7, 0.9, 0.7, 1)
        )

        self.profile_spinner = Spinner(
            text="chess_com",
            values=("chess_com", "chess_club", "chess_heroes", "chessis"),
            size_hint_y=0.09,
            background_color=(0.35, 0.35, 0.5, 1)
        )
        self.profile_spinner.bind(text=self.on_profile_selected)

        side_box = BoxLayout(orientation="horizontal", size_hint_y=0.09, spacing=10)
        self.btn_white = ToggleButton(
            text="Играю за Белых", group="side", state="down", allow_no_selection=False
        )
        self.btn_black = ToggleButton(
            text="Играю за Черных", group="side", allow_no_selection=False
        )
        side_box.add_widget(self.btn_white)
        side_box.add_widget(self.btn_black)

        btn_box = BoxLayout(orientation="horizontal", size_hint_y=0.11, spacing=10)
        self.load_btn = Button(
            text="Загрузить скриншот",
            background_color=(0.25, 0.55, 0.85, 1),
            on_press=self.open_file_chooser
        )
        self.manual_btn = Button(
            text="Локальный анализ FEN",
            background_color=(0.25, 0.75, 0.45, 1),
            on_press=self.on_manual_analyze
        )
        btn_box.add_widget(self.load_btn)
        btn_box.add_widget(self.manual_btn)

        self.fen_input = TextInput(
            text="rnbqkbnr/pppppppp/8/8/4P3/8/PPPP1PPP/RNBQKBNR b KQkq - 0 1",
            multiline=True,
            size_hint_y=0.22
        )

        self.depth_label = Label(text="Глубина анализа (Depth): 12", size_hint_y=0.07)
        self.depth_slider = Slider(min=6, max=20, value=12, step=1, size_hint_y=0.07)
        self.depth_slider.bind(
            value=lambda _, v: setattr(self.depth_label, "text", f"Глубина анализа (Depth): {int(v)}")
        )

        self.result_label = Label(
            text="Включите службу в Спец. возможностях или загрузите кадр",
            font_size="18sp",
            size_hint_y=0.28
        )

        self.layout.add_widget(self.status_label)
        self.layout.add_widget(self.profile_spinner)
        self.layout.add_widget(side_box)
        self.layout.add_widget(btn_box)
        self.layout.add_widget(self.fen_input)
        self.layout.add_widget(self.depth_label)
        self.layout.add_widget(self.depth_slider)
        self.layout.add_widget(self.result_label)

        # Запускаем фоновый опрос AccessibilityService на Android
        if platform == "android":
            Clock.schedule_interval(self.poll_accessibility_service, 0.8)

        return self.layout

    def poll_accessibility_service(self, dt):
        try:
            from jnius import autoclass
            Service = autoclass("org.test.chessbot.ChessAccessibilityService")
            img_bytes = Service.latestScreenBytes

            if img_bytes is not None:
                Service.latestScreenBytes = None
                pkg = str(Service.currentGamePackage)

                target_profile = None
                if "club" in pkg:
                    target_profile = "chess_club"
                elif "hero" in pkg:
                    target_profile = "chess_heroes"
                elif "chessis" in pkg:
                    target_profile = "chessis"
                elif "chess" in pkg:
                    target_profile = "chess_com"

                if target_profile and self.engine.current_profile != target_profile:
                    self.profile_spinner.text = target_profile
                    self.engine.load_profile(target_profile)

                self.engine.process_screen_bytes(
                    bytes(img_bytes),
                    turn=self.get_selected_turn(),
                    depth=int(self.depth_slider.value)
                )
        except Exception:
            pass

    def send_arrow_to_overlay(self, move_uci: str, board_box):
        if platform != "android" or not board_box or len(move_uci) < 4:
            return
        try:
            from jnius import autoclass
            Service = autoclass("org.test.chessbot.ChessAccessibilityService")
            x, y, w, h = board_box
            cell = w / 8.0
            files = "abcdefgh"

            c1, r1 = files.index(move_uci[0]), 8 - int(move_uci[1])
            c2, r2 = files.index(move_uci[2]), 8 - int(move_uci[3])

            if self.get_selected_turn() == "b":
                c1, r1 = 7 - c1, 7 - r1
                c2, r2 = 7 - c2, 7 - r2

            sx, sy = x + (c1 + 0.5) * cell, y + (r1 + 0.5) * cell
            ex, ey = x + (c2 + 0.5) * cell, y + (r2 + 0.5) * cell
            Service.arrowCoords = [float(sx), float(sy), float(ex), float(ey)]
        except Exception:
            pass

    def on_profile_selected(self, spinner, profile_name):
        self.engine.load_profile(profile_name)
        self.update_status(f"Выбрана игра: {profile_name}")

    def get_selected_turn(self) -> str:
        return "w" if self.btn_white.state == "down" else "b"

    def open_file_chooser(self, instance):
        chooser = FileChooserIconView(path=os.getcwd(), filters=["*.png", "*.jpg", "*.jpeg"])
        box = BoxLayout(orientation="vertical")
        btn = Button(text="Распознать и найти ход", size_hint_y=0.15)
        box.add_widget(chooser)
        box.add_widget(btn)

        popup = Popup(title="Выберите скриншот шахмат", content=box, size_hint=(0.9, 0.9))

        def on_select(_):
            if chooser.selection:
                popup.dismiss()
                self.result_label.text = "Распознаю доску..."
                with open(chooser.selection[0], "rb") as f:
                    self.engine.process_screen_bytes(
                        f.read(),
                        turn=self.get_selected_turn(),
                        depth=int(self.depth_slider.value)
                    )

        btn.bind(on_press=on_select)
        popup.open()

    def on_manual_analyze(self, instance):
        self.result_label.text = "Считаю ход на процессоре телефона..."
        fen = self.fen_input.text.strip()
        depth = int(self.depth_slider.value)
        self.engine.analyze_manual_fen(fen, depth=depth)

    def update_status(self, message: str):
        cache_len = len(self.engine.screenshots)
        loaded_count = len(self.engine.templates)
        engine_ok = "Готов" if self.engine.uci_engine else "Ошибка!"
        self.status_label.text = f"Движок: {engine_ok} | Шаблоны: {loaded_count}/12 | Кэш: {cache_len}/5"
        self.result_label.text = message

    def update_result(self, move: str, fen: str, board_box):
        cache_len = len(self.engine.screenshots)
        loaded_count = len(self.engine.templates)
        engine_ok = "Готов" if self.engine.uci_engine else "Ошибка!"
        self.status_label.text = f"Движок: {engine_ok} | Шаблоны: {loaded_count}/12 | Кэш: {cache_len}/5"

        box_text = f"\nКоординаты доски: {board_box}" if board_box else ""
        self.result_label.text = f"Лучший ход: {move}{box_text}"
        self.fen_input.text = fen

        clean_move = move.split()[0]
        self.send_arrow_to_overlay(clean_move, board_box)

    def on_stop(self):
        self.engine.close()

if __name__ == "__main__":
    ChessAssistantApp().run()
