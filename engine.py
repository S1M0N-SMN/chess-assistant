import os
import stat
import threading
from collections import deque

import cv2
import numpy as np
import chess
import chess.engine
from kivy.clock import Clock

class LocalChessEngine:
    PIECE_SYMBOLS = ["wP", "wN", "wB", "wR", "wQ", "wK", "bP", "bN", "bB", "bR", "bQ", "bK"]
    FEN_MAP = {
        "wP": "P", "wN": "N", "wB": "B", "wR": "R", "wQ": "Q", "wK": "K",
        "bP": "p", "bN": "n", "bB": "b", "bR": "r", "bQ": "q", "bK": "k",
    }
    BORDER_OFFSETS = {
        "chess_club": 0.028,
        "chessis": 0.0,
        "chess_com": 0.0,
        "chess_heroes": 0.072,
    }

    def __init__(self, on_move_found, on_status_update=None, base_dir="templates"):
        self.on_move_found = on_move_found
        self.on_status_update = on_status_update
        self.base_dir = base_dir
        self.current_profile = "chess_com"
        self.screenshots = deque(maxlen=5)
        self.templates = {}
        self.lock = threading.Lock()
        self.last_fen = ""
        self.board_box = None
        self.uci_engine = None
        self.engine_path = self._find_android_stockfish()

        try:
            self.load_profile(self.current_profile)
        except Exception as e:
            if self.on_status_update:
                Clock.schedule_once(lambda dt: self.on_status_update(f"Ошибка шаблонов: {e}"))

        threading.Thread(target=self._init_local_stockfish, daemon=True).start()

    def _find_android_stockfish(self) -> str:
        try:
            from jnius import autoclass
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            context = PythonActivity.mActivity
            lib_dir = context.getApplicationInfo().nativeLibraryDir
            so_path = os.path.join(lib_dir, "libstockfish.so")
            if os.path.exists(so_path):
                return so_path
        except Exception:
            pass
        return os.path.abspath("./stockfish")

    def _init_local_stockfish(self):
        if not os.path.exists(self.engine_path):
            if self.on_status_update:
                Clock.schedule_once(lambda dt: self.on_status_update("Движок не найден"))
            return
        try:
            try:
                st = os.stat(self.engine_path)
                os.chmod(self.engine_path, st.st_mode | stat.S_IEXEC)
            except Exception:
                pass
            self.uci_engine = chess.engine.SimpleEngine.popen_uci(self.engine_path)
            self.uci_engine.configure({"Threads": 2, "Hash": 32})
            if self.on_status_update:
                Clock.schedule_once(lambda dt: self.on_status_update("Готов"))
        except Exception as e:
            self.uci_engine = None
            if self.on_status_update:
                Clock.schedule_once(lambda dt: self.on_status_update(f"Ошибка: {e}"))

    def load_profile(self, profile_name: str):
        self.current_profile = profile_name
        self.templates.clear()
        self.last_fen = ""
        profile_dir = os.path.join(self.base_dir, profile_name)
        os.makedirs(profile_dir, exist_ok=True)

        for symbol in self.PIECE_SYMBOLS:
            path = os.path.join(profile_dir, f"{symbol}.png")
            if os.path.exists(path):
                img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
                if img is not None:
                    self.templates[symbol] = img

    def process_screen_bytes(self, image_bytes: bytes, turn: str = "w", depth: int = 14):
        if self.lock.locked():
            return
        nparr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if frame is not None:
            threading.Thread(
                target=self.analyze_frame,
                args=(frame, turn, depth),
                daemon=True
            ).start()

    def analyze_frame(self, frame, turn: str = "w", depth: int = 14):
        with self.lock:
            self.screenshots.append(frame)
            fen = self._recognize_fen(frame, turn=turn)
            if not fen or fen == self.last_fen:
                return

            try:
                board = chess.Board(fen)
                if board.is_valid():
                    self.last_fen = fen
                    move_uci, score_str = self._calculate_local_move(board, depth=depth)
                    if move_uci:
                        Clock.schedule_once(
                            lambda dt: self.on_move_found(move_uci, score_str, fen, self.board_box)
                        )
            except ValueError:
                pass

    def _recognize_fen(self, frame, turn: str = "w") -> str:
        if not self.templates:
            return ""

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        edges = cv2.Canny(blurred, 50, 150)
        contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        best_box = None
        max_area = 0
        for cnt in contours:
            x, y, w, h = cv2.boundingRect(cnt)
            aspect = w / float(h) if h > 0 else 0
            if 0.9 <= aspect <= 1.1 and (w * h) > max_area and w > 200:
                max_area = w * h
                best_box = (x, y, w, h)

        if best_box is None:
            return ""

        self.board_box = best_box
        x, y, w, h = best_box
        square = gray[y:y + h, x:x + w]

        border_pct = self.BORDER_OFFSETS.get(self.current_profile, 0.0)
        b_px = int(w * border_pct)
        board_crop = square[b_px:w - b_px, b_px:w - b_px]

        if turn == "b":
            board_crop = cv2.rotate(board_crop, cv2.ROTATE_180)

        board_side = board_crop.shape[0]
        cell_size = board_side // 8
        margin = int(cell_size * 0.18)
        fen_rows = []

        for row in range(8):
            empty_count = 0
            row_str = ""
            for col in range(8):
                y1, y2 = row * cell_size + margin, (row + 1) * cell_size - margin
                x1, x2 = col * cell_size + margin, (col + 1) * cell_size - margin
                cell = board_crop[y1:y2, x1:x2]

                best_piece = None
                best_score = 0.68

                for symbol, template in self.templates.items():
                    resized_tmpl = cv2.resize(template, (cell.shape[1], cell.shape[0]))
                    res = cv2.matchTemplate(cell, resized_tmpl, cv2.TM_CCOEFF_NORMED)
                    _, max_val, _, _ = cv2.minMaxLoc(res)
                    if max_val > best_score:
                        best_score = max_val
                        best_piece = symbol

                if best_piece:
                    if empty_count > 0:
                        row_str += str(empty_count)
                        empty_count = 0
                    row_str += self.FEN_MAP[best_piece]
                else:
                    empty_count += 1

            if empty_count > 0:
                row_str += str(empty_count)
            fen_rows.append(row_str)

        return f"{'/'.join(fen_rows)} {turn} KQkq - 0 1"

    def analyze_manual_fen(self, fen: str, depth: int = 14):
        threading.Thread(target=self._manual_worker, args=(fen, depth), daemon=True).start()

    def _manual_worker(self, fen: str, depth: int):
        try:
            board = chess.Board(fen)
            move_uci, score_str = self._calculate_local_move(board, depth)
        except ValueError:
            move_uci, score_str = "", "Неверный FEN"
        Clock.schedule_once(lambda dt: self.on_move_found(move_uci, score_str, fen, None))

    def _calculate_local_move(self, board: chess.Board, depth: int):
        if self.uci_engine is None:
            self._init_local_stockfish()
            if self.uci_engine is None:
                return "", "Оффлайн"
        try:
            info = self.uci_engine.analyse(board, chess.engine.Limit(depth=depth))
            best_move = info["pv"][0].uci()
            pov_score = info["score"].white()
            if pov_score.is_mate():
                score_str = f"M{pov_score.mate()}"
            else:
                cp = pov_score.score() / 100.0
                score_str = f"{cp:+.2f}"
            return best_move, score_str
        except Exception:
            return "", "Ошибка"

    def close(self):
        if self.uci_engine:
            try:
                self.uci_engine.quit()
            except Exception:
                pass
