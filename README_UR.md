# CHADGPT Android App — V5.8 shell

## What this package is
This is the first native-style Kivy Android application shell around the CHADGPT V5.8 research engine.
It provides a touch interface for:
- Public web research (foreground only)
- Reading bounded public HTTPS pages
- Showing extracted evidence and source URLs
- Explicit user-consent before saving evidence as UNVERIFIED
- Manual learning and local memory search
- Status and save controls

It is a prototype, not a compiled APK. The source was assembled for a Buildozer Android build.
Kivy/Android packaging has not been built or tested on a physical phone in this environment.

## Persistent app identity and future updates
- Android application ID: `org.chadgpt.chadgptmobile`
- App version: `5.8.0`
- Future app releases must keep the exact same application ID and signing key.
- Increase Android `version` / versionCode for every release.
- Install each newer APK over the existing app. Do not uninstall the old app.
- Android then preserves the app-private data directory, including CHADGPT memory.
- Never change package identity or signing key for normal upgrades.

Important: Android will only accept an APK update if it is signed with the same signing key and has a higher versionCode. Keep the release keystore backed up securely.

## Build on Linux
1. Install Python 3, Java 17, Git, and Buildozer prerequisites.
2. In this folder run:
   `pip install buildozer`
3. Then run:
   `buildozer android debug`
4. The APK will normally appear under `bin/`.
5. Install the APK on the Android phone and grant internet permission if prompted.

Buildozer may need SDK/NDK downloads and can take a while on the first build.

## Updating the app in future
For V5.9 / V6.0, update the engine and UI in this same project, keep:
- `package.name = chadgptmobile`
- `package.domain = org.chadgpt`
- the same signing keystore
- an incremented versionCode/version

Build a new APK and install it over the old CHADGPT app. The app-private memory directory is retained by Android when the package and signing key match.

## Data and privacy
- Memory is stored in the app's private data directory.
- Internet research only runs while the app is active.
- The app does not implement always-on microphone listening.
- This initial shell does not implement GPS.
- The app does not execute webpage scripts or arbitrary downloaded files.
- Evidence saved from web research is explicitly labelled UNVERIFIED.
- App-level checks are not a perfect security boundary.

## Important migration note
The Python/Pydroid V5.8 memory is stored in Pydroid's private directory. Android apps cannot silently read another app's private files.
To migrate it into the APK app, a future migration/import screen is needed; do not uninstall Pydroid or delete old memory files.
