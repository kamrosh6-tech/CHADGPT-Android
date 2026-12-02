# CHADGPT Android V5.9

V5.9 purane V5.8 graphical app structure ko preserve karta hai: `main.py`, `engines/engine_v5_9.py`, `buildozer.spec`, aur GitHub Actions workflow.

## V5.9 mein important changes

- App shell pehle open hota hai; engine aur memory background startup thread mein initialize hote hain.
- Engine import/startup fail ho to app seedha band hone ke bajaye diagnostic screen aur `startup.log` deta hai.
- V5.8 Android app-private memory path `chadgpt_memory.gz` (legacy fallback: `chadgpt_v5_8_memory.gz`), HMAC key, audit log, provider config aur backups preserve kiye gaye hain.
- Engine normal `.py` source ke taur par APK mein bundle hota hai; runtime `.pyc`/dynamic file copy nahi hoti.
- Android package ID `org.chadgpt.chadgptmobile` rakha gaya hai.
- Android min API 24, target API 35, ARM64 build.
- Research/provider calls sirf user action par; app pause hote hi active work cancel hota hai.
- Microphone permission hata di gayi hai kyun ke app mein always-on listening nahi hai.
- Memory aur web evidence ka source/uncertainty record hota hai.

## Build

Repository ke root mein is folder ke contents rakhein, phir GitHub Actions mein **Build CHADGPT V5.9 Android APK** run karein.

Local Linux build:

```bash
buildozer -v android debug
```

## Device test se pehle

1. Pehle existing V5.8 app ka memory export/backup rakhein.
2. Confirm karein installed app ID `org.chadgpt.chadgptmobile` hai.
3. Same release signing key zaroori hai agar in-place update chahiye. Debug APK signing alag ho sakti hai.
4. Fresh install aur update install dono alag test hain.
5. App open, local memory search, learn/save, restart persistence, provider, research, pause/resume aur location permission test karein.

## Limitations

- App mein bundled large language model nahi hai. Generative chat ke liye user-configured public HTTPS OpenAI-compatible provider chahiye.
- API key app-private storage mein hai; Android Keystore encryption abhi wired nahi.
- Host compile/smoke tests Android device runtime test ka replacement nahi hain.
- Android APK build aur actual handset crash-free behavior abhi verify karna baqi hai.
