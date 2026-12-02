[app]
title = CHADGPT
package.name = chadgptmobile
package.domain = org.chadgpt
source.dir = .
source.include_exts = py,kv,json,txt,gz
version = 5.8.0
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.api = 35
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
requirements = python3,kivy==2.3.0
android.accept_sdk_license = True
android.allow_backup = True
android.backup_rules =

[buildozer]
log_level = 2
warn_on_root = 1
