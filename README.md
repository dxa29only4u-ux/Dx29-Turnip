# Dx29 Turnip Launcher

Android launcher shell for configuring launch profiles around the **Naruto Shippuden: Ultimate Ninja Storm 4 PC native Android port**.

## Current scope (0.1.0)
- Native Android application shell.
- Balanced, Performance, and Compatibility profile selection.
- Local persistence for selected profile.
- Basic Android version reporting.
- GitHub Actions debug APK build.

## Important limitations
This first build does not bundle or replace GPU drivers, change kernel scheduling, overclock hardware, patch the game, or guarantee FPS gains. Android apps cannot safely apply arbitrary system-wide driver changes without platform-specific support and privileges.

## Build
GitHub Actions runs the Gradle assembleDebug task on pushes to main and manual workflow dispatches. The APK is uploaded as the Dx29-Turnip-debug artifact.

## Next integration step
Confirm the Android package name and how the native port is started. Then implement safe game detection/launching and only expose runtime options supported by the actual port/device.
