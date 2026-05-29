#!/usr/bin/env python3
"""Gmail attachments MCP server.

Exposes three tools so Claude (Cowork or Claude Code) can find and download
Gmail attachments:
  - search_messages_with_attachments(query, limit)
  - list_attachments(message_id)
  - download_attachment(message_id, only, out_dir)

Authentication: the plugin needs a Google OAuth token with at least the
gmail.readonly scope. It looks for one in this order:

  1. $GMAIL_ATTACHMENTS_TOKEN — explicit path override
  2. ~/.config/gmail-attachments/token.json — the plugin's own location;
     created by running scripts/setup_auth.py once per user
  3. ~/.hermes/google_token.json — fallback if the user runs Hermes
     (https://github.com/...) and already authorized Google there

Downloads land in ~/Downloads/gmail-attachments/ by default. Tools return
local file paths — the calling Claude reads files from disk rather than
ingesting base64 into context.
"""
from __future__ import annotations

import base64
import json
import os
import re
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from mcp.server.fastmcp import FastMCP

DEFAULT_OUT = Path.home() / "Downloads" / "gmail-attachments"
REQUIRED_SCOPE = "https://www.googleapis.com/auth/gmail.readonly"
PLUGIN_TOKEN = Path.home() / ".config" / "gmail-attachments" / "token.json"
HERMES_TOKEN = Path.home() / ".hermes" / "google_token.json"

mcp = FastMCP("gmail-attachments")


def _find_token() -> Path:
    """Return the path to a usable Google token, or raise with setup help."""
    override = os.environ.get("GMAIL_ATTACHMENTS_TOKEN")
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override).expanduser())
    candidates.append(PLUGIN_TOKEN)
    candidates.append(HERMES_TOKEN)
    for p in candidates:
        if p.exists():
            return p
    tried = "\n  ".join(str(p) for p in candidates)
    raise RuntimeError(
        "No Google OAuth token found. Looked in:\n  "
        + tried
        + "\n\nFix one of these:\n"
        "  1. Run scripts/setup_auth.py (in this plugin) to do a one-time\n"
        "     OAuth flow and save a token to ~/.config/gmail-attachments/token.json.\n"
        "  2. Set GMAIL_ATTACHMENTS_TOKEN=/path/to/token.json if you already\n"
        "     have a Google token JSON file elsewhere.\n"
        "  3. Install Hermes and authorize its Google integration (this plugin\n"
        "     will then reuse ~/.hermes/google_token.json automatically)."
    )


def _service():
    token_path = _find_token()
    info = json.loads(token_path.read_text())
    scopes = info.get("scopes") or []
    if REQUIRED_SCOPE not in scopes:
        raise RuntimeError(
            f"Token at {token_path} lacks required scope {REQUIRED_SCOPE}.\n"
            f"Current scopes: {scopes}\n"
            "Re-authorize with gmail.readonly (run scripts/setup_auth.py)."
        )
    creds = Credentials.from_authorized_user_info(info)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        info["token"] = creds.token
        if creds.expiry:
            info["expiry"] = creds.expiry.isoformat() + "Z"
        try:
            token_path.write_text(json.dumps(info, indent=2))
        except OSError:
            # token file may be read-only (e.g. system-managed); silently skip
            pass
    return build("gmail", "v1", credentials=creds, cache_discovery=False)


def _walk_parts(payload: dict[str, Any]):
    stack = [payload]
    while stack:
        p = stack.pop()
        if not p:
            continue
        if p.get("parts"):
            stack.extend(p["parts"])
        yield p


