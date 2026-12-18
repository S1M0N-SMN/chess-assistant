[app]
title = Chess Assistant
package.name = chessbot
package.domain = org.test
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,xml,java,so
source.include_patterns = templates/*/*,res/*/*,java/*/*/*/*,libs/*/*
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
version = 1.0
requirements = python3,kivy,numpy,opencv,chess,pyjnius
orientation = portrait
fullscreen = 0

android.presplash_color = #121214
android.permissions = SYSTEM_ALERT_WINDOW,BIND_ACCESSIBILITY_SERVICE
android.api = 33
android.minapi = 26
android.ndk = 26b
android.build_tools_version = 33.0.2
android.accept_sdk_license = True
android.archs = arm64-v8a
android.add_src = java
android.add_resources = res
android.add_libs_arm64_v8a = libs/arm64-v8a/*.so

[buildozer]
log_level = 2
warn_on_root = 1
