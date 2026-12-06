# Changelog

## 0.2.2

- Prefer the active `python` executable on Windows before trying the `py`
  launcher.
- Fixed GitHub Actions on Windows where `py.exe` existed without Pillow.

## 0.2.1

- Added raw-byte hook transport for Unicode paths on Windows.
- Added a persisted Python interpreter path for reliable desktop startup.
- Added cross-platform launcher integration tests.

## 0.2.0

- Replaced machine-specific Python paths with portable Windows and Unix hooks.
- Added Windows and Unix installers and uninstallers.
- Added safe user-hook merging with backups.
- Added local virtual environment bootstrap for Pillow.
- Added public repository documentation, security guidance, and CI.

## 0.1.6

- Added high-quality WebP compression before `view_image`.
- Added adaptive quality and resolution fallbacks.
- Added bounded local caching.
