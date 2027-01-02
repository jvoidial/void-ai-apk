# Licensing

VOIDAI is licensed under the **MIT License**. `LICENSE` carries the text and
the copyright line:

```
MIT License

Copyright (c) 2027 VOIDASI
```

- `LICENSE` contains the MIT text.
- `LICENSE-GPL-3.0.txt` contains the GNU GPL version 3 text, shipped for the
  LGPL-3.0 components bundled in the desktop build.
- `THIRD_PARTY_NOTICES.md` lists the third-party components and their licenses.

## Licence layers

Keep these layers separate:

| Layer | Licence or contract |
|---|---|
| Source code in this repository | `MIT` |
| Combined Android, desktop, and terminal binaries | `MIT`, plus the notices for the bundled third-party components |
| Astra weights derived from `Qwen/Qwen3-8B` | Apache-2.0 with the base model notices |
| Hosted service | [docs/TERMS.md][terms] and [docs/PRIVACY.md][privacy] |
| Name and logo | [TRADEMARK.md][trademark] |
| Future proprietary weights or hosted API | Separate written licence; not granted by MIT or Apache |

The hosted terms are a service contract. They do not revoke MIT or Apache
rights, and they do not turn open weights into proprietary weights.

If a proprietary weight set, private fine-tune, or paid API is added later, keep
it in a separate repository or release channel with its own licence. Do not
label it MIT or Apache, and do not describe it as part of the open release.

## Why MIT

MIT is permissive, short, and compatible with every dependency in the build:

- Apache-2.0 libraries, including AndroidX, Material Components, Ktor, and
  kotlinx, can be combined with MIT source and shipped in a binary without a
  copyleft obligation on the combined work.
- The LGPL-3.0 desktop components (`pystray`, `pynput`) keep their own terms and
  notices; MIT source adds no conflict, and the GPL version 3 text ships
  alongside them.
- MIT carries no distribution conflict with the Apple App Store review
  guidelines, so the iOS build can be offered through any channel rather than
  sideload only. Google Play, F-Droid-style sideloading, and direct APK
  installation are equally unaffected.

Earlier releases were published under `GPL-2.0-or-later`, with combined binaries
under `GPL-3.0-or-later`. Those releases keep the terms they were published
with; this licence applies from the release that ships this file onward.

## Distribution notes

- The source for each released binary is the matching Git tag in this
  repository, including the build scripts and Gradle files.
- Keep the copyright and license notices for MIT, BSD, Apache-2.0, LGPL, and
  GPL-2.0-with-Classpath-Exception components.
- Do not remove the Three.js MIT notice from the bundled web UI.
- GrapheneOS, F-Droid-style sideloading, and direct APK installation do not
  require Google Play Services.

This document is a project licensing summary, not legal advice. Have counsel
review the final distribution terms before publishing a store build.

See [docs/COMPLIANCE.md][compliance] for the provider terms, data flows, and
operator hardening checklist. A hosted deployment should publish
[docs/PRIVACY.md][privacy] and [docs/TERMS.md][terms].

[compliance]: https://github.com/jvoidial/void-ai-apk/blob/main/docs/COMPLIANCE.md
[privacy]: https://github.com/jvoidial/void-ai-apk/blob/main/docs/PRIVACY.md
[terms]: https://github.com/jvoidial/void-ai-apk/blob/main/docs/TERMS.md
[trademark]: https://github.com/jvoidial/void-ai-apk/blob/main/TRADEMARK.md
