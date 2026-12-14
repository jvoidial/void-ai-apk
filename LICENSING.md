# Licensing

VOIDAI is licensed under the **GNU General Public License, version 2 or
(at your option) any later version** (`GPL-2.0-or-later`).

- `LICENSE` contains the GPL version 2 text.
- `LICENSE-GPL-3.0.txt` contains the GPL version 3 text.
- `THIRD_PARTY_NOTICES.md` lists the third-party components and their licenses.

## Licence layers

Keep these layers separate:

| Layer | Licence or contract |
|---|---|
| Source code in this repository | `GPL-2.0-or-later` |
| Combined Android, desktop, and terminal binaries | `GPL-3.0-or-later`, using the "or later" option |
| Astra weights derived from `openai/gpt-oss-20b` | Apache-2.0 with the base model notices |
| Hosted service | [docs/TERMS.md](docs/TERMS.md) and [docs/PRIVACY.md](docs/PRIVACY.md) |
| Name and logo | [TRADEMARK.md](TRADEMARK.md) |
| Future proprietary weights or hosted API | Separate written licence; not granted by GPL or Apache |

The hosted terms are a service contract. They do not revoke GPL or Apache
rights, and they do not turn open weights into proprietary weights.

If a proprietary weight set, private fine-tune, or paid API is added later, keep
it in a separate repository or release channel with its own licence. Do not
label it GPL or Apache, and do not describe it as part of the open release.

## Why GPL-2.0-or-later instead of GPL-2.0-only

The Android application links Apache-2.0 libraries, including AndroidX,
Material Components, Ktor, and kotlinx. Apache-2.0 is compatible with GPLv3,
but not with GPLv2-only.

The VOIDAI source is offered under `GPL-2.0-or-later`. A binary distribution
that combines the source with Apache-2.0 libraries is distributed under
`GPL-3.0-or-later`, which is one of the later-version options allowed by the
source license. This keeps the source under the GPLv2-or-later terms while
respecting the Apache-2.0 patent and notice conditions.

If you need a GPL-2.0-only distribution, the Apache-2.0 Android dependencies
must be replaced or removed first. That is not the current build.

The desktop executable bundles LGPL-3.0 components (`pystray` and `pynput`).
It is therefore distributed under `GPL-3.0-or-later`, using the "or later"
option in the project license. The desktop source remains available under
`GPL-2.0-or-later`.

## Distribution notes

- The source for each released binary is the matching Git tag in this
  repository, including the build scripts and Gradle files.
- Keep the copyright and license notices for MIT, BSD, Apache-2.0, and
  GPL-2.0-with-Classpath-Exception components.
- Do not remove the Three.js MIT notice from the bundled web UI.
- GPLv2 and GPLv3 have known conflicts with Apple App Store distribution terms.
  Direct IPA sideloading is supported; App Store distribution needs a separate
  legal review or a separate commercial license.
- GrapheneOS, F-Droid-style sideloading, and direct APK installation do not
  require Google Play Services.

This document is a project licensing summary, not legal advice. Have counsel
review the final distribution terms before publishing a store build.

See [docs/COMPLIANCE.md](docs/COMPLIANCE.md) for the provider terms, data flows,
and operator hardening checklist. A hosted deployment should publish
[docs/PRIVACY.md](docs/PRIVACY.md) and [docs/TERMS.md](docs/TERMS.md).
