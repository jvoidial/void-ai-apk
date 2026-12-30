# Connections and key links

GitHub is the primary identity. Supabase performs the GitHub OAuth exchange, so
signing in once links the app to per-user memory and to cloud build dispatch.
Hugging Face and All Hands are service links, not second app logins.

| Surface | Key or setting | Where it lives | What it enables |
|---|---|---|---|
| GitHub identity | Supabase GitHub provider | Supabase Auth | Sign-in, user id, memory ownership |
| GitHub Actions | `GITHUB_DISPATCH_TOKEN`, `GITHUB_DISPATCH_REPO` | Cloudflare Worker secrets | `/cloud/build`, `/cloud/status` |
| Hugging Face | `HF_TOKEN` | Worker secret and GitHub Actions secret | Model/vector upload, Space sync |
| All Hands | `OPENHANDS_CLOUD_API_KEY` (or `OPENHANDS_API_KEY`) | Worker secret | `/connections/probe` identity check |
| Cloudflare | `CF_ACCOUNT_ID`, `CF_SOURCE_TOKEN` | Worker secrets | `/source`, `/diagnose` |
| Supabase | `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` | Worker secrets; the first two are also GitHub Actions secrets for the APK builds | Auth, memory, conversation archive |
| Own model | `OWN_MODEL_URL`, `OWN_MODEL_NAME`, `OWN_MODEL_KEY`, `OWN_MODEL_PRIMARY` | Worker secrets | GLP-steered model routing |

The client builds bake `SUPABASE_URL` and `SUPABASE_ANON_KEY` into every APK and
fall back to values committed in `android-app/*/build.gradle`, `python-src/voidai/config.py`,
`ios-app/VOIDAI/AuthManager.swift` and `android-app/app/src/main/assets/index.html`.
A fallback the project does not recognise produces an app that cannot sign anyone
in, so `scripts/check_supabase_key.py` asks the project whether it knows the key:
the debug build warns, the signed release refuses to build. Run it by hand with
`python3 scripts/check_supabase_key.py --strict` after rotating a key.

## In the app

The top-right button is **Sign in with GitHub**. It is the only identity path.
Android and iOS use the Supabase PKCE flow through the native bridge; the
desktop client and the CLI use the same Supabase flow with a loopback callback
(`voidai auth signin`, or **SIGN IN** in the desktop header and Settings).
A page served over `https://` has no native bridge, so the same button runs the
Supabase implicit flow and returns to the page with the tokens in the fragment.
That path needs the page origin on the Supabase allowlist
(Authentication -> URL Configuration -> Redirect URLs), for example the
Hugging Face Space origin. A `file://` page with no bridge cannot complete the
redirect, so the button reports that the build is older than the bridge.
The terminal console adds:

```text
connect              show GitHub, Hugging Face, All Hands, Cloudflare,
                     Supabase, and own-model link status
connect github       open GitHub sign-in
connect hf USER      link your Hugging Face account to your GitHub identity
connect allhands USER link your All Hands account
connect hf           open Hugging Face token settings
connect allhands     open All Hands API-key settings
connect verify       call the configured identity endpoints
model routes         ways to train or upload an 8B production model
```

`connect` calls `GET /connections/status`. `connect verify` calls
`POST /connections/probe`. Both require the Worker gate key or a Supabase
session. `connect hf USER` and `connect allhands USER` call
`POST /connections/link`, which requires a GitHub/Supabase session. The link
record stores the account name under the user's id in `voidai_reflections`;
it does not store a token.

The Worker-owned `HF_TOKEN` and `OPENHANDS_CLOUD_API_KEY` perform service
actions. A user link says which HF or All Hands account belongs to that user;
it does not give the user a new credential or grant access to another account.

## Configure the Worker

Use `wrangler secret put`; do not paste a token into a command line, source
file, issue, or chat.

```sh
cd cloudflare-worker
npx wrangler secret put GITHUB_DISPATCH_TOKEN
npx wrangler secret put GITHUB_DISPATCH_REPO
npx wrangler secret put HF_TOKEN
npx wrangler secret put OPENHANDS_CLOUD_API_KEY
npx wrangler secret put CF_ACCOUNT_ID
npx wrangler secret put CF_SOURCE_TOKEN
npx wrangler deploy
```

`GITHUB_DISPATCH_TOKEN` needs `Actions: write` on the dispatch repository. The
HF token needs write access to the `VOIDASI` organisation if it uploads models
or vectors. The All Hands key is read only for the identity check.

`Deploy Worker` syncs the optional `HF_TOKEN`, `OPENHANDS_CLOUD_API_KEY`, and
`VOIDAI_GITHUB_DISPATCH_TOKEN` repository secrets to the Worker on every deploy.
Values are piped to `wrangler secret put` and never printed. A GitHub sign-in
session proves identity; the dispatch token is separate and needs `Actions:
write` on the dispatch repository. GitHub rejects secret names that start with
`GITHUB_`, so the repository secret is `VOIDAI_GITHUB_DISPATCH_TOKEN` and the
Worker binding stays `GITHUB_DISPATCH_TOKEN`. Use a durable fine-grained token;
short-lived OAuth tokens expire.

## Verify from a terminal

```sh
voidai providers status
voidai auth github
```

`voidai providers status` reports each provider as configured and reachable,
and prints only the variable name, never the value. `voidai auth github` uses the
GitHub device flow and stores the token at `~/.config/voidai/github_token` with
mode `0600`.

## Security rules

- The WebView stores no provider token. It carries only the Worker gate key.
- Never put `HF_TOKEN`, `GITHUB_DISPATCH_TOKEN`, `OPENHANDS_CLOUD_API_KEY`, a
  Supabase service key, or an own-model key in `localStorage`.
- Never add a token to an APK, IPA, desktop bundle, release asset, notebook, or
  repository.
- `/connections/status`, `/connections/link`, and `/connections/probe` are
  authenticated. They return booleans, account names, and links, not
  credentials. `link` requires a GitHub/Supabase session, not just the shared
  gate key.
- A failed probe is a configuration result, not a reason to print the key.

## Related

- [docs/CLOUD_BUILD.md](CLOUD_BUILD.md)
- [docs/API.md](API.md)
- [docs/HUGGING_FACE.md](HUGGING_FACE.md)
- [docs/GITHUB_OAUTH.md](GITHUB_OAUTH.md)
