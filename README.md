# Gary's AI App

A tiny, native Android weather app with a glowing title screen, today's hourly forecast, and a five-day forecast. Weather includes temperature, wind, rain chance, and rainfall in inches.

## Install

[**Download Gary's AI App for Android**](https://github.com/MachoDrone/garys-ai-app-downloads/releases/latest/download/Garys-AI-App.apk)

1. Open that link on the phone and download the APK.
2. Open the downloaded file. Allow installation from your browser or file manager when Android asks.
3. Open Gary's AI App, select **Hourly**, and choose your city or postal code.

Requires Android 5.0 or newer. Tested on Android 5.0.2 and Android 16 emulators; the specific phone has not been tested. The same APK supports ARM, ARM64, and x86 phones. No Google account or Play Services required.

## Updates

The app checks for new versions when opened (at most once every six hours), with a manual **Check for app updates** option in the top-right menu. It verifies the downloaded APK before opening Android's installer. **Android asks you to approve installation.** Your saved location is retained.

## Privacy and weather

The app has no ads, accounts, analytics, or GPS permission. City searches and forecast coordinates are sent to [Open-Meteo](https://open-meteo.com/). The chosen location and last forecast are saved on the phone. Weather uses °F, mph, and inches; forecast dates use the selected city's local time. Rain amount excludes snow. Rain chance uses precipitation probability and can include snow.

This public repository contains installation downloads and instructions only. The application source is maintained separately in a private repository. Download links are publicly accessible, not confidential links.
