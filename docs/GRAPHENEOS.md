# GrapheneOS and de-Googled Android

VOIDAI does not depend on Google Play Services. The release APK uses the
system WebView and the user's browser for GitHub OAuth.

## Install

1. Download `VOID-AI-Odyssey-1.8.14-release.apk` from the latest GitHub release.
2. Verify the SHA-256 sidecar.
3. Allow installs from the file manager or browser used to open the APK.
4. Install over an older VOIDAI build signed with the same certificate.

With ADB:

```sh
adb install -r VOID-AI-Odyssey-1.8.14-release.apk
```

## Compatibility check

The source contains no `com.google.android.gms`, Firebase, SafetyNet, or Play
Integrity dependency. The app requests only:

- `INTERNET`
- `ACCESS_NETWORK_STATE`
- `RECORD_AUDIO`

It does not request camera permission. Photos come from the gallery.

## Known device-dependent behavior

- **Sign-in** opens the default browser through Android Custom Tabs. It does not
  need Google Play Services.
- **Voice dictation** uses Android's speech-recognition intent. GrapheneOS does
  not bundle a speech recognizer by default. If none is installed, typing still
  works; the app reports that voice input is unavailable.
- **Local Whisper** is optional and uses the URL configured in the app. Plain
  HTTP is enabled for local network endpoints.
- **WebGL Builder/Simulator** depends on the system WebView's WebGL support.

## Distribution

Direct APK sideloading is supported. F-Droid packaging is not included yet;
F-Droid would need reproducible-build metadata and a review of the app's
network services. The GitHub release is the current supported channel.
