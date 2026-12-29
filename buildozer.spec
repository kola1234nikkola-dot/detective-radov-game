[app]
title = Детектив Про Радова
package.name = detectiveradov
package.domain = org.radov
source.dir = .
source.include_exts = py,png,jpg,wav,ogg,kv,atlas,txt,json,mp3,ttf
icon.filename = %(source.dir)s/icon.png
version = 1.0.0
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
backup = True
android.api = 33
android.ndk = 25b
android.build_tools = 34.0.0
android.minapi = 21
android.archs = arm64-v8a,armeabi-v7a
p4a.branch = release-2024.01.21

[buildozer]
log_level = 2
warn_on_root = 0
android.accept_sdk_license = True
