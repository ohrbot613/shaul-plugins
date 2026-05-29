# gmail-attachments

A Claude plugin (works in Cowork Desktop and Claude Code) that gives Claude three tools for working with Gmail attachments:

- **`search_messages_with_attachments(query, limit)`** — find messages that have files attached.
- **`list_attachments(message_id)`** — inspect attachment metadata before downloading.
- **`download_attachment(message_id, only, out_dir)`** — save attachments to disk; returns local paths.

The built-in Gmail connector lets Claude search/read threads but can't download attachment content. This plugin fills that gap.

A skill (`gmail-attachments`) ships alongside the tools so Claude knows when to reach for them — triggers on phrases like *"the PDF from Bob"*, *"grab the CV from that candidate"*, *"the invoice attached to last week's email"*.

## Install

### Cowork Desktop

1. Plugins panel → **Add marketplace** → paste `ohrbot613/shaul-plugins`.
2. Install `gmail-attachments` from the marketplace.
3. Set up auth (see below).
4. Restart Cowork. New chats will see the tools.

### Claude Code

```bash
claude plugin marketplace add ohrbot613/shaul-plugins
claude plugin install gmail-attachments@shaul-plugins
```

Then set up auth (see below).

## Authentication

The plugin needs a Google OAuth token with `gmail.readonly` scope. It looks for one in this order:

1. **`$GMAIL_ATTACHMENTS_TOKEN`** — explicit path override (env var).
2. **`~/.config/gmail-attachments/token.json`** — the plugin's own location.
3. **`~/.hermes/google_token.json`** — fallback for [Hermes](https://github.com/) users.

### Setup option A: I already use Hermes

Nothing to do. If Hermes has authorized Google with `gmail.readonly` scope, this plugin reuses that token automatically.

### Setup option B: Standalone (no Hermes)

Do this once per machine:

1. **Get an OAuth client from Google Cloud Console:**
   - https://console.cloud.google.com/ → create a project
   - Enable the Gmail API
   - APIs & Services → Credentials → Create OAuth client ID → application type **Desktop app**
   - Download the JSON file

2. **Run the setup script:**
   ```bash
   pip install -r requirements.txt
   python3 scripts/setup_auth.py /path/to/client_secret.json
   ```
   A browser opens; sign in to Google and grant Gmail read access. The script saves a token to `~/.config/gmail-attachments/token.json`.

3. **Restart Claude.** New chats will see the tools.

## Requirements

- Python 3.9+ available as `python3` on PATH.
- Python packages: `google-api-python-client`, `google-auth`, `google-auth-oauthlib`, `mcp`.
  Install with:
  ```bash
  pip install -r requirements.txt
  ```

## Defaults & behavior

- Attachments save to `~/Downloads/gmail-attachments/` unless `download_attachment` is called with a different `out_dir`.
- Filenames are sanitized; collisions auto-rename to `file(1).pdf`, `file(2).pdf` so nothing is overwritten.
- Tools return local file paths — Claude reads files from disk rather than ingesting base64 into context (faster, avoids token bloat).
- The `has:attachment` clause is auto-added to queries unless you already specified `filename:` or attachment-related operators.

## Privacy & security

- The plugin never sends data anywhere except Google's Gmail API on your behalf.
- Tokens stay on your machine in `~/.config/gmail-attachments/token.json` (mode 0600) or wherever you point `$GMAIL_ATTACHMENTS_TOKEN`.
- The plugin only requests `gmail.readonly` — it cannot send, modify, or delete email.

## Not for

- Sending email — use the built-in Gmail connector.
- Web-hosted Cowork (claude.ai in a browser) — this plugin runs as a local MCP server and requires the desktop app.

## License

MIT.
