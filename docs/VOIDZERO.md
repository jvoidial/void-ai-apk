# VoidZero Toolchain Compatibility

VoidZero's open-source toolchain is MIT-licensed, the same terms this project
ships under:

| Tool | License | Status in VOIDAI |
|---|---|---|
| Vite | MIT | Recommended after the WebView JS is modularized |
| Vitest | MIT | Recommended after pure JS helpers are extracted |
| Oxlint | MIT | Recommended as the first lint upgrade |
| Oxfmt | MIT | Recommended with Oxlint |
| Rolldown | MIT | Comes through Vite 8; do not add separately |
| Vite+ | MIT | Optional; not needed for one WebView app |
| Void SDK / CLI / platform | MIT code, separate hosted-service terms | Not adopted; VOIDAI has its own Void-style CLI in `docs/CLI.md` |

## Why the WebView is not on Vite yet

`android-app/app/src/main/assets/index.html` is loaded from
`file:///android_asset/` and contains inline scripts, native bridge calls, CSP
rules, and a bundled Three.js build. A Vite migration changes asset paths and
loading behavior. Do it only after the inline JavaScript is split into modules
and the existing tests still pass.

## Recommended order

1. Keep the current WebView build.
2. Extract pure helpers from `index.html` into ES modules.
3. Add Vitest tests for those modules.
4. Add Oxlint and Oxfmt for the extracted modules and the Worker.
5. Add Vite as the build step and verify the APK still loads its local assets.
6. Consider Vite+ only after the Vite build is stable.

## Void platform

VOIDAI already uses a Cloudflare Worker, Supabase, and native Android/iOS
wrappers. Void is a separate Vite-native deployment platform. Adopting it would
create a second deployment path rather than improve the current one. The SDK is
MIT, but the hosted platform has its own service terms.

## License notices

If any VoidZero tool becomes a shipped dependency, add it to
`THIRD_PARTY_NOTICES.md` with its MIT copyright notice. Dev-only tools do not
change the APK or IPA license, but keeping the notice current avoids surprises.

## VOIDAI's own CLI

VOIDAI now has a grouped CLI and SDK with the same ergonomics as `void`:
`voidai init`, `voidai info`, `voidai doctor`, `voidai auth`, `voidai chat`,
`voidai deploy`, and resource commands for the Worker. It is implemented in
`python-src/voidai/commands.py` and documented in [CLI.md](CLI.md).

This is deliberately not a fork of Void. It deploys the existing Cloudflare
Worker and builds the Android/iOS clients; it does not provision D1 databases,
Workers for Platforms, or a multi-tenant control plane.
