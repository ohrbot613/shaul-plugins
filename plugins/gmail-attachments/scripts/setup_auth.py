#!/usr/bin/env python3
"""One-time Google OAuth setup for the gmail-attachments plugin.

Walks the user through granting Gmail read access and saves the resulting
token to ~/.config/gmail-attachments/token.json, where the MCP server looks
for it.

Usage:

  # First, get an OAuth client from Google Cloud Console — see SETUP.md.
  # Then run:
  python3 scripts/setup_auth.py /path/to/client_secret.json

  # Or, if your client secret is already at the default location:
  python3 scripts/setup_auth.py

Default client secret location: ~/.config/gmail-attachments/client_secret.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
CONFIG_DIR = Path.home() / ".config" / "gmail-attachments"
DEFAULT_CLIENT_SECRET = CONFIG_DIR / "client_secret.json"
TOKEN_PATH = CONFIG_DIR / "token.json"


def main(argv: list[str]) -> int:
    if len(argv) > 2:
        print(__doc__)
        return 1
    client_secret = Path(argv[1]).expanduser() if len(argv) == 2 else DEFAULT_CLIENT_SECRET
    if not client_secret.exists():
        print(f"error: client secret not found at {client_secret}")
        print()
        print("Get one from Google Cloud Console:")
        print("  1. https://console.cloud.google.com/ → create a project")
        print("  2. Enable the Gmail API for that project")
        print("  3. APIs & Services → Credentials → Create OAuth client ID")
        print("     application type: Desktop app")
        print("  4. Download the JSON; pass its path to this script, or place")
        print(f"     it at {DEFAULT_CLIENT_SECRET}")
        return 2

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    flow = InstalledAppFlow.from_client_secrets_file(str(client_secret), SCOPES)
    print("Opening browser for Google sign-in…")
    creds = flow.run_local_server(port=0)

    info = {
        "token": creds.token,
        "refresh_token": creds.refresh_token,
        "token_uri": creds.token_uri,
        "client_id": creds.client_id,
        "client_secret": creds.client_secret,
        "scopes": list(creds.scopes or SCOPES),
        "expiry": creds.expiry.isoformat() + "Z" if creds.expiry else None,
    }
    TOKEN_PATH.write_text(json.dumps(info, indent=2))
    TOKEN_PATH.chmod(0o600)
    print(f"✓ Token saved to {TOKEN_PATH}")
    print()
    print("The plugin will now find it automatically. Restart Claude (Cowork")
    print("or Claude Code) so the MCP server reloads with the new token.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
