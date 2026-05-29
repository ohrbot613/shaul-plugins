# shaul-plugins

Private marketplace of plugins for Claude Code and Cowork Desktop, built for Shaul's setup.

## Plugins

| Plugin | What it does |
|---|---|
| [`gmail-attachments`](plugins/gmail-attachments/) | Search Gmail and download file attachments to disk so other skills can read them. Reuses the Hermes Google OAuth token at `~/.hermes/google_token.json`. |

## Installing

### Cowork Desktop

1. Open Cowork → Plugins → Add marketplace → enter `ohrbot613/shaul-plugins`.
2. Install `gmail-attachments` from the marketplace.
3. Start a new chat — the three tools (`search_messages_with_attachments`, `list_attachments`, `download_attachment`) appear automatically.

### Claude Code

```bash
claude plugin marketplace add ohrbot613/shaul-plugins
claude plugin install gmail-attachments@shaul-plugins
```

## Requirements

- macOS with Hermes installed and Google OAuth completed (token at `~/.hermes/google_token.json` with `gmail.readonly` scope).
- Python 3 at `/Users/shual/miniconda3/bin/python3` with `google-api-python-client`, `google-auth`, and `mcp` packages installed.
