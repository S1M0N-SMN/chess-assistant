[app]
title = Chess Assistant
package.name = chessbot
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,xml,java
source.include_patterns = stockfish,templates/*/*,res/*/*,java/*/*/*/*
version = 1.0
requirements = python3==3.11.5,kivy==2.3.0,numpy==1.26.4,opencv==4.8.1.78,chess,pyjnius
orientation = portrait
fullscreen = 0

android.permissions = SYSTEM_ALERT_WINDOW,BIND_ACCESSIBILITY_SERVICE
android.api = 33
android.minapi = 26
android.ndk = 25b
android.build_tools_version = 33.0.2
android.accept_sdk_license = True
android.archs = arm64-v8a
android.add_src = java
android.add_resources = res

[buildozer]
log_level = 2
warn_on_root = 1
