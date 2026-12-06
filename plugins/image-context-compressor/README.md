# Image Context Compressor

Codex plugin package for high-quality WebP preprocessing before `view_image`
adds an image to conversation context.

See the repository-level [README](../../../README.md) for installation,
configuration, security, and uninstall instructions.

The package includes:

- Portable `PreToolUse` hook definitions.
- Windows and Unix interpreter launchers.
- A Pillow-based compressor with adaptive quality and a bounded cache.
- A skill describing safe image-context behavior.
