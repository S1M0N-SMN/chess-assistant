[app]
title = Chess Assistant
package.name = chessbot
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,xml,java
source.include_patterns = stockfish,templates/*/*,res/*/*,java/*/*/*/*
version = 1.0
requirements = python3,kivy,opencv,numpy,chess,pyjnius
orientation = portrait
fullscreen = 0

android.permissions = SYSTEM_ALERT_WINDOW,BIND_ACCESSIBILITY_SERVICE
android.api = 33
android.minapi = 26
android.ndk = 25b
android.archs = arm64-v8a
android.add_src = java
android.add_resources = res

[buildozer]
log_level = 2
warn_on_root = 1

