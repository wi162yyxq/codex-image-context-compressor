# Image Context Compressor for Codex

[![CI](https://github.com/wi162yyxq/codex-image-context-compressor/actions/workflows/ci.yml/badge.svg)](https://github.com/wi162yyxq/codex-image-context-compressor/actions/workflows/ci.yml)

[简体中文](README.zh-CN.md) | **English**

A local Codex plugin that replaces large image files with high-quality WebP
copies immediately before `view_image` adds them to conversation context.

The plugin preserves original files, avoids text summarization, and caches
compressed copies locally.

## Why

Codex resends conversation images on later turns. A long visual session can
therefore exceed an upstream gateway's request-body limit even when the model
token window is far from full. This plugin reduces image bytes before they
enter the conversation while leaving text untouched.

Measured example:

- Original PNG: 2.89 MiB at 1536 x 1024
- Compressed WebP: 0.44 MiB at the same resolution
- Full test conversation: about 4.1 MB before, 0.69 MB after

## Requirements

- Codex desktop or Codex CLI with plugin marketplace support
- Python 3.10 or newer
- Pillow

The Windows and Unix installers create an isolated virtual environment and
install Pillow if the system Python does not already have it.

## Recommended Installation

Clone or download this repository, then run the installer:

### Windows

```powershell
git clone https://github.com/wi162yyxq/codex-image-context-compressor.git
cd codex-image-context-compressor
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

### macOS or Linux

```sh
git clone https://github.com/wi162yyxq/codex-image-context-compressor.git
cd codex-image-context-compressor
sh ./install.sh
```

The installer:

1. Verifies Python and installs Pillow into a private virtual environment when
   needed.
2. Registers this repository as the `image-context-tools` marketplace.
3. Installs `image-context-compressor@image-context-tools`.
4. Safely merges a compatibility `PreToolUse` hook into
   `$CODEX_HOME/hooks.json` without overwriting unrelated hooks.

Restart Codex after installation. Then open `Settings > Hooks` and review and
trust `Compressing image for context`.

The compatibility hook references the cloned repository path. Keep the
directory in place, or rerun the installer after moving it.

## Marketplace Installation

```powershell
codex plugin marketplace add wi162yyxq/codex-image-context-compressor
codex plugin add image-context-compressor@image-context-tools
```

Codex can also use any Git host with an explicit URL:

```powershell
codex plugin marketplace add https://git.example.com/team/codex-plugins.git --ref main
```

Plugin lifecycle hooks are intentionally untrusted until the user reviews
them. Installation cannot and should not bypass that security step.

## Behavior

- Images below 64 KiB are unchanged.
- Images up to 4096 px keep their original dimensions.
- Default WebP quality is 92.
- If the first result remains large, quality falls back to 88.
- A final fallback may reduce the longest side to 3072 px.
- Compression failures return the original image path.
- The cache is limited to 512 MiB by default.
- Text history is never summarized by this plugin.

Original image files are never modified.

## Scope

Supported:

- Local images read through the Codex `view_image` tool
- Screenshots, renders, diagrams, and photo references
- Windows, macOS, and Linux

Not covered:

- Images pasted directly into a user message
- Hosted or MCP tools that return images without calling `view_image`
- A conversation that is already oversized from historical inline images

For a conversation that has already exceeded an upstream limit, start a new
chat. Historical images cannot be retroactively replaced by this plugin.

## Configuration

The compressor reads these optional environment variables:

```text
CODEX_IMAGE_COMPRESSOR_QUALITY=92
CODEX_IMAGE_COMPRESSOR_FALLBACK_QUALITY=88
CODEX_IMAGE_COMPRESSOR_MAX_SIDE=4096
CODEX_IMAGE_COMPRESSOR_MIN_BYTES=65536
CODEX_IMAGE_COMPRESSOR_CACHE_LIMIT_BYTES=536870912
```

Compression is local. The hook does not upload images or call remote services.

## Uninstall

### Windows

```powershell
.\uninstall.ps1
```

### macOS or Linux

```sh
sh ./uninstall.sh
```

Restart Codex after uninstalling so the hook list is reloaded.

## Development

```powershell
python -m pip install Pillow
python -m unittest discover -s plugins/image-context-compressor/tests -p "test_*.py" -v
python -m unittest discover -s tests -p "test_*.py" -v
```

The repository includes a GitHub Actions workflow that validates JSON,
compiles Python files, and runs the tests on Windows and Linux.

## Security

Review [SECURITY.md](SECURITY.md) before installing hooks from any repository.
Codex requires an explicit trust decision for non-managed hooks.

## License

MIT
