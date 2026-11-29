[app]
title = Vault
package.name = vaultpm
package.domain = org.example
source.dir = .
source.include_exts = py,png
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #0B1230
version = 0.1
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0
p4a.branch = v2024.01.21
android.ndk = 25b
orientation = portrait
fullscreen = 0
android.permissions =
android.api = 33
android.minapi = 21
android.archs = arm64-v8a
android.accept_sdk_license = True
android.allow_backup = False

[buildozer]
log_level = 2
warn_on_root = 1
