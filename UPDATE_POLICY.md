# CHADGPT V5.9 update and data policy

- Android application ID is `org.chadgpt.chadgptmobile`; do not change it for in-place updates.
- A release update must be signed with the same release key as the installed release. A debug APK is for testing and may not update a differently signed installed app.
- The V5.8 app-private memory filename remains `chadgpt_memory.gz`.
- HMAC key, audit log, research config, provider config and backup directory retain their V5.8 names/locations.
- Memory loading is read-only; saving uses the engine's atomic temporary-file replacement and backup mechanism.
- The engine is bundled as `engines/engine_v5_9.py`; no downloaded Python code or `.pyc` engine is executed.
- No background service, wake-word listener, microphone recording or hidden tracking.
- Research and model calls happen only after explicit user action and are cancelled when the app pauses.
- Humanity Core, privacy, consent, honesty and non-harm remain mandatory.
