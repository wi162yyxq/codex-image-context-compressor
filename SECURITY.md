# Security

Image Context Compressor is a local plugin with a lifecycle hook. The hook
receives image paths from Codex, reads only those local files, creates cached
WebP copies, and returns a replacement image path.

The plugin does not upload image data or make network requests.

## Trust Review

Non-managed Codex hooks are skipped until the user reviews and trusts them.
Before trusting this hook, review:

- `plugins/image-context-compressor/hooks/compress_image.py`
- `plugins/image-context-compressor/hooks/run_hook.ps1`
- `plugins/image-context-compressor/hooks/run_hook.sh`
- `scripts/manage_hook.py`
- Your local `$CODEX_HOME/hooks.json`

The installer preserves unrelated hooks and creates a timestamped backup before
modifying the file.

## Reporting

Do not open a public issue containing credentials, private image contents, or
other sensitive data. Use GitHub's private vulnerability reporting or contact
the repository maintainer through a private channel:

https://github.com/wi162yyxq/codex-image-context-compressor/security/advisories/new
