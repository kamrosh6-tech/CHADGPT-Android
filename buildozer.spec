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
android.archs = arm64-v8a
requirements = python3,kivy==2.3.2
android.accept_sdk_license = True
android.allow_backup = True
android.backup_rules =

# Fixed python-for-android version for the charset-normalizer wheel fix
p4a.branch = develop
p4a.commit = 9562d1b4f306d0af1e76991c711114010dea4152
p4a.local_recipes = %(source.dir)s/p4a-recipes

[buildozer]
log_level = 2
warn_on_root = 1
