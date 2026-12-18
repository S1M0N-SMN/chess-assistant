from kivy.utils import platform

def set_service_paused(paused: bool):
    if platform != "android":
        return
    try:
        from jnius import autoclass
        Service = autoclass("org.test.chessbot.ChessAccessibilityService")
        Service.isPaused = paused
    except Exception:
        pass

def sync_from_service(app):
    if platform != "android":
        return
    try:
        from jnius import autoclass
        Service = autoclass("org.test.chessbot.ChessAccessibilityService")

        if bool(Service.isPaused) != app.is_paused:
            app.toggle_pause(None)

        java_turn = str(Service.currentTurn)
        if java_turn == "w" and app.btn_white.state != "down":
            app.btn_white.state = "down"
        elif java_turn == "b" and app.btn_black.state != "down":
            app.btn_black.state = "down"

        if app.is_paused:
            return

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

            if target_profile and app.engine.current_profile != target_profile:
                app.profile_spinner.text = target_profile
                app.engine.load_profile(target_profile)

            app.engine.process_screen_bytes(
                bytes(img_bytes),
                turn=app.get_selected_turn(),
                depth=int(app.depth_slider.value)
            )
    except Exception:
        pass

def send_arrow_to_service(move_uci: str, score_str: str, board_box, turn: str):
    if platform != "android":
        return
    try:
        from jnius import autoclass
        Service = autoclass("org.test.chessbot.ChessAccessibilityService")
        Service.latestMoveText = f"♞ {move_uci[:2]}→{move_uci[2:4]} ({score_str})"

        if board_box and len(move_uci) >= 4:
            x, y, w, h = board_box
            cell = w / 8.0
            files = "abcdefgh"
            c1, r1 = files.index(move_uci[0]), 8 - int(move_uci[1])
            c2, r2 = files.index(move_uci[2]), 8 - int(move_uci[3])

            if turn == "b":
                c1, r1 = 7 - c1, 7 - r1
                c2, r2 = 7 - c2, 7 - r2

            sx, sy = x + (c1 + 0.5) * cell, y + (r1 + 0.5) * cell
            ex, ey = x + (c2 + 0.5) * cell, y + (r2 + 0.5) * cell
            Service.arrowCoords = [float(sx), float(sy), float(ex), float(ey)]
    except Exception:
        pass