def _attachments_in(message: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for part in _walk_parts(message.get("payload", {})):
        body = part.get("body", {})
        filename = part.get("filename")
        att_id = body.get("attachmentId")
        if filename and att_id:
            out.append({
                "filename": filename,
                "mimeType": part.get("mimeType"),
                "size": body.get("size"),
                "attachmentId": att_id,
            })
    return out


def _safe_filename(name: str) -> str:
    name = re.sub(r"[\x00-\x1f/\\]", "_", name)
    return name[:200] or "attachment"


@mcp.tool()
def search_messages_with_attachments(query: str = "", limit: int = 10) -> dict:
    """Find Gmail messages that have attachments.

    Args:
        query: Gmail search syntax (e.g. "from:bob@acme.com newer_than:14d",
            "subject:invoice", "filename:pdf"). The clause "has:attachment"
            is auto-added unless the query already mentions attachments.
            Pass an empty string to list the most recent messages with any
            attachment.
        limit: Max messages to return (default 10, max 50).

    Returns:
        {messages: [{id, threadId, from, subject, date, snippet}], count, query}
    """
    svc = _service()
    q = query.strip()
    if "has:attachment" not in q and "filename:" not in q:
        q = f"has:attachment {q}".strip()
    limit = max(1, min(50, int(limit)))
    resp = svc.users().messages().list(userId="me", q=q, maxResults=limit).execute()
    ids = [m["id"] for m in resp.get("messages", [])]
    results = []
    for mid in ids:
        msg = svc.users().messages().get(
            userId="me", id=mid, format="metadata",
            metadataHeaders=["From", "Subject", "Date"],
        ).execute()
        headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
        results.append({
            "id": mid,
            "threadId": msg.get("threadId"),
            "from": headers.get("From"),
            "subject": headers.get("Subject"),
            "date": headers.get("Date"),
            "snippet": msg.get("snippet"),
        })
    return {"query": q, "count": len(results), "messages": results}


@mcp.tool()
def list_attachments(message_id: str) -> dict:
    """List the attachments on a Gmail message (or the latest message in a thread).

    Args:
        message_id: A Gmail message id OR thread id. If a thread id is given,
            the latest message in the thread is used.

    Returns:
        {messageId, from, subject, date, attachments: [{filename, mimeType, size, attachmentId}]}
    """
    svc = _service()
    try:
        msg = svc.users().messages().get(userId="me", id=message_id, format="full").execute()
    except HttpError as e:
        if e.resp.status == 404:
            thread = svc.users().threads().get(userId="me", id=message_id).execute()
            msgs = thread.get("messages", [])
            if not msgs:
                raise RuntimeError(f"No messages in thread {message_id}")
            msg = msgs[-1]
        else:
            raise
    headers = {h["name"]: h["value"] for h in msg["payload"].get("headers", [])}
    return {
        "messageId": msg["id"],
        "from": headers.get("From"),
        "subject": headers.get("Subject"),
        "date": headers.get("Date"),
        "attachments": _attachments_in(msg),
    }


@mcp.tool()
def download_attachment(
    message_id: str,
    only: str = "",
    out_dir: str = "",
) -> dict:
    """Download one or all attachments from a Gmail message to disk.

    Args:
        message_id: Gmail message id (use search_messages_with_attachments first).
        only: Optional filter — pass a filename substring (case-insensitive)
            or a numeric index (0-based) to download just one attachment.
            Empty string downloads all attachments on the message.
        out_dir: Optional output directory. Defaults to
            ~/Downloads/gmail-attachments/. Created if missing.

    Returns:
        {messageId, savedTo, files: [{path, filename, mimeType, bytes}]}
        Use the returned paths with the Read tool to load file contents.
    """
    svc = _service()
    msg = svc.users().messages().get(userId="me", id=message_id, format="full").execute()
    atts = _attachments_in(msg)
    if not atts:
        raise RuntimeError(f"No attachments on message {message_id}")

    selected = atts
    if only:
        if only.isdigit():
            idx = int(only)
            if idx < 0 or idx >= len(atts):
                raise RuntimeError(
                    f"--only index {idx} out of range (0..{len(atts) - 1})"
                )
            selected = [atts[idx]]
        else:
            selected = [a for a in atts if only.lower() in a["filename"].lower()]
            if not selected:
                raise RuntimeError(f"No attachment matches '{only}'")

    target_dir = Path(out_dir).expanduser() if out_dir else DEFAULT_OUT
    target_dir.mkdir(parents=True, exist_ok=True)

    saved = []
    for att in selected:
        body = svc.users().messages().attachments().get(
            userId="me", messageId=message_id, id=att["attachmentId"]
        ).execute()
        data = base64.urlsafe_b64decode(body["data"])
        dest = target_dir / _safe_filename(att["filename"])
        if dest.exists():
            stem, suffix = dest.stem, dest.suffix
            i = 1
            while True:
                candidate = target_dir / f"{stem}({i}){suffix}"
                if not candidate.exists():
                    dest = candidate
                    break
                i += 1
        dest.write_bytes(data)
        saved.append({
            "path": str(dest),
            "filename": att["filename"],
            "mimeType": att["mimeType"],
            "bytes": len(data),
        })

    return {
        "messageId": message_id,
        "savedTo": str(target_dir),
        "files": saved,
    }


if __name__ == "__main__":
    mcp.run()
