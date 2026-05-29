---
name: gmail-attachments
description: >
  This skill should be used when the user wants to access the contents of a
  file that arrived as a Gmail attachment. Trigger phrases include "the PDF
  from <person>", "the attachment Bob sent", "grab the spreadsheet from that
  email", "CV from that candidate", "invoice attached to <message>", "read the
  resume she emailed me", "download the contract from <sender>". The built-in
  Gmail connector can search and read message bodies but cannot download
  attachment content — this skill is the bridge. Saves files to
  ~/Downloads/gmail-attachments/ by default and returns local paths so
  downstream skills (xlsx, pdf, docx, etc.) can read them.
metadata:
  version: "0.2.0"
---

# gmail-attachments

Use the three tools exposed by this plugin's MCP server — they are named
`mcp__plugin_gmail-attachments_gmail-attachments__search_messages_with_attachments`,
`mcp__plugin_gmail-attachments_gmail-attachments__list_attachments`, and
`mcp__plugin_gmail-attachments_gmail-attachments__download_attachment`.

## When to use this skill

The user is asking for the **contents of a file** that came in an email. The
regular Gmail connector lets you search threads and read bodies but does not
expose attachment download. Reach for these tools whenever an email
attachment is the source of truth — resumes/CVs, invoices, contracts,
spreadsheets, screenshots, signed docs.

## Workflow

### 1. Find the right message

Call `search_messages_with_attachments` with a Gmail search query. The clause
`has:attachment` is auto-applied — don't add it yourself unless you also need
`filename:pdf` style narrowing.

Good queries:

- `from:bob@acme.com newer_than:14d` — recent attachments from a sender
- `subject:"AI automation" newer_than:30d` — by subject
- `filename:pdf from:hr@acme.com` — restrict to PDFs
- empty string — latest 10 messages with any attachment

Returns a list of `{id, from, subject, date, snippet}`. Pick the right one.
If multiple match and intent is ambiguous, ask the user.

### 2. (Optional) Inspect attachments

Call `list_attachments(message_id)` to see exactly what's on a message —
filename, mime type, size — before downloading. Useful when a message has
several files and the user only wants one.

### 3. Download

Call `download_attachment(message_id, only="", out_dir="")`.

- `only=""` (default) → download every attachment on the message.
- `only="invoice"` → download attachments whose filename contains "invoice"
  (case-insensitive substring match).
- `only="0"` → download just the first attachment (numeric index).
- `out_dir=""` → save to `~/Downloads/gmail-attachments/` (default).
- `out_dir="~/Documents/SecondBrain/raw"` → save somewhere specific.

Returns `{savedTo, files: [{path, filename, mimeType, bytes}]}`.

### 4. Read the file

Hand each returned `path` to the right downstream tool:

- `.pdf` → the `pdf` skill, or read with the Read tool.
- `.xlsx`/`.xlsm`/`.csv` → the `xlsx` skill.
- `.docx` → the `docx` skill.
- `.pptx` → the `pptx` skill.
- text/markdown → Read tool directly.

## Failure modes

- **"No Google OAuth token found"** — the plugin hasn't been set up on this
  machine. Direct the user to the plugin's README: run
  `scripts/setup_auth.py` for a one-time browser-based OAuth flow, or set
  `$GMAIL_ATTACHMENTS_TOKEN` to point at an existing token file, or install
  Hermes and let it authorize Google. Don't try to fix it yourself — it
  requires browser interaction.
- **"token lacks gmail.readonly"** — The token was issued with narrower
  scopes than this plugin needs. Tell the user to re-run setup with
  `gmail.readonly` requested.
- **"No attachments on message"** — The message you picked doesn't actually
  have attachments (rare with `has:attachment` auto-applied, but possible if
  the user passes a custom query that overrides it).

## Naming and collision handling

- Filenames are sanitized (path separators and control characters stripped).
- Name collisions get auto-renamed `file(1).pdf`, `file(2).pdf`, etc. — files
  are never overwritten.
