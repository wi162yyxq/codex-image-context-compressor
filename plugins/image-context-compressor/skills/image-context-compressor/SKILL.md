---
name: image-context-compressor
description: Use when Codex needs to inspect local screenshots, renders, or other images and should keep image context compact without summarizing text history.
---

# Image Context Compressor

The bundled `PreToolUse` hook automatically preprocesses files read through
Codex `view_image`.

## Behavior

- The original image remains on disk and is never modified.
- Images below 64 KiB are left unchanged.
- Images up to 4096 px use WebP quality 92 without downscaling.
- If the first result is still large, the hook retries at quality 88 and may
  reduce the longest side to 3072 px.
- Compression failures are logged and the original path is used.
- Conversation text is not summarized or compacted by this plugin.

## Usage

Continue using `view_image` normally for local image files. The hook substitutes
a cached compressed path before the image reaches model context.

For very small text or pixel-exact visual work, inspect a tightly cropped region
at native resolution. The crop is still compressed, but no global downscaling is
applied for images up to 4096 px.

Images pasted directly into a user message do not pass through the `view_image`
tool and are outside this hook's coverage.
