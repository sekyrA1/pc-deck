# PC Deck

Turn your smartphone into a wireless **Stream Deck** to control your Windows PC over your local Wi-Fi network.

- **`server/`**: Lightweight Python receiver (FastAPI + WebSocket + `pynput`) with a system tray icon and a local web dashboard to create, edit, and test custom buttons (global hotkeys like mute Discord/TeamSpeak, media/volume keys, launching apps/URLs, or running terminal commands).
- **`mobile/`**: React Native (Expo) mobile app that connects to your PC over WebSocket and syncs your button grid in real time.

---

## Quick Install (End Users)

Download the installers from the **[Releases](../../releases)** page:

1. **PC (Windows):** Run `PC-Deck-Setup.exe` (standard Windows installer) or `PC-Deck-Server.exe` (portable). The command dashboard opens automatically at `http://localhost:8765`.
2. **Phone (Android):** Install `PC-Deck.apk`, connect to the same Wi-Fi network as your PC, enter the local IP shown on the PC dashboard, and tap **Connect**.

> **Note:** If Windows Defender Firewall prompts on first launch, allow access on **Private networks**.

---

## Automated GitHub Releases

This repository includes [`.github/workflows/release.yml`](.github/workflows/release.yml), which automatically builds **`PC-Deck-Setup.exe`**, **`PC-Deck-Server.exe`**, and **`PC-Deck.apk`** and attaches them to a GitHub Release whenever a version tag (`v*`) is pushed:

```powershell
git tag v1.0.0
git push origin v1.0.0
```

---

## Local Development

### PC Server
```powershell
cd server
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

### Mobile App
```powershell
cd mobile
npm install
npx expo start
```
