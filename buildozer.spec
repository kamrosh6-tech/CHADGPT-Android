[app]
title = CHADGPT
package.name = chadgptmobile
package.domain = org.chadgpt
source.dir = .
source.include_exts = py,kv,json,md,gz
version = 6.0.0
requirements = python3,kivy==2.3.2,plyer
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION
android.api = 35
android.minapi = 24
android.archs = arm64-v8a
android.ndk = 25b
android.accept_sdk_license = True
android.allow_backup = True
android.enable_androidx = True

# Preserve the previously tested V5.8 Android build toolchain.
p4a.branch = develop
p4a.commit = 9562d1b4f306d0af1e76991c711114010dea4152
p4a.local_recipes = %(source.dir)s/p4a-recipes

[buildozer]
log_level = 2
warn_on_root = 1
