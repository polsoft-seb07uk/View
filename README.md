# View

**A lightweight text file viewer and editor for Windows**

![Version](https://img.shields.io/badge/version-2.0-0078d4)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![License](https://img.shields.io/badge/license-Freeware-brightgreen)
![Language](https://img.shields.io/badge/PL%2FEN-supported-blue)

> Released by **polsoft.ITS™ Group**

---

<p align="center">
  <img src="screenshot.png" alt="View v2.0 — startup screen" width="800">
</p>

---

## About

**View** is a fast, portable text file viewer and editor. No installation required — just run `View.exe`. The app stores its settings in a JSON file next to itself, so you can carry it on a USB drive and run it on any computer without leaving a trace on the system.

The application has been completely rewritten from Tkinter to **PyQt6**, keeping every feature of the previous version and adding a frameless window with its own custom title bar.

---

## ✨ Features

- 🖼️ **Frameless window** with a custom title bar — drag with <kbd>Alt</kbd>+<kbd>Left Click</kbd> anywhere on the window
- 🌗 **Dark / light theme** inspired by VS Code's color scheme
- 🇬🇧🇵🇱 **Full PL/EN support** — switch language in settings
- 👁️ **Preview and edit modes** with file saving
- 📝 **Markdown / HTML preview** rendered as formatted text (in preview mode)
- 📊 **Status bar**: file name, extension, encoding, size, line/word/character count, cursor position, selection
- 🔍 **Find bar** (<kbd>Ctrl</kbd>+<kbd>F</kbd>, <kbd>F3</kbd>, <kbd>Shift</kbd>+<kbd>F3</kbd>, <kbd>Enter</kbd>/<kbd>Shift</kbd>+<kbd>Enter</kbd>, <kbd>Esc</kbd>)
- 🖥️ **Fullscreen mode** (<kbd>Alt</kbd>+<kbd>Enter</kbd>)
- 🔢 **Line numbers** and active line highlighting (optional)
- ⚙️ **Settings dialog** with tabs: Editor / Window / Startup / About
- 🚀 **Startup file** opened automatically on launch
- 💾 **Remembers** window size and position, plus the last used encoding
- 📦 **Fully portable** — settings stored in a JSON file next to the program, no registry entries

---

## 📥 Download and run

1. Download `View.exe` (no installer required).
2. Place it in any folder — preferably its own, since a settings file will appear next to it.
3. Double-click to run. Done.

No dependencies required — everything is bundled into the `.exe` file.

---

## ⌨️ Keyboard shortcuts

| Shortcut | Action |
|---|---|
| <kbd>Ctrl</kbd>+<kbd>N</kbd> | New file |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | Open file |
| <kbd>Ctrl</kbd>+<kbd>R</kbd> | Reload |
| <kbd>Ctrl</kbd>+<kbd>E</kbd> | Toggle edit mode |
| <kbd>Ctrl</kbd>+<kbd>S</kbd> | Save |
| <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd> | Save as... |
| <kbd>Ctrl</kbd>+<kbd>F</kbd> | Find |
| <kbd>F3</kbd> / <kbd>Shift</kbd>+<kbd>F3</kbd> | Next / previous search result |
| <kbd>Ctrl</kbd>+<kbd>A</kbd> | Select all |
| <kbd>Alt</kbd>+<kbd>Enter</kbd> | Fullscreen |
| <kbd>Alt</kbd>+<kbd>Left Click</kbd> | Drag window |
| <kbd>Esc</kbd> | Close find bar / close program |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | Close program |

---

## 🗂️ Supported files

Opened as plain text by default, with a dedicated preview for:

| Extension | Preview |
|---|---|
| `.md`, `.markdown`, `.mkd`, `.mdown` | Markdown → formatted text |
| `.html`, `.htm`, `.xhtml` | HTML → formatted text |
| `.txt`, `.log`, `.csv`, `.ini`, `.cfg` and others | Plain text |

Supported encodings: **UTF-8**, **CP1250**, **CP1252**, **Latin-2**.

---

## ⚙️ Settings

Available from the menu (⚙ Settings) across four tabs:

- **Editor** — font, size, tab width, word wrap, line numbers, line highlighting, default encoding
- **Window** — startup size, opacity, theme, language
- **Startup** — file opened automatically on launch, remember window size/position
- **About** — version and author information

All settings are stored in a portable JSON file next to `View.exe` — deleting this file restores the defaults.

---

## 📄 License

**Freeware** — free for both personal and business use.

---

## 👤 Author

**Sebastian Januchowski**
polsoft.ITS™ Group

---

<sub>View v2.0 · Built with PyQt6</sub>
