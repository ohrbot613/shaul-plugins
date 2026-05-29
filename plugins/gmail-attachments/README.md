# gmail-attachments

Cowork plugin that lets Claude search Gmail for messages with attachments and download those attachments to disk, so other skills (xlsx, pdf, docx, etc.) can read the file contents.

The built-in Gmail connector exposes search, thread reading, labels, and drafts — but **not** attachment download. This plugin fills that gap.

## What it gives Claude

Three new tools:

- **`search_messages_with_attachments(query, limit)`** — find messages with files attached.
- **`list_attachments(message_id)`** — see filename, type, and size before downloading.
- **`download_attachment(message_id, only, out_dir)`** — save attachments to disk; returns local paths.

A skill (`gmail-attachments`) also ships with the plugin so Claude knows when to reach for these tools — triggers on phrases like "the PDF from Bob", "grab the CV from that candidate", "the spreadsheet attached to that email".

## How it authenticates

This plugin **reuses the Google OAuth token already authorized for Hermes** at `~/.hermes/google_token.json`. Same Mac, same user, same token. No separate OAuth dance, no Google Cloud Console setup.

Required scope: `https://www.googleapis.com/auth/gmail.readonly` (Hermes typically grants this plus broader Gmail/Drive/Calendar scopes).

If Hermes isn't installed or its Google auth has been revoked, this plugin won't work. To fix: re-run Hermes Google auth setup.

## Requirements

- macOS (paths assume `~/.hermes/`).
- Python 3 with `google-api-python-client`, `google-auth`, and `mcp` packages installed and reachable at `/Users/shual/miniconda3/bin/python3`.
  - If your Python lives elsewhere, edit `.mcp.json` and change the `command` field.
  - To install missing packages: `/Users/shual/miniconda3/bin/python3 -m pip install google-api-python-client google-auth mcp`.

## Where files land

By default, attachments save to `~/Downloads/gmail-attachments/`. Override per-call with the `out_dir` argument to `download_attachment`.

Filenames are sanitized; collisions get auto-renamed `file(1).pdf` etc. so nothing is ever overwritten.

## Usage examples (what Claude will do under the hood)

**"Get the CV from that candidate's email":**
1. `search_messages_with_attachments(query="from:candidate@example.com filename:pdf", limit=5)`
2. Pick the right message.
3. `download_attachment(message_id="...")`
4. Read the returned path with the `pdf` skill.

**"Pull all the invoices from Stripe this month":**
1. `search_messages_with_attachments(query="from:stripe.com newer_than:30d", limit=20)`
2. Loop through messages, call `download_attachment` on each.
3. Hand paths to whatever processes invoices.

## Not for

- Sending email — use the Gmail connector for that.
- Forwarding attachments — download here, then forward via the Gmail connector if needed.
- Web-hosted Cowork (claude.ai in a browser) — this plugin runs locally and assumes the Hermes token is on the same machine.
