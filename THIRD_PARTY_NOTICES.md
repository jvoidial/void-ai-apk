# Third-Party Notices

VOIDAI is distributed under `MIT`. This file records the
third-party components used by the project. It does not replace the full
license text shipped by each upstream project.

## Runtime components

| Component | Used by | License | Upstream |
|---|---|---|---|
| AndroidX Core, AppCompat, Lifecycle, Multidex | Android | Apache-2.0 | https://developer.android.com/jetpack/androidx |
| Material Components for Android | Android | Apache-2.0 | https://github.com/material-components/material-components-android |
| Kotlin standard library and kotlinx libraries | Android | Apache-2.0 | https://github.com/JetBrains/kotlin |
| Ktor client | Android | Apache-2.0 | https://github.com/ktorio/ktor |
| Supabase Kotlin SDK | Android | MIT | https://github.com/supabase-community/supabase-kt |
| desugar_jdk_libs | Android | GPL-2.0 with Classpath Exception | https://github.com/google/desugar_jdk_libs |
| Three.js r160 | WebView UI | MIT | https://github.com/mrdoob/three.js |
| Flask | Optional Python API | BSD-3-Clause | https://github.com/pallets/flask |
| flask-cors | Optional Python API | MIT | https://github.com/corydolphin/flask-cors |
| NetworkX | Optional Python analysis | BSD-3-Clause | https://github.com/networkx/networkx |
| pandas | Optional Python analysis | BSD-3-Clause | https://github.com/pandas-dev/pandas |
| Tk / Tcl | Desktop client | BSD-style | https://www.tcl.tk/software/tcltk/license.html |
| pystray | Desktop tray | LGPL-3.0 | https://github.com/moses-palmer/pystray |
| Pillow | Desktop icon/rendering | HPND | https://python-pillow.org/ |
| pynput | Desktop global hotkey | LGPL-3.0 | https://github.com/moses-palmer/pynput |
| python-xlib | Desktop Linux input | LGPL-2.1 | https://github.com/python-xlib/python-xlib |
| PyObjC (Cocoa, Quartz) | Desktop macOS tray/input | MIT | https://github.com/ronaldoussoren/pyobjc |
| PyInstaller bootloader | Desktop executable | GPL-2.0 with PyInstaller exception | https://pyinstaller.org/en/stable/license.html |

The Python CLI core uses only the Python standard library. The optional
packages above are only needed for the brain-analysis, Flask, and desktop
extras. The desktop archive includes Tk, pystray, Pillow, pynput, python-xlib (Linux),
PyObjC (macOS), and the PyInstaller bootloader; their notices are reproduced in
the archive.

## Model assets

These weights are not bundled in the Android APK, iOS IPA, or desktop archive.
They are built or downloaded separately.

| Component | Used by | License | Upstream |
|---|---|---|---|
| Qwen3-8B | Astra base model | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-8B |
| Qwen/Qwen3-8B | Optional QLoRA training mirror | Apache-2.0 | https://huggingface.co/Qwen/Qwen3-8B |

Keep the base model licence and NOTICE files with any merged or redistributed
weights. Do not upload private conversations or closed-model outputs to a
model repository.

## Knowledge pack data

| Component | Used by | License | Upstream |
|---|---|---|---|
| OpenAI Mathematics Manuscript Collection (catalog metadata and abstracts) | Python packs, local retrieval, shared UI index | Apache-2.0 | https://github.com/openai/math |
| OSSU Computer Science curriculum (titles, links, short descriptions) | Python packs, local retrieval, shared UI index | MIT | https://github.com/ossu/computer-science |
| Symbolic bio-resonator proposal | Labeled case study only | User-supplied | User-supplied images and notes |
| Science and academic portal catalog | Local pack, shared UI index | See each source | NIST, CERN, IUPAC, NCBI, UniProt, WHO, NIH, CDC, Cochrane, USGS, NOAA, NASA, ESA, OEIS, OpenAlex, Crossref, DOAJ, OpenStax, MIT OCW, OSSU, and others |
| Landmark paper index | Local pack, shared UI index | See publisher | DOI, arXiv, and publisher links |
| Patent catalog and search portals | Local pack, shared UI index | Public patent documents; see each portal | USPTO, Google Patents, Espacenet, WIPO |
| Pseudoscience boundary catalog | Local pack, shared UI index | See each source | NCCIH, NASA, WHO, CDC, National Academies, Science History Institute, and others |
| OpenAlex, arXiv, PubMed, Crossref live metadata | `voidai.scholarship` | See each API's terms | https://openalex.org/, https://arxiv.org/, https://pubmed.ncbi.nlm.nih.gov/, https://www.crossref.org/ |
| USPTO Open Data Portal live patent metadata | Optional `voidai.scholarship` | USPTO terms | https://data.uspto.gov/apis/getting-started |

The full upstream license texts for the bundled math and CS packs are in
`python-src/voidai/data/licenses/`. The packs do not bundle PDFs, Lean proofs,
course videos, full patent files, or full source trees. Science and patent
entries are catalog metadata and links; the linked source controls its own
terms, accuracy, and current status. The symbolic proposal and pseudoscience
catalog are labeled boundary material, not physics, engineering, medicine, or
a validated result.

## Development tools

These are not shipped in the Android APK or iOS IPA.

| Component | License | Upstream |
|---|---|---|
| Vite | MIT | https://github.com/vitejs/vite |
| Vitest | MIT | https://github.com/vitest-dev/vitest |
| Rolldown | MIT | https://github.com/rolldown/rolldown |
| Oxc, Oxlint, Oxfmt | MIT | https://github.com/oxc-project/oxc |
| Vite+ | MIT | https://github.com/voidzero-dev/vite-plus |
| Void SDK and CLI | MIT | https://github.com/voidzero-dev/void |

VoidZero's open-source toolchain is MIT-licensed and compatible with
this project's MIT terms. The Void hosted deployment platform has separate service
terms; using its SDK does not change those terms.

## License compatibility notes

- MIT, BSD-3-Clause, Apache-2.0, and GPL-2.0-with-Classpath-Exception components
  can all be combined with MIT source and shipped in a binary.
- The LGPL-3.0 desktop components (`pystray`, `pynput`) and the LGPL-2.1
  `python-xlib` keep their own terms. Ship their notices and the GNU GPL version
  3 text (`LICENSE-GPL-3.0.txt`) with the desktop archive, and keep the library
  replaceable by the recipient.
- No Google Play Services, Firebase, SafetyNet, or Play Integrity component is
  linked into the Android app.

## Preserved notices

The bundled Three.js source in `android-app/app/src/main/assets/index.html`
retains its MIT copyright and SPDX notice. Keep that notice when rebuilding or
minifying the web UI.
