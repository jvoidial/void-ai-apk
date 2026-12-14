# GitHub OAuth device flow

The CLI can log in to GitHub with a short code instead of asking for a password.
It uses GitHub's OAuth device flow.

## 1. Create an OAuth app

1. Open GitHub **Settings → Developer settings → OAuth Apps**.
2. Create an OAuth App for your machine or CI account.
3. Enable **Device Flow**.
4. Copy the **Client ID**. The device flow does not need the client secret.

## 2. Log in

```bash
export VOIDAI_GITHUB_CLIENT_ID="your-client-id"
voidai auth github
```

The command prints a URL and a short code. Open the URL, enter the code, and
approve the request. The token is saved outside the repository:

```text
~/.config/voidai/github_token
```

The file is owner-only (`0600`). The token is never printed by the CLI.

For a public repository, a narrower scope is enough:

```bash
voidai auth github --scope public_repo
```

For private repository pushes, use the default `repo` scope. Pushing a file
under `.github/workflows/` also needs the `workflow` scope:

```bash
voidai auth github --scope repo,workflow
```

## 3. Check or remove the token

```bash
voidai auth github --status
voidai auth github --status --json
voidai auth github --logout
```

`voidai auth status` also reports whether a GitHub token is stored, without
showing it.

## 4. Use the token

The token file is a normal GitHub token. Use it with `gh` or Git:

```bash
export GH_TOKEN="$(cat ~/.config/voidai/github_token)"
gh auth status
```

Do not commit the token, paste it into an issue, or put it in a release asset.
If it leaks, revoke it in GitHub OAuth settings and log in again.

## Worker access with a Supabase session

Android and iOS use Supabase GitHub PKCE for app sign-in. The Worker verifies
the Supabase access token against `/auth/v1/user` and accepts it as a bearer
token for user-facing routes: chat, vision, image generation, conversations,
memory, physics, medical triage, protein tools, `/brain`, `/state`, `/vortex`,
and `/capabilities`.

Admin routes such as `/diagnose`, `/source`, and `/init-consciousness` still
require the Worker gate key. A signed-in user does not need the gate key for
normal app use.

The CLI token is only for local Git and GitHub API work. Do not add provider
keys or the Worker gate key to the token file.
