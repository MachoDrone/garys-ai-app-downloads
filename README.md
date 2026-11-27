# Gary's AI App

A tiny, native Android weather app with a glowing title screen, today's hourly forecast, and a five-day forecast. Weather includes temperature, wind, rain chance, and rainfall in inches.

## Install

[**Download Gary's AI App for Android — v1.0.2**](https://github.com/MachoDrone/garys-ai-app-downloads/releases/latest/download/Garys-AI-App.apk)

1. Open that link on the phone and download the APK.
2. Open the downloaded file. Allow installation from your browser or file manager when Android asks.
3. Open Gary's AI App, select **Hourly**, and choose your city or postal code.

If an old phone browser cannot open the download link, download the APK on a computer and copy it to the phone over USB, then open it in the phone's file manager.

Requires Android 5.0 or newer. Live weather and the full update-installation flow were verified on a stock Android 5.0.2 emulator. Gary's actual phone has not been tested. The same APK supports ARM, ARM64, and x86 phones. No Google account or Play Services required.

The app also ran on an Android 16 emulator, but Google Play Protect rejected the in-app installation there. Its protection settings were left intact. Installation is subject to the phone's normal verification policies.

## Updates

The app checks for new versions when opened (at most once every six hours), with a manual **Check for app updates** option in the top-right menu. It verifies the downloaded APK before opening Android's installer. **Android asks you to approve installation.** Your saved location is retained.

Version 1.0.2 adds secure legacy certificate support and an Android 5/6-compatible installer handoff. If you installed the initial 1.0.0 or 1.0.1 builds on Android 5–7, install the latest APK manually once; subsequent versions use the in-app update flow.

## Privacy and weather

The app has no ads, accounts, analytics, or GPS permission. City searches and forecast coordinates are sent to [Open-Meteo](https://open-meteo.com/). The chosen location and last forecast are saved on the phone. Weather uses °F, mph, and inches; forecast dates use the selected city's local time. Rain amount excludes snow. Rain chance uses precipitation probability and can include snow.

This public repository contains installation downloads and instructions only. The application source is maintained separately in a private repository. Download links are publicly accessible, not confidential links.
