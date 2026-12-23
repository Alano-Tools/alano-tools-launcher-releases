# Alano Tools Launcher — Official Releases & Installers

> **Desktop Product Manager & License Companion for the Alano Tools Post-Production Suite.**

---

## ⚡ Overview

The **Alano Tools Launcher** is the centralized desktop hub for installing, updating, and managing Alano Tools software across macOS and Windows:
- **On-Demand Installations**: Lightweight installer (about 4 MB on Windows and 5 MB on macOS); downloads only the tools you choose.
- **Background Service Management**: Supervises the background services that the installed tools need.
- **License & Seat Management**: Sign in once to activate your access, with up to 2 computers per account.

---

## 🚀 Official Downloads

Download the latest installer directly for your platform:

| Platform | Architecture | Installer Asset | Direct Download Link |
| :--- | :--- | :--- | :--- |
| **Windows 10 / 11** | x64 | `AlanoTools-Setup.exe` | [Download for Windows (.exe)](https://dl.alanotools.com/launcher/latest/windows-x64/AlanoTools-Setup.exe) |
| **macOS 12.0+** | Apple Silicon (ARM64) | `AlanoTools.dmg` | [Download for macOS (.dmg)](https://dl.alanotools.com/launcher/latest/macos-arm64/AlanoTools.dmg) |

---

## 🧭 Installation

**Windows**
1. Download `AlanoTools-Setup.exe` and [check the file](#%EF%B8%8F-verification--integrity).
2. Open it. SmartScreen may show "Windows protected your PC": click **More info**, then **Run anyway**.
3. Follow the installer and sign in with your Alano Tools account.

**macOS**
1. Download `AlanoTools.dmg` and [check the file](#%EF%B8%8F-verification--integrity).
2. Open it and drag the app to the **Applications** folder.
3. Open the app. If macOS says that it cannot verify it, close the message, open **System Settings → Privacy & Security** and click **Open Anyway**. On older versions of macOS, right-click the app and choose **Open**.
4. Sign in with your Alano Tools account.

These warnings appear because the current installers do not carry a Microsoft or Apple developer certificate, and the app is not notarized by Apple. Only continue if the file came from the links on this page and its SHA-256 matches.

---

## 🛡️ Verification & Integrity

Calculate the SHA-256 of the file you downloaded:

**Windows (PowerShell):**

```powershell
Get-FileHash .\AlanoTools-Setup.exe -Algorithm SHA256
```

**macOS (Terminal):**

```bash
shasum -a 256 AlanoTools.dmg
```

Compare the result with the `sha256` field published for the current version: [Windows](https://dl.alanotools.com/manifests/launcher/stable/windows-x64.json) · [macOS](https://dl.alanotools.com/manifests/launcher/stable/macos-arm64.json). For version **1.2.0**, the values are:

| File | SHA-256 |
| :--- | :--- |
| `AlanoTools-Setup.exe` | `11ea97ca2f55ff5560a4f02012d253f694675c32bb4553115e26565c7da1e154` |
| `AlanoTools.dmg` | `f0ff970a9e87cd12769f2e5abd5b144a01ce96030670067cf666b38874fce92d` |

If the values differ, delete the file and download it again. Upper and lower case letters do not matter.

---

## 🗄️ Archive

Current downloads and updates come from `dl.alanotools.com`. This GitHub repository is an archive: release notes and previous versions are in the [Releases tab](https://github.com/Alano-Tools/alano-tools-launcher-releases/releases). For everyday use, install the latest version.

---

## 📄 Terms & Licensing

Alano Tools Launcher is proprietary software developed by **Alano Tools**.  
All rights reserved. For account access, license keys, and support, visit [alanotools.com](https://www.alanotools.com).
