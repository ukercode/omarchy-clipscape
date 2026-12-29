# Changelog

All notable changes to Clipscape+ and the original Clipscape. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## 1.2.0 - 2026-12-29

### Added

- Print image and text clips from the actions menu or with **Ctrl+P**, with page
  preview, standard Qt Page Setup, printer selection, and PDF output.
- Remember the selected paper size, orientation, and margins, with a **Restore defaults** button.
- Cycle through visible clipboard categories with **←/→**, wrapping at either end.

### Changed

- Pin or unpin a clip with **Ctrl+Shift+P**.

## 1.1.1 - 2026-12-27

### Fixed

- Create a fresh file dialog for each save to prevent a Quickshell crash when
  saving a clip after reopening the picker.

## [1.1.0] - 2026-12-10

First Clipscape+ release, based on Clipscape 1.0.1 by qempexe.

### Added

- View image clips with the desktop's default image app, with Omaview as a fallback.
- Edit image clips in Omasnap from the actions menu or with **Ctrl+E**. Image actions
  are hidden when the required app is unavailable.
- Save image and text clips from the actions menu or with **Ctrl+S**. Images keep
  their original format, and text can be saved as plain text or Markdown.

## [1.0.1] - 2026-11-05

### Fixed

- On Omarchy 4.5, where the bar's window spans the screen, the panel didn't open, or
  opened over the bar. It now opens off the bar's outer edge, on any edge and with any
  bar size.

## [1.0.0] - 2026-10-29

### Added

- Clipboard history that stands in for Omarchy's own: **Super+Ctrl+V** and Clipboard in
  the Omarchy menu open Clipscape's picker. The history Omarchy kept is brought in the
  first time, pictures too.
- Text, links, emails, numbers, code, colors, copied files and pictures, each with an
  icon, a thumbnail or a swatch, and filters for each kind.
- Search as you type, with first-letter matches and `is:pinned`, `type:` and `app:`.
- A preview of the whole clip: the text, the picture, a color in hex, rgb and hsl, the
  files, and where and when it was copied.
- Pins in your own order, with names, that never expire and survive clearing.
- Marking several clips and pasting them together; editing a clip and keeping the edit
  as a new one; sixteen transforms; typing a clip out; Alt+1 to Alt+9.
- Pasting into the window you came from with Shift+Insert, Ctrl+V or Ctrl+Shift+V.
- Privacy: copies marked secret by a password manager are never kept, apps you list are
  skipped, clips that look like passwords, tokens, keys or card numbers are hidden and
  forgotten, a pasted secret can be cleared from the clipboard, and recording can be
  paused.
- A bar button and a panel, docked or popped out, with the history and every setting:
  color schemes (Follow theme, Window borders, Custom, Monochrome), row style, spacing,
  roundness, text size, the window outline, tint and opacity, and a search box over
  every tab. An About tab with the version.
- ipc: `picker`, `panel`, `settings`, `copy`, `paste`, `pause`, `resume`, `togglePause`,
  `clear` and `status`.
- Tests: `node tests/test_model.js` and `python3 tests/test_helper.py`.

[1.1.0]: https://github.com/ukercode/omarchy-clipscape/releases/tag/v1.1.0
[1.0.1]: https://github.com/qempexe/omarchy-clipscape/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/qempexe/omarchy-clipscape/releases/tag/v1.0.0
