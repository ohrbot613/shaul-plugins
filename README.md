# shaul-plugins

A small marketplace of generally-useful plugins for Claude Code and Cowork Desktop.

## Plugins

| Plugin | What it does |
|---|---|
| [`gmail-attachments`](plugins/gmail-attachments/) | Search Gmail and download file attachments to disk so Claude's `pdf` / `xlsx` / `docx` skills can read them. |

## Installing this marketplace

### Cowork Desktop

1. Open Cowork → Plugins → **Add marketplace**.
2. Enter `ohrbot613/shaul-plugins` (or paste the GitHub URL).
3. Install whichever plugins you want from the marketplace listing.
4. Each plugin has its own setup instructions in its README — follow those before using.

### Claude Code

```bash
claude plugin marketplace add ohrbot613/shaul-plugins
claude plugin install <plugin-name>@shaul-plugins
```

## Requirements

Each plugin documents its own dependencies. Most need Python 3.9+ on PATH and a handful of Python packages — see each plugin's `requirements.txt`.

## License

MIT.
