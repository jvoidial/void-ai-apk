# Repository security audit

Audit date: 2026-12-14

Scope: all 20 repositories owned by `jvoidial`, including `void-ai-apk`.
The audit used the managed GitHub token, not any credential pasted into chat.
The token can read public repository contents but cannot read or change
repository security settings, so those settings are listed as manual checks.

## Result

No ASP.NET or IIS application files were found in any repository. The
`NemeslIS`-style IIS/ASP.NET worm vector does not appear in this codebase.

The current default branch of every repository was scanned with the expanded
credential rules in `scripts/check_secrets.py`. Within those patterns, no
GitHub, model-provider, Cloudflare, Supabase, Groq, Google, AWS, Slack, Stripe,
Hugging Face, npm, PyPI, JWT, or private-key credentials were found in the
current trees. This is a current-tree scan, not a full-history scan. A secret
removed from the current tree can still exist in Git history.

## Findings

### High: third-party workflow receives all repository secrets

`jvoidial/token-lists` calls reusable workflows from
`kanalabs/devops_workflow` at the moving `@main` ref and passes
`secrets: inherit`:

- `.github/workflows/sonarqube.yaml`
- `.github/workflows/stale-branch-removal.yaml`

A compromise or force-push in that upstream repository would let the workflow
read every secret in `token-lists`. Both workflows are manual
(`workflow_dispatch`), which reduces the chance of an automatic trigger, but the
permission is still too broad.

Fix one of:

1. Remove `secrets: inherit` and pass only the named secrets the workflow needs.
2. Pin the reusable workflow to a full commit SHA instead of `@main`.
3. Replace it with a local workflow in `token-lists`.

### Medium: unpinned and outdated GitHub Actions

Most repositories use floating action tags such as `actions/checkout@v4` or
`azure/login@v2`. `jvoidial/token-list` also uses older major versions:

- `actions/checkout@v2`
- `peter-evans/create-pull-request@v3`
- `oven-sh/setup-bun@v1`

A moved tag can change the code that runs with repository secrets. Pin
third-party actions to a full commit SHA, then let Dependabot update the pins.
GitHub-maintained `actions/*` tags are lower risk than third-party tags but are
still mutable.

### Fixed in `void-ai-apk`

- `.github/workflows/build.yml` had no top-level permissions and passed
  `GROQ_API_KEY`, `OPENAI_API_KEY`, and `OPENROUTER_API_KEY` to Gradle even
  though the Android build does not use them. The workflow now has
  `permissions: contents: read` and passes only the Supabase URL and publishable
  anon key.
- `.github/workflows/security.yml` now runs both the secret scanner and the
  workflow security scanner.
- `.github/dependabot.yml` enables weekly updates for Python, Gradle, and
  GitHub Actions dependencies.

### Not a leak

`jvoidial/PIDX/.env.example` contains a private-key-shaped value. It is a
64-zero placeholder, not a live key.

`jvoidial/dex-auto-lister/.env.example` contains token contract addresses, not
private keys or provider credentials.

`jvoidial/void-ai-apk/.env.example` leaves all provider keys and Supabase keys
empty.

## Manual checks required

The managed token received HTTP 403 for branch protection, secret scanning,
Dependabot alerts, code scanning, and Actions permissions. Check these in each
repository's **Settings → Security** and **Settings → Branches** pages:

- Enable **Secret scanning** and **Push protection**.
- Enable **Dependabot alerts** and **Dependabot security updates**.
- Require pull requests before merging to the default branch.
- Require at least one review and passing status checks.
- Disable force pushes and branch deletion on the default branch.
- Restrict Actions to the actions the repository actually uses.
- Set the default workflow token permission to read-only.
- Review deploy keys and webhooks for anything unrecognised.
- Review the GitHub audit log for unexpected token use, new keys, or new
  webhooks.

Public repositories get secret scanning and push protection at no cost. Turn
them on even when the current tree is clean, because the next accidental commit
is the one that matters.

## Re-run the local checks

From `void-ai-apk`:

```bash
python3 scripts/check_secrets.py
python3 scripts/check_workflow_security.py
python3 scripts/check_workflow_security.py --strict
```

`--strict` fails on warnings such as unpinned actions. Use it when you are ready
to pin every action.

## Priority order

1. Revoke every credential pasted into chat. See the security notice in the
   conversation; assume those values are public.
2. Remove `secrets: inherit` from `jvoidial/token-lists`.
3. Enable secret scanning, push protection, and Dependabot alerts on all public
   repositories.
4. Pin third-party actions in workflows that receive secrets.
5. Add branch protection to default branches.
6. Rotate any secret that was ever committed, even if it is gone from the
   current tree.
