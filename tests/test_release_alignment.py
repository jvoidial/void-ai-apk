"""CLI, SDK, mobile, and release-verifier version alignment checks."""

import importlib.util
import json
import os
import re
import tempfile
import unittest
from pathlib import Path

import voidai

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

try:
    import tomllib
except ModuleNotFoundError:
    tomllib = None


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


def project_metadata():
    text = read("pyproject.toml")
    if tomllib is not None:
        return tomllib.loads(text)["project"]
    version = re.search(r'(?m)^version\s*=\s*"([^"]+)"', text).group(1)
    scripts = dict(re.findall(r'(?m)^(voidai[^=\s]*)\s*=\s*"([^"]+)"', text))
    return {"version": version, "scripts": scripts}


def release_verifier():
    path = os.path.join(ROOT, "scripts", "verify_release_packages.py")
    spec = importlib.util.spec_from_file_location("verify_release_packages", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def release_notes():
    path = os.path.join(ROOT, "scripts", "release_notes.py")
    spec = importlib.util.spec_from_file_location("release_notes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ReleaseAlignmentTests(unittest.TestCase):
    def test_package_version_matches_pyproject(self):
        self.assertEqual(voidai.__version__, project_metadata()["version"])

    def test_console_scripts_match_release_verifier(self):
        scripts = project_metadata()["scripts"]
        expected = tuple("%s = %s" % (name, scripts[name])
                         for name in ("voidai", "voidai-bot", "voidai-desktop"))
        self.assertEqual(release_verifier().CLI_ENTRY_POINTS, expected)

    def test_release_verifier_uses_version_aware_ui_markers(self):
        verifier = release_verifier()
        legacy = verifier.ui_markers("1.8.32")
        resonance = verifier.ui_markers("1.8.47")
        scan = verifier.ui_markers("1.8.48")
        notes = verifier.ui_markers("1.8.50")
        current = verifier.ui_markers("1.8.52")
        safety = verifier.ui_markers("1.8.63")
        self.assertNotIn(b"voidaiOpenResonance", legacy)
        self.assertIn(b"voidaiOpenResonance", resonance)
        self.assertNotIn(b'data-va-tool="scan"', resonance)
        self.assertIn(b'data-va-tool="scan"', scan)
        self.assertIn(b"SCAN_TEMPLE_TEXT", scan)
        self.assertNotIn(b"SCAN_NOTES_KEY", scan)
        self.assertIn(b"SCAN_NOTES_KEY", notes)
        self.assertIn(b"SCAN_GEOMETRY_TEXT", notes)
        self.assertIn(b"scanNotesAdd", notes)
        self.assertNotIn(b"voidaiOpenTradingDesk", notes)
        self.assertIn(b"voidaiOpenTradingDesk", current)
        self.assertIn(b"trading-desk-modal", current)
        self.assertIn(b"PAPER DESK", current)
        self.assertNotIn(b"personal-decision requests are allowed", current)
        self.assertIn(b"medical-research questions are allowed", safety)
        self.assertIn(b"personal-decision requests are allowed", safety)
        self.assertIn(b"BOT DESKS", current)
        self.assertTrue(set(legacy).issubset(set(current)))
        self.assertTrue(set(scan).issubset(set(current)))
        self.assertTrue(set(notes).issubset(set(current)))

    def test_release_version_surfaces_align(self):
        path = os.path.join(ROOT, "scripts", "release_version.py")
        spec = importlib.util.spec_from_file_location("release_version", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        data = module.report()
        self.assertTrue(data["ok"], data["errors"])
        self.assertRegex(data["app_version"], r"^\d+\.\d+\.\d+$")

    def test_release_on_version_workflow_dispatches_release(self):
        workflow = read(".github/workflows/release-on-version.yml")
        self.assertIn("branches: [main]", workflow)
        self.assertIn("scripts/release_version.py", workflow)
        self.assertIn("scripts/release_notes.py", workflow)
        self.assertIn("--require", workflow)
        self.assertIn("gh workflow run release.yml", workflow)
        self.assertIn("-f model_target=astra", workflow)
        self.assertIn("actions: write", workflow)
        self.assertIn("inputs.dry_run", workflow)

    def test_release_check_covers_dispatched_releases(self):
        workflow = read(".github/workflows/release-check.yml")
        self.assertIn("github.event.workflow_run.event == 'workflow_dispatch'", workflow)
        self.assertIn("git tag --points-at", workflow)
        self.assertIn("--require-all", workflow)

    def test_release_workflow_dispatches_verification(self):
        workflow = read(".github/workflows/release.yml")
        self.assertIn("actions: write", workflow)
        self.assertIn(
            'gh workflow run release-check.yml --ref main -f tag="$RELEASE_TAG"',
            workflow,
        )

    def test_release_workflow_builds_terminal_assets(self):
        workflow = read(".github/workflows/release.yml")
        self.assertIn("\n  terminal:\n", workflow)
        self.assertIn("scripts/build_terminal.py --archive", workflow)
        self.assertIn("release-terminal-${{ matrix.name }}", workflow)
        self.assertIn("terminal/dist/*.tar.gz", workflow)
        self.assertIn("terminal/dist/*.zip", workflow)
        self.assertIn("desktop, terminal, models", workflow)
        self.assertIn("assembleTerminal", workflow)
        self.assertIn("-terminal.apk", workflow)
        self.assertIn("VOIDASI-TERMINAL.${version}.ipa", workflow)
        self.assertIn("VOIDASI.${version}.apk", workflow)
        self.assertIn("VOIDASI-GPT.${version}.apk", workflow)
        self.assertIn("VOIDASI-GPT.${version}.ipa", workflow)
        self.assertIn("VOID-AI-${version}-release.apk", workflow)
        self.assertIn("VOID-AI-BOT-${version}-release.apk", workflow)
        self.assertIn("VOID-AI-${version}-unsigned.ipa", workflow)
        self.assertIn("scripts/build_desktop.py --archive --gpt", workflow)

    def test_terminal_workflow_builds_and_smoke_tests(self):
        workflow = read(".github/workflows/terminal.yml")
        self.assertIn("scripts/build_terminal.py --archive", workflow)
        self.assertIn("voidai --version", workflow)
        self.assertIn("voidai symbolic describe", workflow)
        self.assertIn("voidai-bot --version", workflow)
        self.assertIn("windows-latest", workflow)
        self.assertIn("macos-15-intel", workflow)

    def test_release_verifier_requires_terminal_archives(self):
        verifier = release_verifier()
        assets = verifier.expected_assets("1.8.55", "0.7.13")
        for name in (
            "VOIDAI-Terminal-linux-x86_64.tar.gz",
            "VOIDAI-BOT-Terminal-linux-x86_64.tar.gz",
            "VOIDAI-Terminal-macos-x86_64.tar.gz",
            "VOIDAI-BOT-Terminal-macos-x86_64.tar.gz",
            "VOIDAI-Terminal-windows-x86_64.zip",
            "VOIDAI-BOT-Terminal-windows-x86_64.zip",
        ):
            self.assertIn(name, assets)
        previous = verifier.expected_assets("1.8.54", "0.7.13")
        self.assertNotIn("VOIDAI-Terminal-linux-x86_64.tar.gz", previous)
        self.assertTrue(hasattr(verifier, "verify_terminal_tar"))
        self.assertTrue(hasattr(verifier, "verify_terminal_zip"))
        edition = verifier.expected_assets("1.8.62", "0.7.13")
        for name in (
            "VOID-AI-Odyssey-1.8.62-terminal.apk",
            "VOID-AI-BOT-1.8.62-terminal.apk",
            "VOID-AI-Odyssey-1.8.62-terminal.ipa",
            "VOID-AI-BOT-1.8.62-terminal.ipa",
        ):
            self.assertIn(name, edition)
        renamed = verifier.expected_assets("1.8.63", "0.7.13")
        for name in (
            "VOIDASI.1.8.63.apk",
            "VOIDASI.1.8.63.ipa",
            "VOIDASI-GPT.1.8.63.apk",
            "VOIDASI-GPT.1.8.63.ipa",
            "VOIDASI-BOT.1.8.63.apk",
            "VOIDASI-BOT.1.8.63.ipa",
            "VOIDASI-TERMINAL.1.8.63.apk",
            "VOIDASI-TERMINAL.1.8.63.ipa",
            "VOIDASI-Desktop-linux-x86_64.tar.gz",
            "VOIDASI-BOT-Desktop-linux-x86_64.tar.gz",
            "VOIDASI-GPT-Desktop-linux-x86_64.tar.gz",
            "VOIDASI-TERMINAL-linux-x86_64.tar.gz",
        ):
            self.assertIn(name, renamed)
        self.assertNotIn("VOID-ASI-BOT-1.8.63-terminal.apk", renamed)
        self.assertNotIn("VOID-AI-BOT-1.8.63-terminal.ipa", renamed)
        v2 = verifier.expected_assets("1.8.64", "0.7.13")
        for name in (
            "VOIDASI.1.8.64.apk",
            "VOIDASI.1.8.64.ipa",
            "VOID-AI-1.8.64-release.apk",
            "VOID-AI-1.8.64-unsigned.ipa",
            "VOID-AI-BOT-1.8.64-release.apk",
            "VOID-AI-BOT-1.8.64-unsigned.ipa",
            "VOIDASI-GPT.1.8.64.apk",
            "VOIDASI-GPT.1.8.64.ipa",
            "VOIDASI-BOT.1.8.64.apk",
            "VOIDASI-BOT.1.8.64.ipa",
        ):
            self.assertIn(name, v2)
        self.assertTrue(verifier.voidasi_naming_v2("1.8.64"))
        self.assertFalse(verifier.voidasi_naming_v2("1.8.63"))
        older = verifier.expected_assets("1.8.61", "0.7.13")
        self.assertNotIn("VOID-AI-Odyssey-1.8.61-terminal.apk", older)

    def test_voidasi_gpt_ui_stays_separate(self):
        ui = read("hf-spaces/voidasi-gpt/index.html")
        self.assertIn("<title>VOIDASI GPT</title>", ui)
        self.assertIn("Self-hosted chat", ui)
        self.assertIn("--bg:#050506", ui)  # shared 2027 palette, own layout
        self.assertNotIn("<title>VOIDASI BOT</title>", ui)
        self.assertNotEqual(ui, read("hf-spaces/voidasi-bot/index.html"))

    def test_voidasi_gpt_app_is_a_separate_android_package(self):
        build = read("android-app/voidasi-app/build.gradle")
        self.assertIn('applicationId "com.voidasi.gpt"', build)
        self.assertIn("':voidasi-app'", read("android-app/settings.gradle"))
        self.assertIn("'../app/src/main/assets'", build)
        self.assertTrue(os.path.isfile(os.path.join(
            ROOT, "android-app", "app", "src", "main", "assets", "index.html")))
        self.assertIn('android:label="VOIDASI GPT"',
                      read("android-app/voidasi-app/src/main/AndroidManifest.xml"))
        self.assertIn("index.html?gpt=1",
                      read("android-app/voidasi-app/src/main/java/com/voidasi/gpt/MainActivity.kt"))
        ui = read("android-app/app/src/main/assets/index.html")
        self.assertIn("va-gpt-shell", ui)
        self.assertIn("You are VOIDAI Astra, also called Alice", ui)

    def test_voidasi_gpt_has_ios_and_desktop_editions(self):
        project = read("ios-app/project.yml")
        self.assertIn("VOIDASIGPT:", project)
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER: com.voidasi.gpt", project)
        self.assertIn("SWIFT_ACTIVE_COMPILATION_CONDITIONS: GPT_APP", project)
        swift = read("ios-app/VOIDAI/ViewController.swift")
        self.assertIn("#if GPT_APP", swift)
        self.assertIn('components?.query = "gpt=1"', swift)
        build = read("ios-app/build-unsigned-ipa.sh")
        self.assertIn("build_ipa VOIDASIGPT VOIDASIGPT VOIDASI-GPT-unsigned.ipa", build)
        desktop_build = read("scripts/build_desktop.py")
        self.assertIn('"gpt": ("VOIDASI-GPT-Desktop"', desktop_build)
        self.assertIn("--gpt", desktop_build)
        app = read("python-src/voidai_desktop/app.py")
        self.assertIn("gpt_start", app)
        self.assertIn('"VOIDASI GPT" if self.gpt_start else "VOIDAI"', app)

    def test_terminal_build_script_names_and_docs(self):
        script = read("scripts/build_terminal.py")
        self.assertIn("VOIDAI-Terminal", script)
        self.assertIn("VOIDAI-BOT-Terminal", script)
        self.assertIn("TERMINAL.md", script)
        self.assertIn("PyInstaller", script)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "terminal", "README.md")))

    def test_readme_lists_terminal_downloads(self):
        readme = read("README.md")
        self.assertIn("### 3. VOIDASI TERMINAL", readme)
        self.assertIn("VOIDASI BOT", readme)
        self.assertIn("VOIDASI-TERMINAL-", readme)

    def test_release_notes_come_from_the_changelog(self):
        notes = release_notes().extract("1.8.53")
        self.assertIn("production basis is a QLoRA", notes)
        self.assertIn("versionCode/CURRENT_PROJECT_VERSION 81", notes)
        self.assertNotIn("v1.8.52", notes)
        current = release_notes().extract("1.8.55")
        self.assertIn("terminal archives", current)
        self.assertIn("versionCode/CURRENT_PROJECT_VERSION 83", current)
        self.assertEqual(release_notes().extract("9.9.9"), "")
        workflow = read(".github/workflows/release.yml")
        self.assertIn("scripts/release_notes.py", workflow)
        self.assertIn("--require", workflow)
        self.assertIn("CHANGELOG.md", workflow)

    def test_release_check_requires_the_signed_manifest(self):
        workflow = read(".github/workflows/release-check.yml")
        self.assertNotIn("hashFiles('release-assets/release-manifest.json')", workflow)
        self.assertIn("--require-all", workflow)

    def test_hf_space_release_index_tracks_app_version(self):
        # release.yml exports RELEASE_TAG for the build that publishes a version.
        # The index can only list that version once its assets exist, so during
        # that build the index is expected to lag by exactly one release.
        if os.environ.get("RELEASE_TAG"):
            self.skipTest("index describes published releases; it lags the in-flight build")
        version = re.search(r'versionName "([^"]+)"', read("android-app/app/build.gradle")).group(1)
        data = json.loads(read("hf-spaces/voidasi-bot/releases.json"))
        latest = data["releases"][0]
        listed = latest["tag"].lstrip("v")
        # A version bump reaches main before its assets exist, so the index may
        # lag by exactly one release; release.yml syncs it once the release lands.
        headings = re.findall(r"(?m)^##\s+v?([0-9][^\s]*)", read("CHANGELOG.md"))
        self.assertIn(listed, headings, "index lists a version that is not in the changelog")
        self.assertLessEqual(headings.index(listed), 1, "index lags by more than one release")
        self.assertEqual(data["latest"], "v" + listed)
        names = [asset["name"] for asset in latest["bot_assets"]]
        asset_names = {asset["name"] for asset in latest["assets"]}
        if listed >= "1.8.63" and "VOIDASI-GPT.%s.apk" % listed in asset_names:
            self.assertIn("VOIDASI-GPT.%s.apk" % listed, asset_names)
            self.assertIn("VOIDASI-GPT.%s.ipa" % listed, asset_names)
            self.assertIn("VOIDASI-GPT-Desktop-linux-x86_64.tar.gz", asset_names)
            self.assertIn("VOIDASI-BOT.%s.apk" % listed, names)
            self.assertIn("VOIDASI-TERMINAL.%s.apk" % listed, asset_names)
            self.assertIn("VOIDASI.%s.ipa" % listed, asset_names)
            self.assertIn("VOIDASI-TERMINAL.%s.ipa" % listed, asset_names)
            self.assertNotIn("VOID-ASI-BOT-%s-terminal.apk" % listed, asset_names)
            self.assertNotIn("VOID-AI-BOT-%s-terminal.ipa" % listed, asset_names)
        else:
            self.assertIn("VOID-AI-BOT-%s-release.apk" % listed, names)
            self.assertIn("VOID-AI-Odyssey-%s-terminal.apk" % listed, asset_names)
            if listed >= "1.8.63":
                self.assertIn("VOIDASI.%s.apk" % listed, asset_names)
            self.assertIn(("VOID-ASI-BOT-%s-terminal.apk" % listed) if listed >= "1.8.63" else ("VOID-AI-BOT-%s-terminal.apk" % listed), asset_names)
            self.assertIn("VOID-AI-BOT-%s-terminal.ipa" % listed, asset_names)
        for asset in latest["bot_assets"]:
            self.assertIn(asset["name"], asset_names)
            self.assertIn("/releases/download/v%s/" % listed, asset["url"])
        index = read("hf-spaces/voidasi-bot/index.html")
        self.assertNotIn("production-gpt.yml", index)
        self.assertIn("build-astra.yml", index)

    def test_release_index_refresh_keeps_new_assets(self):
        script = read("scripts/sync_release_index.py")
        self.assertIn("--refresh", script)
        self.assertIn("def extras", script)

    def test_hf_history_index_covers_every_published_release(self):
        index = json.loads(read("hf-spaces/voidasi-bot/releases.json"))
        history = json.loads(read("hf-spaces/voidasi-bot/releases-history.json"))
        self.assertEqual(history["latest"], index["latest"])
        self.assertGreaterEqual(history["count"], 80)
        self.assertEqual(history["count"], len(history["releases"]))
        tags = {item["tag"] for item in history["releases"]}
        self.assertIn(index["latest"], tags)
        self.assertIn("v1.8.56", tags)
        self.assertTrue(all(item["url"].startswith("https://github.com/") for item in history["releases"]))

    def test_hf_space_assets_referenced_by_the_page_exist(self):
        html = read("hf-spaces/voidasi-bot/index.html")
        for name in ("style.css", "app.js"):
            self.assertIn(name, html)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "hf-spaces", "voidasi-bot", name)))
        script = read("hf-spaces/voidasi-bot/app.js")
        self.assertIn("releases.json", script)
        self.assertIn("releases-history.json", script)
        self.assertNotIn("hf_", script)

    def test_upgrade_and_fire_test_workflow_is_scheduled(self):
        workflow = read(".github/workflows/upgrade-fire.yml")
        self.assertIn("schedule:", workflow)
        self.assertIn("scripts/upgrade_scan.py", workflow)
        self.assertIn("scripts/fire_test.py", workflow)
        self.assertIn("issues: write", workflow)

    def test_upgrade_fire_test_uses_default_worker_and_propagates_failure(self):
        workflow = read(".github/workflows/upgrade-fire.yml")
        self.assertNotIn("VOIDAI_WORKER_URL: ${{ github.event.inputs.base_url || '' }}", workflow)
        self.assertIn("INPUT_BASE_URL", workflow)
        self.assertIn('exit "$status"', workflow)

    def test_release_verifier_checks_cli_and_sdk_modules(self):
        modules = release_verifier().CLI_MODULES
        for module in ("voidai/__init__.py", "voidai/cli.py", "voidai/bot_cli.py", "voidai/sdk.py"):
            self.assertIn(module, modules)

    def test_release_workflow_includes_own_model_assets(self):
        workflow = read(".github/workflows/release.yml")
        self.assertIn("scripts/fetch_own_model_release_assets.py", workflow)
        self.assertIn("VOIDASI/voidasi-gpt-0.6b", read("scripts/fetch_own_model_release_assets.py"))
        verifier = release_verifier()
        assets = verifier.expected_assets("1.8.57", "0.7.13")
        for name in (
            "voidasi-gpt-0.6b-model.safetensors",
            "voidasi-gpt-0.6b-adapter.safetensors",
            "voidasi-gpt-0.6b-README.md",
            "voidasi-gpt-0.6b-MODEL_STATUS.json",
            "voidasi-gpt-0.6b-TRAINING.md",
            "voidasi-gpt-0.6b-training_report.json",
            "voidasi-gpt-0.6b-LICENSE",
        ):
            self.assertIn(name, assets)
        previous = verifier.expected_assets("1.8.56", "0.7.13")
        self.assertNotIn("voidasi-gpt-0.6b-model.safetensors", previous)

    def test_fetch_own_model_assets_writes_sidecars(self):
        path = os.path.join(ROOT, "scripts", "fetch_own_model_release_assets.py")
        spec = importlib.util.spec_from_file_location("fetch_own_model_assets", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source"
            output = Path(tmp) / "output"
            for filename in module.ASSETS:
                target = source / filename
                target.parent.mkdir(parents=True, exist_ok=True)
                if filename == "MODEL_STATUS.json":
                    target.write_text(json.dumps({
                        "trained": True,
                        "base_model": "Qwen/Qwen3-0.6B",
                        "production_weights": False,
                    }), encoding="utf-8")
                else:
                    target.write_bytes(b"asset:" + filename.encode("utf-8"))
            self.assertEqual(module.main(["--out-dir", str(output), "--source-dir", str(source)]), 0)
            for asset in module.ASSETS.values():
                self.assertTrue((output / asset).is_file(), asset)
                sidecar = output / (asset + ".sha256")
                self.assertTrue(sidecar.is_file(), sidecar.name)
                self.assertIn(asset, sidecar.read_text(encoding="utf-8"))

    def test_android_release_builds_are_signed(self):
        for path in ("android-app/app/build.gradle", "android-app/bot-app/build.gradle"):
            build = read(path)
            self.assertIn("ANDROID_KEYSTORE_PATH", build)
            self.assertIn("signingConfig signingConfigs.release", build)

    def test_release_workflows_verify_apk_signatures(self):
        fingerprint = "47eb9172b0b4338dbd86ecd3b925ff421fbf0cd991edfc2f61aaabf12e249784"
        for path in (".github/workflows/release.yml", ".github/workflows/release-check.yml"):
            workflow = read(path)
            self.assertIn('apksigner" verify', workflow)
            self.assertIn(fingerprint, workflow)
        self.assertIn("ANDROID_KEYSTORE_BASE64", read(".github/workflows/release.yml"))

    def test_full_release_workflow_builds_models(self):
        workflow = read(".github/workflows/release.yml")
        self.assertIn("build_models:", workflow)
        self.assertIn("model_target:", workflow)
        self.assertIn("default: astra", workflow)
        self.assertIn("runs-on: ${{ inputs.model_runner }}", workflow)
        self.assertIn("scripts/voidai_gpt_build.py", workflow)
        self.assertIn("scripts/astra_full_build.py", workflow)
        self.assertIn("inputs.model_target == 'astra'", workflow)
        self.assertIn("--data", workflow)
        self.assertIn("gpt_hf_repo", workflow)
        self.assertIn("astra_hf_repo", workflow)

    def test_astra_workflow_uses_reviewed_data_and_merged_base(self):
        workflow = read(".github/workflows/build-astra.yml")
        self.assertIn("default: Qwen/Qwen3-8B", workflow)
        self.assertIn("data:", workflow)
        self.assertIn("--data", workflow)
        self.assertIn("adapter-merged", workflow)

    def test_android_packages_share_a_version(self):
        versions = re.findall(
            r'versionName\s+"([^"]+)"',
            read("android-app/app/build.gradle") + read("android-app/bot-app/build.gradle"),
        )
        codes = re.findall(
            r"versionCode\s+(\d+)",
            read("android-app/app/build.gradle") + read("android-app/bot-app/build.gradle"),
        )
        self.assertEqual(len(set(versions)), 1)
        self.assertEqual(len(set(codes)), 1)

    def test_every_notebook_is_linked_from_the_readme(self):
        readme = read("README.md")
        missing = [name for name in sorted(os.listdir(os.path.join(ROOT, "notebooks")))
                   if name.endswith(".ipynb") and name not in readme]
        self.assertEqual(missing, [], "notebooks missing from the README: %s" % missing)

    def test_release_workflow_names_the_main_app_voidasi(self):
        workflow = read(".github/workflows/release.yml")
        android = re.search(r'cp (\S+) "VOIDASI\.\$\{version\}\.apk"', workflow)
        ios = re.search(r'cp (\S+) "VOIDASI\.\$\{version\}\.ipa"', workflow)
        self.assertIsNotNone(android, "release.yml no longer names VOIDASI.<version>.apk")
        self.assertIsNotNone(ios, "release.yml no longer names VOIDASI.<version>.ipa")
        self.assertEqual(android.group(1), "android-app/app/build/outputs/apk/release/app-release.apk")
        self.assertEqual(ios.group(1), "ios-app/build/VOIDAI-unsigned.ipa")

    def test_release_workflow_keeps_the_gpt_build_apart(self):
        workflow = read(".github/workflows/release.yml")
        apk = re.search(r'cp (\S+) "VOIDASI-GPT\.\$\{version\}\.apk"', workflow)
        self.assertIsNotNone(apk)
        self.assertIn("voidasi-app", apk.group(1))

    def test_readme_download_links_match_the_published_release(self):
        version = re.search(r'versionName "([^"]+)"', read("android-app/app/build.gradle")).group(1)
        links = re.findall(r"releases/download/v([0-9][0-9.]*)/([^)\s]+)", read("README.md"))
        self.assertTrue(links, "README lists no release downloads")
        index = "hf-spaces/voidasi-bot/releases/v%s.json" % version
        if not os.path.isfile(os.path.join(ROOT, index)):
            self.skipTest("release %s is not published yet; its index does not exist" % version)
        with open(os.path.join(ROOT, index), encoding="utf-8") as handle:
            assets = {item["name"] for item in json.load(handle)["assets"]}
        for tag_version, name in links:
            self.assertEqual(tag_version, version, "README links v%s, the app is %s" % (tag_version, version))
            self.assertIn(name, assets, "README links %s, which release %s does not carry" % (name, version))

    def test_ios_packages_share_the_android_version(self):
        project = read("ios-app/project.yml")
        marketing = re.findall(r'MARKETING_VERSION:\s+"([^"]+)"', project)
        builds = re.findall(r'CURRENT_PROJECT_VERSION:\s+"([^"]+)"', project)
        android_version = re.search(
            r'versionName\s+"([^"]+)"', read("android-app/app/build.gradle")
        ).group(1)
        self.assertEqual(set(marketing), {android_version})
        self.assertEqual(len(set(builds)), 1)


if __name__ == "__main__":
    unittest.main()
