# Tokens for the CLI presets

Two providers spawn a CLI and use a subscription instead of an API key.
Each needs one token in `.env`.

| Provider | `.env` variable | Where it comes from | Stops working when |
|---|---|---|---|
| `claude-code` | `CLAUDE_CODE_OAUTH_TOKEN` | `claude setup-token` | it expires (about a year) |
| `copilot-cli` | `COPILOT_GITHUB_TOKEN` | `gh auth token`, or a fine-grained PAT | you log out of `gh`, or the PAT expires |

No token → the preset falls back to local `fast` (Ollama) before the run.
In an interactive run it asks first; piped or in the background it just switches.

---

## Claude Code token

1. In your own terminal on the host (not inside an AI chat — it prints a secret):

   ```bash
   claude setup-token
   ```

2. Log in when the browser opens.
3. Copy the printed token (`sk-ant-oat01-...`).
4. Put it in `.env`:

   ```env
   CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-...
   ```

Why not reuse your normal Claude Code login:

- The host CLI refreshes `~/.claude/.credentials.json` and revokes the old token.
- A container keeps the old copy, so long runs died with
  `401 OAuth access token has been revoked`.
- The `setup-token` token does not rotate.

Billing: your Claude subscription, no API credit.

---

## Copilot token

### Option A — reuse your `gh` login (simplest)

1. Check you are logged in; if not, run `gh auth login`:

   ```bash
   gh auth status
   ```

2. Either store it in `.env` once:

   ```bash
   echo "COPILOT_GITHUB_TOKEN=$(gh auth token)" >> .env
   ```

   or pass it per run, leaving `.env` untouched (the caller's environment wins over `.env`):

   ```bash
   COPILOT_GITHUB_TOKEN=$(gh auth token) 2brain .
   ```

Trade-offs:

- The `gh` token (`gho_...`) carries all of `gh`'s scopes — broader than Copilot needs.
- `gh auth logout` or a fresh `gh auth login` kills the stored copy. Repeat step 2.

### Option B — a fine-grained PAT (narrowest)

1. Open <https://github.com/settings/personal-access-tokens> → generate a new token.
2. Account permissions → **Copilot Requests**.
3. Put it in `.env`:

   ```env
   COPILOT_GITHUB_TOKEN=github_pat_...
   ```

Not accepted: classic PATs (`ghp_...`).

### Request allowance

- Every call draws on the Copilot plan's premium requests. A wiki run is one call per page.
- `You have exceeded your monthly quota` means the allowance is spent until the plan resets.
  This is not a login error, so 2brain does not fall back — point the preset elsewhere until then.
