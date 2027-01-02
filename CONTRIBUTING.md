# Contributing to VOIDAI

Thanks for helping. Keep changes small, tested, and aligned with the existing
platform contracts.

## Before you start

- Read `AGENTS.md` for the repository rules.
- Read `docs/COMPLIANCE.md` before adding a provider, SDK, dataset, or model.
- Do not add provider keys, Supabase service tokens, gate keys, or private data.
- Do not change Supabase/Worker URLs, keys, bindings, the PHB persona, the 11
  modes, or the separate VOIDAI/VOIDAI BOT packaging without an explicit
  maintainer decision.

## Development

```bash
python3 -m pytest -q
PYTHONPATH=python-src python3 tests/test_release_alignment.py
python3 scripts/check_secrets.py
python3 scripts/check_secrets.py --history   # before a public release or transfer
node --check cloudflare-worker/worker.js
python3 -m py_compile $(find python-src voidai-backend -name '*.py')
```

For UI work, keep the shared `android-app/app/src/main/assets/index.html` and
the iOS copy in sync. For release work, run the verifiers in
`docs/FULL_RELEASE.md`.

## Pull requests

- Describe the problem, the change, and the test evidence.
- Keep unrelated formatting changes out of the diff.
- Add or update tests for behaviour changes.
- Update `CHANGELOG.md` and the relevant docs.
- Do not commit generated `dist/`, `build/`, `__pycache__/`, model weights, or
  local media unless the release process explicitly requires it.

## Licence

By contributing, you agree that your contribution is licensed under
`MIT`, the same licence as the project. Do not submit code you do
not have the right to license.

## Security

Report vulnerabilities through [SECURITY.md](SECURITY.md), not a public issue.
Do not include real secrets in a test, log, screenshot, or pull request.

## Community

All participants must follow [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).
