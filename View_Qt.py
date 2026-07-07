#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
View - lekka przegladarka / edytor plikow tekstowych (PyQt6)
Autor: Sebastian Januchowski / polsoft.ITS(TM) Group

Przepisane od zera w PyQt6 (poprzednia wersja uzywala Tkintera).
Zachowuje wszystkie funkcje wersji 2.0:

  * bezramkowe okno z wlasnym paskiem tytulu, przeciaganie Alt+LPM
  * motyw ciemny / jasny
  * pelne PL/EN
  * tryb podgladu i tryb edycji + zapis pliku
  * pasek statusu (nazwa, rozszerzenie, kodowanie, rozmiar, liczba
    linii/slow/znakow, pozycja kursora, zaznaczenie)
  * pasek wyszukiwania (Ctrl+F, F3, Shift+F3, Enter/Shift+Enter, Esc)
  * pelny ekran (Alt+Enter)
  * numerowanie linii i podswietlanie aktywnej linii (opcjonalne)
  * dialog Ustawien: Edytor / Okno / Uruchamianie / O programie
  * plik startowy otwierany automatycznie
  * zapamietywanie rozmiaru / pozycji okna / ostatniego kodowania
  * przenosne (portable) ustawienia w pliku JSON obok programu
  * podglad Markdown / HTML renderowany jako sformatowany tekst
"""

import sys
import os
import re
import json
import html as html_lib

from PyQt6.QtCore import Qt, QRect, QSize, QPoint, QTimer, QEvent
from PyQt6.QtGui import (
    QColor, QPainter, QTextFormat, QFont, QIcon, QPixmap,
    QTextCursor, QTextDocument, QGuiApplication,
    QShortcut, QKeySequence,
)
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QPlainTextEdit, QTextEdit, QTextBrowser,
    QVBoxLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QFrame, QStackedWidget,
    QMenu, QDialog, QTabWidget, QGroupBox, QGridLayout, QComboBox, QSpinBox,
    QCheckBox, QSlider, QFileDialog, QMessageBox,
)

VERSION = "2.0"
APP_ORG = "polsoft.ITS Group"
APP_NAME = "View"

IS_WINDOWS = sys.platform.startswith("win")


# ---------------------------------------------------------------------------
# Resource / portable-path helpers
# ---------------------------------------------------------------------------
def resource_path(filename):
    """Zwraca sciezke do zasobu dolaczonego do programu - dziala zarowno
    z kodu zrodlowego jak i po spakowaniu PyInstallerem (--onefile)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)


def executable_dir():
    """Katalog, w ktorym lezy plik .exe (lub skrypt .py) - uzywany do
    przechowywania przenosnego pliku ustawien obok programu."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def app_icon_path():
    for name in ("view.ico", "view.png"):
        p = resource_path(name)
        if os.path.exists(p):
            return p
    return None


def watermark_path():
    p = resource_path("watermark.png")
    return p if os.path.exists(p) else None


# ---------------------------------------------------------------------------
# Motywy kolorystyczne (inspirowane VS Code)
# ---------------------------------------------------------------------------
THEMES = {
    "dark": {
        "bg": "#1e1e1e", "bg_edit": "#252526", "fg": "#d4d4d4",
        "selection": "#264f78", "border": "#3c3c3c",
        "accent": "#0078d4", "accent2": "#005a9e",
        "sb_track": "#1e1e1e", "sb_handle": "#424242",
        "status_bg": "#007acc", "status_fg": "#ffffff", "status_sep": "#1f8ad2",
        "menu_bg": "#252526", "menu_fg": "#cccccc",
        "menu_sel_bg": "#094771", "menu_sel_fg": "#ffffff",
        "menu_border": "#454545",
        "dlg_bg": "#1e1e1e", "dlg_panel": "#252526", "dlg_border": "#3c3c3c",
        "dlg_tab_sel": "#0078d4", "dlg_tab_fg": "#969696", "dlg_label": "#cccccc",
        "dlg_input_bg": "#3c3c3c", "dlg_input_fg": "#d4d4d4",
        "dlg_grp_fg": "#0078d4", "dlg_btn_bg": "#3c3c3c", "dlg_btn_fg": "#cccccc",
        "dlg_btn_hbg": "#505050", "dlg_btn_ok_bg": "#0078d4", "dlg_sep": "#3c3c3c",
        "edit_border": "#007acc", "gutter_bg": "#1e1e1e", "gutter_fg": "#5a5a5a",
        "cur_line": "#2a2d2e", "err_fg": "#e87070",
        "titlebar_bg": "#1e1e1e", "titlebar_fg": "#cccccc", "titlebar_btn_hover": "#3c3c3c",
        "titlebar_close_hover": "#e81123",
    },
    "light": {
        "bg": "#ffffff", "bg_edit": "#fffffe", "fg": "#1e1e1e",
        "selection": "#add6ff", "border": "#d4d4d4",
        "accent": "#005fb8", "accent2": "#1a85ff",
        "sb_track": "#f3f3f3", "sb_handle": "#c1c1c1",
        "status_bg": "#005fb8", "status_fg": "#ffffff", "status_sep": "#1a85ff",
        "menu_bg": "#f3f3f3", "menu_fg": "#333333",
        "menu_sel_bg": "#005fb8", "menu_sel_fg": "#ffffff",
        "menu_border": "#d4d4d4",
        "dlg_bg": "#f3f3f3", "dlg_panel": "#ffffff", "dlg_border": "#d4d4d4",
        "dlg_tab_sel": "#005fb8", "dlg_tab_fg": "#6f6f6f", "dlg_label": "#333333",
        "dlg_input_bg": "#ffffff", "dlg_input_fg": "#1e1e1e",
        "dlg_grp_fg": "#005fb8", "dlg_btn_bg": "#e8e8e8", "dlg_btn_fg": "#333333",
        "dlg_btn_hbg": "#d4d4d4", "dlg_btn_ok_bg": "#005fb8", "dlg_sep": "#d4d4d4",
        "edit_border": "#005fb8", "gutter_bg": "#f3f3f3", "gutter_fg": "#9a9a9a",
        "cur_line": "#e8f0fe", "err_fg": "#c0392b",
        "titlebar_bg": "#f3f3f3", "titlebar_fg": "#333333", "titlebar_btn_hover": "#e0e0e0",
        "titlebar_close_hover": "#e81123",
    },
}

MONO_FONTS = ["Consolas", "Courier New", "Cascadia Code", "Cascadia Mono",
              "Lucida Console", "DejaVu Sans Mono"]

ENCODINGS = [("UTF-8", "utf-8"), ("CP1250", "cp1250"),
             ("CP1252", "cp1252"), ("Latin-2", "iso-8859-2")]

# Rozszerzenia renderowane jako "podglad" (sformatowany tekst) zamiast
# surowego kodu, gdy tryb edycji jest wylaczony.
MARKUP_EXTENSIONS = {
    ".md": "markdown", ".markdown": "markdown", ".mkd": "markdown",
    ".mdown": "markdown",
    ".html": "html", ".htm": "html", ".xhtml": "html",
}


def detect_doc_type(path):
    """Zwraca 'markdown' / 'html' / 'text' na podstawie rozszerzenia pliku."""
    ext = os.path.splitext(path)[1].lower()
    return MARKUP_EXTENSIONS.get(ext, "text")


# ---------------------------------------------------------------------------
# Teksty PL / EN
# ---------------------------------------------------------------------------
STRINGS = {
    "en": {
        "error_read": "Cannot read file:", "error_open": "Cannot open file:",
        "dlg_open_title": "Open text file",
        "dlg_filter_name": "Text files", "dlg_filter_all": "All files",
        "menu_new": "\U0001F4C4  New", "menu_open": "\U0001F4C2  Open file...", "menu_reload": "\U0001F504  Reload",
        "menu_copy": "\U0001F4CB  Copy selection", "menu_selall": "\u2714  Select all",
        "menu_wrap": "\u21A9  Word wrap", "menu_edit": "\u270F  Edit mode",
        "menu_save": "\U0001F4BE  Save", "menu_settings": "\u2699  Settings...",
        "menu_fullscreen": "\u26F6  Fullscreen", "menu_close": "\u2715  Close",
        "menu_find": "\U0001F50D  Find...",
        "save_ok": "File saved.", "save_err": "Cannot save file:",
        "ext_none": "(none)",
        "stat_words": "{n} words", "stat_chars": "{n} chars", "stat_lines": "{n} ln",
        "stat_cursor": "Ln {ln}, Col {col}", "stat_selected": "  [{n} selected]",
        "stat_ext": "ext: {e}",
        "find_label": "Find:", "find_placeholder": "Search...",
        "find_not_found": "Not found",
        "settings_title": "Settings",
        "stab_editor": "Editor", "stab_window": "Window",
        "stab_startup": "Startup", "stab_about": "About",
        "sg_font": "Font", "sg_behavior": "Behavior",
        "s_font_family": "Family:", "s_font_size": "Size:", "s_tab_size": "Tab width:",
        "s_word_wrap": "Word wrap", "s_show_lines": "Show line numbers",
        "s_highlight": "Highlight current line", "s_encoding": "Default encoding:",
        "sg_size": "Size", "sg_appearance": "Appearance",
        "s_win_w": "Width:", "s_win_h": "Height:", "s_opacity": "Opacity:",
        "s_lang": "Language:", "s_theme": "Theme:",
        "s_theme_dark": "Dark (default)", "s_theme_light": "Light",
        "sg_startup": "Startup file", "sg_behavior2": "Behavior",
        "s_startup_f": "Open on start:", "settings_startup_browse": "Browse...",
        "settings_startup_clear": "Clear",
        "s_restore_sz": "Restore window size", "s_restore_pos": "Restore window position",
        "s_remember_enc": "Remember last encoding",
        "btn_ok": "OK", "btn_cancel": "Cancel",
        "about_tagline": "Lightweight text file viewer",
        "about_license": "\U0001F193  Freeware  -  free to use, free to share",
        "menu_save_as": "\U0001F4BE\u002B  Save As...",
        "dlg_save_as_title": "Save file as",
        "unsaved_title": "Unsaved changes",
        "unsaved_msg": "The document has unsaved changes. Save them now?",
    },
    "pl": {
        "error_read": "Nie mo\u017cna odczyta\u0107 pliku:", "error_open": "Nie mo\u017cna otworzy\u0107 pliku:",
        "dlg_open_title": "Otw\u00f3rz plik tekstowy",
        "dlg_filter_name": "Pliki tekstowe", "dlg_filter_all": "Wszystkie pliki",
        "menu_new": "\U0001F4C4  Nowy", "menu_open": "\U0001F4C2  Otw\u00f3rz plik...", "menu_reload": "\U0001F504  Prze\u0142aduj",
        "menu_copy": "\U0001F4CB  Kopiuj zaznaczenie", "menu_selall": "\u2714  Zaznacz wszystko",
        "menu_wrap": "\u21A9  Zawijanie wierszy", "menu_edit": "\u270F  Tryb edycji",
        "menu_save": "\U0001F4BE  Zapisz", "menu_settings": "\u2699  Ustawienia...",
        "menu_fullscreen": "\u26F6  Pe\u0142ny ekran", "menu_close": "\u2715  Zamknij",
        "menu_find": "\U0001F50D  Znajd\u017a...",
        "save_ok": "Plik zapisany.", "save_err": "Nie mo\u017cna zapisa\u0107 pliku:",
        "ext_none": "(brak)",
        "stat_words": "{n} s\u0142\u00f3w", "stat_chars": "{n} znak\u00f3w", "stat_lines": "{n} ln",
        "stat_cursor": "Ln {ln}, Kol {col}", "stat_selected": "  [{n} zaznaczono]",
        "stat_ext": "ext: {e}",
        "find_label": "Znajd\u017a:", "find_placeholder": "Szukaj...",
        "find_not_found": "Nie znaleziono",
        "settings_title": "Ustawienia",
        "stab_editor": "Edytor", "stab_window": "Okno",
        "stab_startup": "Uruchamianie", "stab_about": "O programie",
        "sg_font": "Czcionka", "sg_behavior": "Zachowanie",
        "s_font_family": "Rodzina:", "s_font_size": "Rozmiar:", "s_tab_size": "Szeroko\u015b\u0107 taba:",
        "s_word_wrap": "Zawijanie wierszy", "s_show_lines": "Numerowanie wierszy",
        "s_highlight": "Pod\u015bwietl aktywny wiersz", "s_encoding": "Domy\u015blne kodowanie:",
        "sg_size": "Rozmiar", "sg_appearance": "Wygl\u0105d",
        "s_win_w": "Szeroko\u015b\u0107:", "s_win_h": "Wysoko\u015b\u0107:", "s_opacity": "Przezroczysto\u015b\u0107:",
        "s_lang": "J\u0119zyk:", "s_theme": "Motyw:",
        "s_theme_dark": "Ciemny (domy\u015blny)", "s_theme_light": "Jasny",
        "sg_startup": "Plik startowy", "sg_behavior2": "Zachowanie",
        "s_startup_f": "Otw\u00f3rz przy starcie:", "settings_startup_browse": "Przegl\u0105daj...",
        "settings_startup_clear": "Wyczy\u015b\u0107",
        "s_restore_sz": "Przywr\u00f3\u0107 rozmiar okna", "s_restore_pos": "Przywr\u00f3\u0107 pozycj\u0119 okna",
        "s_remember_enc": "Pami\u0119taj ostatnie kodowanie",
        "btn_ok": "OK", "btn_cancel": "Anuluj",
        "about_tagline": "Lekka przegl\u0105darka plik\u00f3w tekstowych",
        "about_license": "\U0001F193  Freeware  -  darmowy w u\u017cyciu i do udost\u0119pniania",
        "menu_save_as": "\U0001F4BE\u002B  Zapisz jako...",
        "dlg_save_as_title": "Zapisz plik jako",
        "unsaved_title": "Niezapisane zmiany",
        "unsaved_msg": "Dokument zawiera niezapisane zmiany. Zapisa\u0107 je teraz?",
    },
}


# ---------------------------------------------------------------------------
# Ustawienia (przenosny plik JSON obok programu, z awaryjnym fallbackiem
# do katalogu uzytkownika, gdyby katalog programu byl tylko-do-odczytu -
# np. uruchomienie z plyty CD lub folderu chronionego).
# ---------------------------------------------------------------------------
class Settings:
    FILENAME = "View.settings.json"

    def __init__(self):
        self._data = {}
        self._path = self._resolve_path()
        self._load()

    def _resolve_path(self):
        primary = os.path.join(executable_dir(), self.FILENAME)
        try:
            testfile = os.path.join(executable_dir(), ".~writetest")
            with open(testfile, "w") as f:
                f.write("1")
            os.remove(testfile)
            return primary
        except Exception:
            fallback_dir = os.path.join(os.path.expanduser("~"), ".view")
            os.makedirs(fallback_dir, exist_ok=True)
            return os.path.join(fallback_dir, self.FILENAME)

    def _load(self):
        try:
            with open(self._path, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        except Exception:
            self._data = {}

    def save(self):
        try:
            with open(self._path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False, indent=2)
        except Exception:
            pass

    def value(self, key, default=None):
        return self._data.get(key, default)

    def setValue(self, key, val):
        self._data[key] = val
        self.save()


# ---------------------------------------------------------------------------
# Renderowanie Markdown -> HTML (podglad w QTextBrowser). Tylko biblioteka
# standardowa - bez zewnetrznych zaleznosci. HTML jest wyswietlany wprost
# (QTextBrowser obsluguje podstawowy HTML/CSS natywnie).
# ---------------------------------------------------------------------------
_INLINE_RE = re.compile(
    r'(?P<code>`[^`]+`)'
    r'|(?P<img>!\[[^\]]*\]\([^)]+\))'
    r'|(?P<boldital>\*\*\*[^*]+\*\*\*|___[^_]+___)'
    r'|(?P<bold>\*\*[^*]+\*\*|__[^_]+__)'
    r'|(?P<ital>(?<!\w)\*[^*\n]+\*(?!\w)|(?<!\w)_[^_\n]+_(?!\w))'
    r'|(?P<link>\[[^\]]+\]\([^)]+\))'
)

_MD_FENCE_RE = re.compile(r'^\s*(```|~~~)(\w*)\s*$')
_MD_FENCE_END_RE = re.compile(r'^\s*(```|~~~)\s*$')
_MD_HR_RE = re.compile(r'^\s*([-*_])\s*(\1\s*){2,}$')
_MD_HEADER_RE = re.compile(r'^(#{1,6})\s+(.*?)\s*#*$')
_MD_QUOTE_RE = re.compile(r'^\s*>\s?(.*)$')
_MD_UL_RE = re.compile(r'^(\s*)[-*+]\s+(.*)$')
_MD_OL_RE = re.compile(r'^(\s*)(\d+)\.\s+(.*)$')


def _md_inline_to_html(text):
    """Konwertuje inline-owa skladnie Markdown na HTML (pogrubienie,
    kursywa, kod, linki, obrazy). Tekst wejsciowy jest juz zescape'owany."""
    out = []
    pos = 0
    for m in _INLINE_RE.finditer(text):
        if m.start() > pos:
            out.append(text[pos:m.start()])
        g = m.groupdict()
        if g.get("code"):
            out.append(f"<code>{g['code'][1:-1]}</code>")
        elif g.get("img"):
            mm = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', g["img"])
            alt, src = mm.groups() if mm else ("obraz", "")
            out.append(f"\U0001F5BC {html_lib.escape(alt or src)}")
        elif g.get("boldital"):
            out.append(f"<b><i>{g['boldital'][3:-3]}</i></b>")
        elif g.get("bold"):
            out.append(f"<b>{g['bold'][2:-2]}</b>")
        elif g.get("ital"):
            out.append(f"<i>{g['ital'][1:-1]}</i>")
        elif g.get("link"):
            mm = re.match(r'\[([^\]]+)\]\(([^)]+)\)', g["link"])
            label, url = mm.groups()
            out.append(f'<a href="{html_lib.escape(url, quote=True)}">{label}</a>')
        pos = m.end()
    out.append(text[pos:])
    return "".join(out)


def render_markdown_html(source, theme, family, size):
    """Konwertuje zrodlo Markdown na kompletny dokument HTML uzywany
    przez QTextBrowser jako sformatowany podglad."""
    t = theme
    lines = source.splitlines()
    body = []
    i, n = 0, len(lines)
    in_ul = in_ol = False

    def close_lists():
        nonlocal in_ul, in_ol
        if in_ul:
            body.append("</ul>")
            in_ul = False
        if in_ol:
            body.append("</ol>")
            in_ol = False

    while i < n:
        raw = lines[i]

        fence_m = _MD_FENCE_RE.match(raw)
        if fence_m:
            close_lists()
            code_lines = []
            i += 1
            while i < n and not _MD_FENCE_END_RE.match(lines[i]):
                code_lines.append(lines[i])
                i += 1
            code = html_lib.escape("\n".join(code_lines))
            body.append(f'<pre style="background:{t["dlg_input_bg"]};color:{t["fg"]};'
                        f'padding:10px;border-radius:4px;">{code}</pre>')
            i += 1
            continue

        if _MD_HR_RE.match(raw):
            close_lists()
            body.append(f'<hr style="border-color:{t["border"]};">')
            i += 1
            continue

        h_m = _MD_HEADER_RE.match(raw)
        if h_m:
            close_lists()
            level = len(h_m.group(1))
            content = _md_inline_to_html(html_lib.escape(h_m.group(2)))
            body.append(f"<h{level}>{content}</h{level}>")
            i += 1
            continue

        q_m = _MD_QUOTE_RE.match(raw)
        if q_m and raw.strip().startswith(">"):
            close_lists()
            quote_lines = [q_m.group(1)]
            i += 1
            while i < n and _MD_QUOTE_RE.match(lines[i]) and lines[i].strip().startswith(">"):
                quote_lines.append(_MD_QUOTE_RE.match(lines[i]).group(1))
                i += 1
            content = _md_inline_to_html(html_lib.escape(" ".join(quote_lines)))
            body.append(f'<blockquote style="color:{t["dlg_tab_fg"]};">{content}</blockquote>')
            continue

        ul_m = _MD_UL_RE.match(raw)
        if ul_m:
            if not in_ul:
                close_lists()
                body.append("<ul>")
                in_ul = True
            content = _md_inline_to_html(html_lib.escape(ul_m.group(2)))
            body.append(f"<li>{content}</li>")
            i += 1
            continue

        ol_m = _MD_OL_RE.match(raw)
        if ol_m:
            if not in_ol:
                close_lists()
                body.append("<ol>")
                in_ol = True
            content = _md_inline_to_html(html_lib.escape(ol_m.group(3)))
            body.append(f"<li>{content}</li>")
            i += 1
            continue

        if raw.strip() == "":
            close_lists()
            body.append("<br>")
            i += 1
            continue

        close_lists()
        content = _md_inline_to_html(html_lib.escape(raw))
        body.append(f"<p>{content}</p>")
        i += 1

    close_lists()
    css = f"""
    body {{ background:{t["bg"]}; color:{t["fg"]}; font-family:'{family}';
            font-size:{size}pt; }}
    a {{ color:{t["accent"]}; }}
    code {{ background:{t["dlg_input_bg"]}; color:{t["accent"]};
            font-family:Consolas,monospace; padding:1px 4px; border-radius:3px; }}
    h1,h2,h3,h4,h5,h6 {{ color:{t["fg"]}; }}
    """
    return f"<html><head><style>{css}</style></head><body>{''.join(body)}</body></html>"


def render_html_preview(source, theme, family, size):
    """Zwraca dokument HTML uzyty jako podglad pliku .html - wstrzykuje
    domyslny styl motywu, ale respektuje oryginalna tresc pliku."""
    t = theme
    css = (f"body{{background:{t['bg']};color:{t['fg']};"
           f"font-family:'{family}';font-size:{size}pt;}} "
           f"a{{color:{t['accent']};}}")
    if re.search(r"<\s*head", source, re.IGNORECASE):
        injected = re.sub(r"(<\s*head[^>]*>)", r"\1<style>" + css + "</style>",
                           source, count=1, flags=re.IGNORECASE)
        return injected
    return f"<html><head><style>{css}</style></head><body>{source}</body></html>"


# ---------------------------------------------------------------------------
# Edytor kodu z opcjonalna numeracja linii i podswietleniem aktywnej linii
# ---------------------------------------------------------------------------
class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class CodeEditor(QPlainTextEdit):
    """QPlainTextEdit rozszerzony o gutter z numerami linii oraz
    podswietlenie biezacej linii - odpowiednik oryginalnego LineNumbers
    z wersji Tkinter."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._line_numbers_visible = False
        self._highlight_current_line = False
        self._theme = THEMES["dark"]
        self._line_number_area = LineNumberArea(self)

        self.blockCountChanged.connect(self._update_line_number_area_width)
        self.updateRequest.connect(self._update_line_number_area)
        self.cursorPositionChanged.connect(self._refresh_extra_selections)

        self._update_line_number_area_width(0)

    def set_theme(self, theme_dict):
        self._theme = theme_dict
        self._line_number_area.update()
        self._refresh_extra_selections()

    def set_line_numbers_visible(self, visible):
        self._line_numbers_visible = visible
        self._update_line_number_area_width(0)
        self._line_number_area.setVisible(visible)

    def set_highlight_current_line(self, enabled):
        self._highlight_current_line = enabled
        self._refresh_extra_selections()

    def line_number_area_width(self):
        if not self._line_numbers_visible:
            return 0
        digits = max(2, len(str(max(1, self.blockCount()))))
        return 14 + self.fontMetrics().horizontalAdvance("9") * digits

    def _update_line_number_area_width(self, _new_block_count):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def _update_line_number_area(self, rect, dy):
        if dy:
            self._line_number_area.scroll(0, dy)
        else:
            self._line_number_area.update(0, rect.y(), self._line_number_area.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._line_number_area.setGeometry(QRect(cr.left(), cr.top(),
                                                   self.line_number_area_width(), cr.height()))

    def line_number_area_paint_event(self, event):
        if not self._line_numbers_visible:
            return
        painter = QPainter(self._line_number_area)
        t = self._theme
        painter.fillRect(event.rect(), QColor(t["gutter_bg"]))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        painter.setPen(QColor(t["gutter_fg"]))
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.drawText(0, int(top), self._line_number_area.width() - 6,
                                  self.fontMetrics().height(),
                                  Qt.AlignmentFlag.AlignRight, number)
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1

    def _refresh_extra_selections(self):
        selections = []
        if self._highlight_current_line and not self.isReadOnly():
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor(self._theme["cur_line"]))
            sel.format.setProperty(QTextFormat.Property.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            selections.append(sel)
        self.setExtraSelections(selections)


# ---------------------------------------------------------------------------
# Pasek wyszukiwania
# ---------------------------------------------------------------------------
class FindBar(QWidget):
    def __init__(self, lang, on_next, on_prev, on_close, on_text_changed, parent=None):
        super().__init__(parent)
        self._lang = lang
        self._on_next = on_next
        self._on_prev = on_prev
        self._on_close = on_close
        self._on_text_changed = on_text_changed

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(8)

        self.label = QLabel()
        self.entry = QLineEdit()
        self.entry.textChanged.connect(self._on_text_changed)
        self.entry.returnPressed.connect(self._on_next)

        self.btn_prev = QPushButton("\u2191")
        self.btn_next = QPushButton("\u2193")
        self.btn_close = QPushButton("\u2715")
        for b in (self.btn_prev, self.btn_next, self.btn_close):
            b.setFixedWidth(28)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_prev.clicked.connect(self._on_prev)
        self.btn_next.clicked.connect(self._on_next)
        self.btn_close.clicked.connect(self._on_close)

        self.lbl_info = QLabel()

        layout.addWidget(self.label)
        layout.addWidget(self.entry, 1)
        layout.addWidget(self.btn_prev)
        layout.addWidget(self.btn_next)
        layout.addWidget(self.lbl_info)
        layout.addStretch(1)
        layout.addWidget(self.btn_close)

        self.set_lang(lang)
        self.hide()

    def set_lang(self, lang):
        self._lang = lang
        s = STRINGS[lang]
        self.label.setText(s["find_label"])
        self.entry.setPlaceholderText(s["find_placeholder"])

    def apply_theme(self, theme_name):
        t = THEMES[theme_name]
        self.setStyleSheet(f"""
            FindBar {{ background:{t['menu_bg']}; }}
            QLabel {{ color:{t['menu_fg']}; background:transparent; font-family:'Segoe UI'; }}
            QLineEdit {{ background:{t['dlg_input_bg']}; color:{t['dlg_input_fg']};
                         border:1px solid {t['dlg_border']}; border-radius:3px; padding:4px 6px; }}
            QPushButton {{ background:{t['dlg_btn_bg']}; color:{t['menu_fg']};
                           border:1px solid {t['dlg_border']}; border-radius:3px; }}
            QPushButton:hover {{ background:{t['dlg_btn_hbg']}; }}
        """)
        self._theme = theme_name

    def set_info(self, text, found=True):
        t = THEMES.get(getattr(self, "_theme", "dark"), THEMES["dark"])
        color = t["err_fg"] if not found else t["menu_fg"]
        self.lbl_info.setStyleSheet(f"color:{color}; background:transparent;")
        self.lbl_info.setText(text)

    def show_bar(self):
        self.show()
        self.entry.setFocus()
        self.entry.selectAll()

    def hide_bar(self):
        self.hide()
        self.set_info("")

    def text(self):
        return self.entry.text()


# ---------------------------------------------------------------------------
# Pasek statusu
# ---------------------------------------------------------------------------
class StatusBar(QWidget):
    def __init__(self, lang, theme, parent=None):
        super().__init__(parent)
        self.setFixedHeight(26)
        self._lang = lang
        self._theme = theme
        self._file_path = None
        self._content = ""
        self._enc = "UTF-8"

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 10, 0)
        layout.setSpacing(0)

        self.lbl_filename = self._make_label(bold=True)
        self.lbl_ext = self._make_label()
        self.lbl_enc = self._make_label()
        self.lbl_size = self._make_label()
        self.lbl_lines = self._make_label()
        self.lbl_words = self._make_label()
        self.lbl_chars = self._make_label()
        self.lbl_cursor = self._make_label(bold=True)

        left = [self.lbl_filename, self.lbl_ext, self.lbl_enc, self.lbl_size,
                self.lbl_lines, self.lbl_words, self.lbl_chars]
        self._seps = []
        for i, w in enumerate(left):
            layout.addWidget(w)
            layout.addSpacing(10)
            if i < len(left) - 1:
                sep = QLabel("\u2502")
                self._seps.append(sep)
                layout.addWidget(sep)
                layout.addSpacing(10)

        layout.addStretch(1)
        layout.addWidget(self.lbl_cursor)

        self.reset()
        self.apply_theme(theme)

    def _make_label(self, bold=False):
        lbl = QLabel("\u2014")
        f = QFont("Consolas", 9)
        f.setBold(bold)
        lbl.setFont(f)
        return lbl

    def apply_theme(self, theme):
        self._theme = theme
        t = THEMES[theme]
        self.setStyleSheet(f"background:{t['status_bg']};")
        for w in (self.lbl_filename, self.lbl_ext, self.lbl_enc, self.lbl_size,
                  self.lbl_lines, self.lbl_words, self.lbl_chars, self.lbl_cursor):
            w.setStyleSheet(f"color:{t['status_fg']}; background:transparent;")
        for s in self._seps:
            s.setStyleSheet(f"color:{t['status_sep']}; background:transparent;")

    def _t(self, key, **kw):
        s = STRINGS[self._lang][key]
        return s.format(**kw) if kw else s

    def set_lang(self, lang):
        self._lang = lang
        if self._file_path:
            self.update_file(self._file_path, self._content, self._enc)
        else:
            self.lbl_cursor.setText(self._t("stat_cursor", ln=1, col=1))

    def update_file(self, path, content, encoding):
        self._file_path = path
        self._content = content
        self._enc = encoding

        name = os.path.basename(path)
        ext = os.path.splitext(name)[1] or self._t("ext_none")

        try:
            size = os.path.getsize(path) if os.path.isfile(path) else len(content.encode("utf-8"))
        except OSError:
            size = len(content.encode("utf-8"))

        if size < 1024:
            size_str = f"{size} B"
        elif size < 1024 * 1024:
            size_str = f"{size / 1024:.1f} KB"
        else:
            size_str = f"{size / (1024 * 1024):.2f} MB"

        lines = content.count("\n") + (1 if content else 0)

        LARGE_FILE = 5 * 1024 * 1024
        if size > LARGE_FILE:
            sample = content[:65536]
            sample_len = len(sample.encode("utf-8"))
            if sample_len > 0:
                words_est = int(len(sample.split()) * size / sample_len)
                chars_est = int(len(sample) * size / sample_len)
            else:
                words_est = chars_est = 0
            words_str = f"~{words_est:,}"
            chars_str = f"~{chars_est:,}"
        else:
            words_str = str(len(content.split()) if content.strip() else 0)
            chars_str = str(len(content))

        self.lbl_filename.setText(name)
        self.lbl_ext.setText(self._t("stat_ext", e=ext))
        self.lbl_enc.setText(encoding.upper())
        self.lbl_size.setText(size_str)
        self.lbl_lines.setText(self._t("stat_lines", n=lines))
        self.lbl_words.setText(self._t("stat_words", n=words_str))
        self.lbl_chars.setText(self._t("stat_chars", n=chars_str))

    def update_cursor(self, line, col, selected):
        txt = self._t("stat_cursor", ln=line, col=col)
        if selected:
            txt += self._t("stat_selected", n=selected)
        self.lbl_cursor.setText(txt)

    def reset(self):
        for lbl in (self.lbl_filename, self.lbl_ext, self.lbl_enc,
                    self.lbl_size, self.lbl_lines, self.lbl_words, self.lbl_chars):
            lbl.setText("\u2014")
        self.lbl_cursor.setText(self._t("stat_cursor", ln=1, col=1))


# ---------------------------------------------------------------------------
# Dialog Ustawien
# ---------------------------------------------------------------------------
class SettingsDialog(QDialog):
    def __init__(self, parent, lang, theme, values):
        super().__init__(parent)
        self.result = None
        self._lang = lang
        self._theme = theme
        self._values = dict(values)
        s = STRINGS[lang]

        self.setWindowTitle(s["settings_title"])
        self.setModal(True)
        self.setFixedSize(480, 420)
        icon = app_icon_path()
        if icon:
            self.setWindowIcon(QIcon(icon))

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 14, 14, 14)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        self._build_tab_editor(s)
        self._build_tab_window(s)
        self._build_tab_startup(s)
        self._build_tab_about(s)

        btn_row = QHBoxLayout()
        btn_row.addStretch(1)
        self.btn_cancel = QPushButton(s["btn_cancel"])
        self.btn_ok = QPushButton(s["btn_ok"])
        self.btn_ok.setDefault(True)
        self.btn_cancel.clicked.connect(self._on_cancel)
        self.btn_ok.clicked.connect(self._on_ok)
        btn_row.addWidget(self.btn_cancel)
        btn_row.addWidget(self.btn_ok)
        root.addLayout(btn_row)

        self._apply_theme_style()

    # -- budowanie zakladek ---------------------------------------------
    def _build_tab_editor(self, s):
        v = self._values
        tab = QWidget()
        self.tabs.addTab(tab, s["stab_editor"])
        lay = QVBoxLayout(tab)

        g_font = QGroupBox(s["sg_font"])
        gl = QGridLayout(g_font)
        gl.addWidget(QLabel(s["s_font_family"]), 0, 0)
        self.cb_font_family = QComboBox()
        self.cb_font_family.addItems(MONO_FONTS)
        if v["font_family"] in MONO_FONTS:
            self.cb_font_family.setCurrentText(v["font_family"])
        gl.addWidget(self.cb_font_family, 0, 1)

        gl.addWidget(QLabel(s["s_font_size"]), 0, 2)
        self.sp_font_size = QSpinBox()
        self.sp_font_size.setRange(8, 32)
        self.sp_font_size.setValue(v["font_size"])
        gl.addWidget(self.sp_font_size, 0, 3)

        gl.addWidget(QLabel(s["s_tab_size"]), 1, 0)
        self.sp_tab_size = QSpinBox()
        self.sp_tab_size.setRange(2, 16)
        self.sp_tab_size.setValue(v["tab_size"])
        gl.addWidget(self.sp_tab_size, 1, 1)

        gl.addWidget(QLabel(s["s_encoding"]), 1, 2)
        self.cb_encoding = QComboBox()
        self.cb_encoding.addItems([n for n, _ in ENCODINGS])
        cur_name = next((n for n, val in ENCODINGS if val == v["encoding"]), "UTF-8")
        self.cb_encoding.setCurrentText(cur_name)
        gl.addWidget(self.cb_encoding, 1, 3)
        lay.addWidget(g_font)

        g_beh = QGroupBox(s["sg_behavior"])
        bl = QGridLayout(g_beh)
        self.chk_wrap = QCheckBox(s["s_word_wrap"])
        self.chk_wrap.setChecked(v["word_wrap"])
        bl.addWidget(self.chk_wrap, 0, 0)
        self.chk_show_lines = QCheckBox(s["s_show_lines"])
        self.chk_show_lines.setChecked(v["show_lines"])
        bl.addWidget(self.chk_show_lines, 0, 1)
        self.chk_highlight = QCheckBox(s["s_highlight"])
        self.chk_highlight.setChecked(v["highlight_line"])
        bl.addWidget(self.chk_highlight, 1, 0)
        lay.addWidget(g_beh)
        lay.addStretch(1)

    def _build_tab_window(self, s):
        v = self._values
        tab = QWidget()
        self.tabs.addTab(tab, s["stab_window"])
        lay = QVBoxLayout(tab)

        g_size = QGroupBox(s["sg_size"])
        gl = QGridLayout(g_size)
        gl.addWidget(QLabel(s["s_win_w"]), 0, 0)
        self.sp_win_w = QSpinBox()
        self.sp_win_w.setRange(400, 3840)
        self.sp_win_w.setValue(v["win_width"])
        gl.addWidget(self.sp_win_w, 0, 1)
        gl.addWidget(QLabel(s["s_win_h"]), 0, 2)
        self.sp_win_h = QSpinBox()
        self.sp_win_h.setRange(300, 2160)
        self.sp_win_h.setValue(v["win_height"])
        gl.addWidget(self.sp_win_h, 0, 3)
        lay.addWidget(g_size)

        g_app = QGroupBox(s["sg_appearance"])
        al = QGridLayout(g_app)
        al.addWidget(QLabel(s["s_lang"]), 0, 0)
        self.cb_lang = QComboBox()
        self.cb_lang.addItems(["\U0001F1EC\U0001F1E7  English", "\U0001F1F5\U0001F1F1  Polski"])
        self.cb_lang.setCurrentIndex(0 if v["lang"] == "en" else 1)
        al.addWidget(self.cb_lang, 0, 1)

        al.addWidget(QLabel(s["s_theme"]), 1, 0)
        self.cb_theme = QComboBox()
        self.cb_theme.addItems([s["s_theme_dark"], s["s_theme_light"]])
        self.cb_theme.setCurrentIndex(0 if v["theme"] == "dark" else 1)
        self.cb_theme.currentIndexChanged.connect(self._on_theme_changed)
        al.addWidget(self.cb_theme, 1, 1)

        al.addWidget(QLabel(s["s_opacity"]), 2, 0)
        self.sl_opacity = QSlider(Qt.Orientation.Horizontal)
        self.sl_opacity.setRange(30, 100)
        self.sl_opacity.setValue(v["opacity"])
        al.addWidget(self.sl_opacity, 2, 1)
        self.lbl_opacity_val = QLabel(f"{v['opacity']} %")
        self.sl_opacity.valueChanged.connect(
            lambda val: self.lbl_opacity_val.setText(f"{val} %"))
        al.addWidget(self.lbl_opacity_val, 2, 2)
        lay.addWidget(g_app)
        lay.addStretch(1)

    def _build_tab_startup(self, s):
        v = self._values
        tab = QWidget()
        self.tabs.addTab(tab, s["stab_startup"])
        lay = QVBoxLayout(tab)

        g_sf = QGroupBox(s["sg_startup"])
        sl = QVBoxLayout(g_sf)
        sl.addWidget(QLabel(s["s_startup_f"]))
        row = QHBoxLayout()
        self.ed_startup = QLineEdit(v["startup_file"])
        row.addWidget(self.ed_startup, 1)
        btn_browse = QPushButton(s["settings_startup_browse"])
        btn_browse.clicked.connect(self._browse_startup)
        row.addWidget(btn_browse)
        btn_clear = QPushButton(s["settings_startup_clear"])
        btn_clear.clicked.connect(lambda: self.ed_startup.setText(""))
        row.addWidget(btn_clear)
        sl.addLayout(row)
        lay.addWidget(g_sf)

        g_beh2 = QGroupBox(s["sg_behavior2"])
        bl = QVBoxLayout(g_beh2)
        self.chk_restore_sz = QCheckBox(s["s_restore_sz"])
        self.chk_restore_sz.setChecked(v["restore_size"])
        bl.addWidget(self.chk_restore_sz)
        self.chk_restore_pos = QCheckBox(s["s_restore_pos"])
        self.chk_restore_pos.setChecked(v["restore_pos"])
        bl.addWidget(self.chk_restore_pos)
        self.chk_remember_enc = QCheckBox(s["s_remember_enc"])
        self.chk_remember_enc.setChecked(v["remember_enc"])
        bl.addWidget(self.chk_remember_enc)
        lay.addWidget(g_beh2)
        lay.addStretch(1)

    def _build_tab_about(self, s):
        tab = QWidget()
        self.tabs.addTab(tab, s["stab_about"])
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(20, 20, 20, 20)

        lbl_title = QLabel(f"View  v{VERSION}")
        f = QFont("Segoe UI", 16)
        f.setBold(True)
        lbl_title.setFont(f)
        lbl_title.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._about_title = lbl_title
        lay.addWidget(lbl_title)

        lbl_tag = QLabel(s["about_tagline"])
        lbl_tag.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._about_tag = lbl_tag
        lay.addWidget(lbl_tag)

        line1 = QFrame()
        line1.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(line1)

        lbl_author = QLabel("Sebastian Januchowski")
        lbl_author.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        fa = QFont("Segoe UI", 10)
        fa.setBold(True)
        lbl_author.setFont(fa)
        lay.addWidget(lbl_author)

        lbl_org = QLabel("polsoft.ITS\u2122 Group")
        lbl_org.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(lbl_org)

        lbl_gh = QLabel('<a href="https://github.com/polsoft-seb07uk">github.com/polsoft-seb07uk</a>')
        lbl_gh.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lbl_gh.setOpenExternalLinks(True)
        lay.addWidget(lbl_gh)

        lbl_mail = QLabel('<a href="mailto:polsoft.its@mail.com">polsoft.its@mail.com</a>')
        lbl_mail.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        lbl_mail.setOpenExternalLinks(True)
        lay.addWidget(lbl_mail)

        line2 = QFrame()
        line2.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(line2)

        lbl_lic = QLabel(s["about_license"])
        lbl_lic.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self._about_lic = lbl_lic
        lay.addWidget(lbl_lic)
        lay.addStretch(1)

    # -- akcje ------------------------------------------------------------
    def _apply_theme_style(self):
        t = THEMES[self._theme]
        self.setStyleSheet(f"""
            QDialog {{ background:{t['dlg_bg']}; }}
            QLabel {{ color:{t['dlg_label']}; font-family:'Segoe UI'; font-size:9pt; }}
            QGroupBox {{ color:{t['dlg_grp_fg']}; border:1px solid {t['dlg_border']};
                         border-radius:4px; margin-top:10px; font-weight:bold;
                         font-family:'Segoe UI'; font-size:9pt; padding-top: 6px;}}
            QGroupBox::title {{ subcontrol-origin: margin; left:10px; padding:0 4px; }}
            QLineEdit, QSpinBox, QComboBox {{ background:{t['dlg_input_bg']};
                         color:{t['dlg_input_fg']}; border:1px solid {t['dlg_border']};
                         border-radius:3px; padding:3px 5px; }}
            QCheckBox {{ color:{t['dlg_label']}; font-family:'Segoe UI'; font-size:9pt; }}
            QPushButton {{ background:{t['dlg_btn_bg']}; color:{t['dlg_btn_fg']};
                         border:1px solid {t['dlg_border']}; border-radius:3px;
                         padding:6px 16px; font-family:'Segoe UI'; font-size:9pt; }}
            QPushButton:hover {{ background:{t['dlg_btn_hbg']}; }}
            QTabWidget::pane {{ border:1px solid {t['dlg_border']}; }}
            QTabBar::tab {{ background:{t['dlg_bg']}; color:{t['dlg_tab_fg']};
                         padding:7px 16px; font-family:'Segoe UI'; font-size:9pt; }}
            QTabBar::tab:selected {{ color:{t['dlg_label']}; border-bottom:2px solid {t['dlg_tab_sel']}; }}
        """)
        self.btn_ok.setStyleSheet(
            f"background:{t['dlg_btn_ok_bg']}; color:#ffffff; border-radius:3px;"
            f"padding:6px 20px; font-weight:bold; font-family:'Segoe UI'; font-size:9pt;")
        if hasattr(self, "_about_title"):
            self._about_title.setStyleSheet(f"color:{t['accent']};")

    def _on_theme_changed(self):
        s = STRINGS[self._lang]
        self._theme = "dark" if self.cb_theme.currentText() == s["s_theme_dark"] else "light"
        self._apply_theme_style()

    def _browse_startup(self):
        s = STRINGS[self._lang]
        path, _ = QFileDialog.getOpenFileName(
            self, s["dlg_open_title"], "",
            f"{s['dlg_filter_name']} (*.txt *.log *.md *.markdown *.html *.htm *.csv *.ini *.cfg);;"
            f"{s['dlg_filter_all']} (*.*)")
        if path:
            self.ed_startup.setText(path)

    def _on_ok(self):
        s = STRINGS[self._lang]
        self.result = {
            "font_family": self.cb_font_family.currentText(),
            "font_size": self.sp_font_size.value(),
            "tab_size": self.sp_tab_size.value(),
            "encoding": dict((n, val) for n, val in ENCODINGS)[self.cb_encoding.currentText()],
            "word_wrap": self.chk_wrap.isChecked(),
            "show_lines": self.chk_show_lines.isChecked(),
            "highlight_line": self.chk_highlight.isChecked(),
            "win_width": self.sp_win_w.value(),
            "win_height": self.sp_win_h.value(),
            "lang": "en" if "English" in self.cb_lang.currentText() else "pl",
            "theme": "dark" if self.cb_theme.currentText() == s["s_theme_dark"] else "light",
            "opacity": self.sl_opacity.value(),
            "startup_file": self.ed_startup.text().strip(),
            "restore_size": self.chk_restore_sz.isChecked(),
            "restore_pos": self.chk_restore_pos.isChecked(),
            "remember_enc": self.chk_remember_enc.isChecked(),
        }
        self.accept()

    def _on_cancel(self):
        self.result = None
        self.reject()


# ---------------------------------------------------------------------------
# Wlasny pasek tytulu (okno jest bezramkowe - Qt.FramelessWindowHint)
# ---------------------------------------------------------------------------
class TitleBar(QWidget):
    def __init__(self, window):
        super().__init__(window)
        self._window = window
        self.setFixedHeight(34)
        self._drag_pos = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 0, 0, 0)
        layout.setSpacing(0)

        self.icon_label = QLabel()
        icon_path = app_icon_path()
        if icon_path:
            pix = QIcon(icon_path).pixmap(16, 16)
            self.icon_label.setPixmap(pix)
        layout.addWidget(self.icon_label)
        layout.addSpacing(8)

        self.title_label = QLabel(f"View v{VERSION}")
        layout.addWidget(self.title_label)
        layout.addStretch(1)

        self.btn_menu = self._make_button("\u2630")
        self.btn_fullscreen = self._make_button("\u26F6")
        self.btn_min = self._make_button("\u2013")
        self.btn_close = self._make_button("\u2715", is_close=True)

        layout.addWidget(self.btn_menu)
        layout.addWidget(self.btn_fullscreen)
        layout.addWidget(self.btn_min)
        layout.addWidget(self.btn_close)

    def _make_button(self, text, is_close=False):
        btn = QPushButton(text)
        btn.setFixedSize(40, 34)
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setProperty("close_btn", is_close)
        return btn

    def set_title(self, text):
        self.title_label.setText(text)

    def apply_theme(self, theme_name):
        t = THEMES[theme_name]
        self.setStyleSheet(f"background:{t['titlebar_bg']};")
        self.title_label.setStyleSheet(
            f"color:{t['titlebar_fg']}; font-family:'Segoe UI'; font-size:9pt; background:transparent;")
        for b in (self.btn_menu, self.btn_fullscreen, self.btn_min):
            b.setStyleSheet(f"""
                QPushButton {{ background:transparent; color:{t['titlebar_fg']}; border:none; font-size:11pt; }}
                QPushButton:hover {{ background:{t['titlebar_btn_hover']}; }}
            """)
        self.btn_close.setStyleSheet(f"""
            QPushButton {{ background:transparent; color:{t['titlebar_fg']}; border:none; font-size:11pt; }}
            QPushButton:hover {{ background:{t['titlebar_close_hover']}; color:#ffffff; }}
        """)

    # -- przeciaganie okna poprzez pasek tytulu --------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self._window.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self._window.move(event.globalPosition().toPoint() - self._drag_pos)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._window.toggle_fullscreen()
        super().mouseDoubleClickEvent(event)


# ---------------------------------------------------------------------------
# Kontener edytora - trzyma znak wodny (watermark) wysrodkowany na
# powierzchni edytora, widoczny tylko, gdy nie wczytano zadnego pliku.
# ---------------------------------------------------------------------------
class EditorArea(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.watermark_label = None

    def set_watermark(self, label):
        self.watermark_label = label
        self._reposition_watermark()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reposition_watermark()

    def showEvent(self, event):
        super().showEvent(event)
        self._reposition_watermark()

    def _reposition_watermark(self):
        if self.watermark_label and self.watermark_label.isVisible():
            w, h = self.watermark_label.width(), self.watermark_label.height()
            x = (self.width() - w) // 2
            y = (self.height() - h) // 2
            self.watermark_label.move(max(0, x), max(0, y))


# ---------------------------------------------------------------------------
# Glowne okno aplikacji
# ---------------------------------------------------------------------------
class View(QMainWindow):
    RESIZE_MARGIN = 6

    def __init__(self):
        super().__init__()
        self.settings = Settings()

        self._lang = self.settings.value("lang", "en")
        self._theme = self.settings.value("theme", "dark")
        self._font_family = self.settings.value("font_family", "Consolas")
        self._font_size = int(self.settings.value("font_size", 14))
        self._tab_size = int(self.settings.value("tab_size", 4))
        self._show_lines = bool(self.settings.value("show_lines", False))
        self._highlight_line = bool(self.settings.value("highlight_line", False))
        self._default_enc = self.settings.value("default_enc", "utf-8")
        self._last_encoding = self.settings.value("last_encoding", "utf-8")
        self._remember_enc = bool(self.settings.value("remember_enc", False))
        self._word_wrap = bool(self.settings.value("word_wrap", False))

        self._current_file = None
        self._current_encoding = "UTF-8"
        self._raw_content = ""
        self._doc_type = "text"        # "text" | "markdown" | "html"
        self._edit_mode = False
        self._dirty = False            # sa niezapisane zmiany w edytorze
        self._loading_content = False  # True podczas programowego wypelniania
        self._is_fullscreen = False
        self._pre_fs_geometry = None
        self._modal_open = False
        self._alt_dragging = False
        self._alt_drag_offset = QPoint(0, 0)

        self.setWindowFlag(Qt.WindowType.FramelessWindowHint, True)
        self.resize(860, 620)

        icon_path = app_icon_path()
        if icon_path:
            self.setWindowIcon(QIcon(icon_path))

        self._build_ui()
        self._build_watermark()
        self._bind_shortcuts()
        self._apply_style()
        self._restore_geometry()
        self._restore_window_position()

        startup = self.settings.value("startup_file", "")
        if startup and os.path.isfile(startup):
            QTimer.singleShot(80, lambda: self._load_file(startup))

    # ------------------------------------------------------------------
    # Budowa interfejsu
    # ------------------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.title_bar = TitleBar(self)
        self.title_bar.btn_menu.clicked.connect(self._show_main_menu)
        self.title_bar.btn_fullscreen.clicked.connect(self.toggle_fullscreen)
        self.title_bar.btn_min.clicked.connect(self.showMinimized)
        self.title_bar.btn_close.clicked.connect(self.close)
        outer.addWidget(self.title_bar)

        self.editor_area = EditorArea()
        area_layout = QVBoxLayout(self.editor_area)
        area_layout.setContentsMargins(0, 0, 0, 0)
        area_layout.setSpacing(0)

        self.stack = QStackedWidget()
        area_layout.addWidget(self.stack)

        self.text_edit = CodeEditor()
        self.text_edit.setFrameShape(QFrame.Shape.NoFrame)
        self.text_edit.setUndoRedoEnabled(True)
        self.text_edit.textChanged.connect(self._on_modified)
        self.text_edit.cursorPositionChanged.connect(self._on_cursor)
        self.text_edit.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.text_edit.customContextMenuRequested.connect(self._show_context_menu)

        self.preview = QTextBrowser()
        self.preview.setReadOnly(True)
        self.preview.setFrameShape(QFrame.Shape.NoFrame)
        self.preview.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.preview.customContextMenuRequested.connect(self._show_context_menu)
        self.preview.setOpenExternalLinks(True)

        self.stack.addWidget(self.text_edit)   # index 0: edycja / surowy tekst
        self.stack.addWidget(self.preview)     # index 1: podglad markdown/html

        outer.addWidget(self.editor_area, 1)

        self.find_bar = FindBar(self._lang, self.find_next, self.find_prev,
                                 self.close_find, self._on_find_text_changed)
        outer.addWidget(self.find_bar)

        self.status_bar = StatusBar(self._lang, self._theme)
        outer.addWidget(self.status_bar)

        # przeciaganie okna Alt+LPM na calej powierzchni
        for w in (central, self.editor_area, self.text_edit, self.text_edit.viewport(),
                  self.preview, self.preview.viewport(), self.status_bar):
            w.installEventFilter(self)

    def _build_watermark(self):
        self._watermark_pixmap = None
        wm_path = watermark_path()
        self.watermark_label = QLabel(self.editor_area)
        self.watermark_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        if wm_path:
            pix = QPixmap(wm_path)
            if not pix.isNull():
                self._watermark_pixmap = pix
                self.watermark_label.setPixmap(pix)
                self.watermark_label.resize(pix.size())
        self.editor_area.set_watermark(self.watermark_label)
        self._update_watermark_visibility()
        # Zabezpieczenie: przy pierwszym uruchomieniu geometria editor_area
        # moze nie byc jeszcze ustalona w momencie budowy UI, wiec dodatkowo
        # wymuszamy wysrodkowanie po pelnym ulozeniu layoutu okna.
        QTimer.singleShot(0, self.editor_area._reposition_watermark)

    def _update_watermark_visibility(self):
        if not self.watermark_label or self._watermark_pixmap is None:
            return
        visible = self._current_file is None
        self.watermark_label.setVisible(visible)
        if visible:
            self.editor_area._reposition_watermark()

    # ------------------------------------------------------------------
    # Skroty klawiszowe
    # ------------------------------------------------------------------
    def _bind_shortcuts(self):
        def sc(seq, fn):
            s = QShortcut(QKeySequence(seq), self)
            s.setContext(Qt.ShortcutContext.ApplicationShortcut)
            s.activated.connect(fn)
            return s

        self._shortcuts = [
            sc("Ctrl+Q", self.close),
            sc("Ctrl+O", self.open_file),
            sc("Ctrl+N", self.new_file),
            sc("Esc", self._on_escape),
            sc("Ctrl+R", self.reload_file),
            sc("Ctrl+E", self.toggle_edit_mode),
            sc("Ctrl+S", self.save_file),
            sc("Ctrl+Shift+S", self.save_file_as),
            sc("Alt+Return", self.toggle_fullscreen),
            sc("Alt+Enter", self.toggle_fullscreen),
            sc("Ctrl+F", self.open_find),
            sc("F3", self.find_next),
            sc("Shift+F3", self.find_prev),
        ]

    # ------------------------------------------------------------------
    # Przeciaganie okna Alt + LPM (dziala takze nad widgetami potomnymi
    # dzieki eventFilter zainstalowanym w _build_ui)
    # ------------------------------------------------------------------
    def eventFilter(self, obj, event):
        et = event.type()
        if et == QEvent.Type.MouseButtonPress:
            if (event.button() == Qt.MouseButton.LeftButton
                    and event.modifiers() & Qt.KeyboardModifier.AltModifier
                    and not self._modal_open and not self._is_fullscreen):
                self._alt_dragging = True
                self._alt_drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
                return True
        elif et == QEvent.Type.MouseMove:
            if self._alt_dragging and event.buttons() & Qt.MouseButton.LeftButton:
                self.move(event.globalPosition().toPoint() - self._alt_drag_offset)
                return True
        elif et == QEvent.Type.MouseButtonRelease:
            if self._alt_dragging:
                self._alt_dragging = False
                return True
        return super().eventFilter(obj, event)

    # ------------------------------------------------------------------
    # Style / motyw
    # ------------------------------------------------------------------
    def _apply_style(self):
        t = THEMES[self._theme]
        base = t["bg_edit"] if self._edit_mode else t["bg"]
        border_color = t["edit_border"] if self._edit_mode else base

        central_style = f"background:{t['bg']};"
        self.centralWidget().setStyleSheet(central_style)
        self.editor_area.setStyleSheet(f"background:{base};")

        font = QFont(self._font_family, self._font_size)
        self.text_edit.setFont(font)
        self.preview.setFont(font)

        border_px = 3 if self._edit_mode else 0
        self.text_edit.setStyleSheet(f"""
            QPlainTextEdit {{ background:{base}; color:{t['fg']};
                border:{border_px}px solid {border_color};
                padding:24px 32px; selection-background-color:{t['selection']}; }}
        """)
        self.preview.setStyleSheet(f"""
            QTextBrowser {{ background:{base}; color:{t['fg']}; border:none;
                padding:24px 32px; selection-background-color:{t['selection']}; }}
        """)

        tab_width = self._tab_size * self.text_edit.fontMetrics().horizontalAdvance(" ")
        self.text_edit.setTabStopDistance(tab_width)

        self.text_edit.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if self._word_wrap
            else QPlainTextEdit.LineWrapMode.NoWrap)

        self.text_edit.set_theme(t)
        self.text_edit.set_line_numbers_visible(self._show_lines)
        self.text_edit.set_highlight_current_line(self._highlight_line)

        self.title_bar.apply_theme(self._theme)
        self.status_bar.apply_theme(self._theme)
        self.find_bar.apply_theme(self._theme)

        try:
            self.setWindowOpacity(int(self.settings.value("opacity", 100)) / 100.0)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Pelny ekran
    # ------------------------------------------------------------------
    def toggle_fullscreen(self):
        if not self._is_fullscreen:
            self._pre_fs_geometry = self.geometry()
            self.title_bar.hide()
            self.showFullScreen()
            self._is_fullscreen = True
        else:
            self.title_bar.show()
            self.showNormal()
            if self._pre_fs_geometry:
                self.setGeometry(self._pre_fs_geometry)
            self._is_fullscreen = False

    # ------------------------------------------------------------------
    # Zamykanie / geometria
    # ------------------------------------------------------------------
    def closeEvent(self, event):
        if not self._confirm_discard_changes():
            event.ignore()
            return
        if self.settings.value("restore_size", True) and not self._is_fullscreen:
            self.settings.setValue("win_width", self.width())
            self.settings.setValue("win_height", self.height())
        if self.settings.value("restore_pos", False) and not self._is_fullscreen:
            self.settings.setValue("win_x", self.x())
            self.settings.setValue("win_y", self.y())
        event.accept()

    def _restore_geometry(self):
        if self.settings.value("restore_size", True):
            w = int(self.settings.value("win_width", 860))
            h = int(self.settings.value("win_height", 620))
            self.resize(w, h)

    def _restore_window_position(self):
        if self.settings.value("restore_pos", False):
            x = self.settings.value("win_x", None)
            y = self.settings.value("win_y", None)
            if x is not None and y is not None:
                screen = QGuiApplication.primaryScreen().geometry()
                rx = max(0, min(int(x), screen.width() - 100))
                ry = max(0, min(int(y), screen.height() - 100))
                self.move(rx, ry)
        opacity = int(self.settings.value("opacity", 100))
        try:
            self.setWindowOpacity(opacity / 100.0)
        except Exception:
            pass

    def _on_escape(self):
        if self.find_bar.isVisible():
            self.close_find()
        else:
            self.close()

    # ------------------------------------------------------------------
    # Kursor / status / tytul
    # ------------------------------------------------------------------
    def _active_editor(self):
        return self.stack.currentWidget()

    def _on_cursor(self):
        cur = self.text_edit.textCursor()
        line = cur.blockNumber() + 1
        col = cur.columnNumber() + 1
        selected = len(cur.selectedText()) if cur.hasSelection() else 0
        self.status_bar.update_cursor(line, col, selected)
        self.text_edit._refresh_extra_selections()

    def _on_modified(self):
        if self._edit_mode and not self._loading_content:
            self._dirty = True
            self._update_title_dirty_marker()

    def _update_title_dirty_marker(self):
        base_title = os.path.basename(self._current_file) if self._current_file else "View"
        prefix = "\u25CF " if self._dirty else ("\u270F " if self._edit_mode else "")
        self.title_bar.set_title(prefix + base_title)
        self.setWindowTitle(prefix + base_title)

    def _select_all(self):
        self._active_editor().selectAll()

    # ------------------------------------------------------------------
    # Wyszukiwanie
    # ------------------------------------------------------------------
    def open_find(self):
        self.find_bar.set_lang(self._lang)
        self.find_bar.apply_theme(self._theme)
        self.find_bar.show_bar()

    def close_find(self):
        self.find_bar.hide_bar()
        cur = self._active_editor().textCursor()
        cur.clearSelection()
        self._active_editor().setTextCursor(cur)
        self._active_editor().setFocus()

    def _on_find_text_changed(self, text):
        if not text:
            self.find_bar.set_info("")
            return
        editor = self._active_editor()
        cur = editor.textCursor()
        cur.movePosition(QTextCursor.MoveOperation.Start)
        editor.setTextCursor(cur)
        found = editor.find(text)
        if not found:
            self.find_bar.set_info(STRINGS[self._lang]["find_not_found"], found=False)
        else:
            self.find_bar.set_info("")

    def find_next(self):
        text = self.find_bar.text()
        if not text:
            return
        editor = self._active_editor()
        found = editor.find(text)
        if not found:
            cur = editor.textCursor()
            cur.movePosition(QTextCursor.MoveOperation.Start)
            editor.setTextCursor(cur)
            found = editor.find(text)
        self.find_bar.set_info("" if found else STRINGS[self._lang]["find_not_found"], found=found)

    def find_prev(self):
        text = self.find_bar.text()
        if not text:
            return
        editor = self._active_editor()
        found = editor.find(text, QTextDocument.FindFlag.FindBackward)
        if not found:
            cur = editor.textCursor()
            cur.movePosition(QTextCursor.MoveOperation.End)
            editor.setTextCursor(cur)
            found = editor.find(text, QTextDocument.FindFlag.FindBackward)
        self.find_bar.set_info("" if found else STRINGS[self._lang]["find_not_found"], found=found)

    # ------------------------------------------------------------------
    # Menu glowne (przycisk hamburgera) / menu kontekstowe (PPM)
    # ------------------------------------------------------------------
    def _build_menu(self):
        s = STRINGS[self._lang]
        t = THEMES[self._theme]
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background:{t['menu_bg']}; color:{t['menu_fg']};
                     border:1px solid {t['menu_border']}; padding:4px; }}
            QMenu::item {{ padding:6px 24px 6px 12px; }}
            QMenu::item:selected {{ background:{t['menu_sel_bg']}; color:{t['menu_sel_fg']}; }}
            QMenu::separator {{ height:1px; background:{t['menu_border']}; margin:4px 6px; }}
        """)

        menu.addAction(s["menu_new"] + "\tCtrl+N", self.new_file)
        menu.addAction(s["menu_open"] + "\tCtrl+O", self.open_file)
        act_reload = menu.addAction(s["menu_reload"] + "\tCtrl+R", self.reload_file)
        act_reload.setEnabled(bool(self._current_file))
        menu.addSeparator()

        act_edit = menu.addAction(s["menu_edit"] + "\tCtrl+E", self.toggle_edit_mode)
        act_edit.setCheckable(True)
        act_edit.setChecked(self._edit_mode)

        act_save = menu.addAction(s["menu_save"] + "\tCtrl+S", self.save_file)
        act_save.setEnabled(self._edit_mode)
        act_save_as = menu.addAction(s["menu_save_as"] + "\tCtrl+Shift+S", self.save_file_as)
        act_save_as.setEnabled(self._edit_mode)
        menu.addSeparator()

        has_selection = self._active_editor().textCursor().hasSelection()
        act_copy = menu.addAction(s["menu_copy"] + "\tCtrl+C", self._copy_selection)
        act_copy.setEnabled(has_selection)
        menu.addAction(s["menu_selall"] + "\tCtrl+A", self._select_all)
        menu.addSeparator()

        act_wrap = menu.addAction(s["menu_wrap"], self.toggle_wrap)
        act_wrap.setCheckable(True)
        act_wrap.setChecked(self._word_wrap)

        act_fs = menu.addAction(s["menu_fullscreen"] + "\tAlt+Enter", self.toggle_fullscreen)
        act_fs.setCheckable(True)
        act_fs.setChecked(self._is_fullscreen)

        menu.addAction(s["menu_find"] + "\tCtrl+F", self.open_find)
        menu.addSeparator()
        menu.addAction(s["menu_settings"], self.open_settings)
        menu.addSeparator()
        menu.addAction(s["menu_close"] + "\tEsc", self.close)
        return menu

    def _show_main_menu(self):
        menu = self._build_menu()
        pos = self.title_bar.btn_menu.mapToGlobal(
            QPoint(0, self.title_bar.btn_menu.height()))
        menu.exec(pos)

    def _show_context_menu(self, pos):
        menu = self._build_menu()
        widget = self.sender()
        menu.exec(widget.mapToGlobal(pos))

    def _copy_selection(self):
        editor = self._active_editor()
        cur = editor.textCursor()
        if cur.hasSelection():
            QGuiApplication.clipboard().setText(cur.selectedText())

    # ------------------------------------------------------------------
    # Otwieranie / wczytywanie / odswiezanie plikow
    # ------------------------------------------------------------------
    def _confirm_discard_changes(self):
        """Jesli sa niezapisane zmiany, pyta uzytkownika co zrobic.
        Zwraca True, gdy mozna bezpiecznie kontynuowac (zapisano lub
        uzytkownik swiadomie zdecydowal odrzucic zmiany), False gdy
        operacje nalezy przerwac (uzytkownik nacisnal Anuluj albo
        zapis sie nie powiodl)."""
        if not self._dirty:
            return True
        s = STRINGS[self._lang]
        resp = QMessageBox.question(
            self, s["unsaved_title"], s["unsaved_msg"],
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel)
        if resp == QMessageBox.StandardButton.Cancel:
            return False
        if resp == QMessageBox.StandardButton.Yes:
            self.save_file()
            return not self._dirty
        self._dirty = False
        self._update_title_dirty_marker()
        return True

    def new_file(self):
        if not self._confirm_discard_changes():
            return
        self._current_file = None
        self._raw_content = ""
        self._doc_type = "text"
        self._current_encoding = "UTF-8"
        self._dirty = False
        self._edit_mode = True
        self.status_bar.reset()
        self._display_content()
        self._apply_style()
        self._update_title_dirty_marker()
        self._update_watermark_visibility()
        self.text_edit.setFocus()

    def open_file(self):
        if not self._confirm_discard_changes():
            return
        s = STRINGS[self._lang]
        path, _ = QFileDialog.getOpenFileName(
            self, s["dlg_open_title"], "",
            f"{s['dlg_filter_name']} (*.txt *.log *.md *.markdown *.html *.htm *.csv *.ini *.cfg);;"
            f"{s['dlg_filter_all']} (*.*)")
        if path:
            self._load_file(path)

    def reload_file(self):
        if self._current_file and self._confirm_discard_changes():
            self._load_file(self._current_file)

    def _encoding_attempt_order(self):
        """Kolejnosc prob kodowania przy wczytywaniu pliku - respektuje
        ustawienia 'zapamietaj ostatnie kodowanie' oraz 'domyslne kodowanie'."""
        order = []
        if self._remember_enc and self._last_encoding:
            order.append(self._last_encoding)
        elif self._default_enc:
            order.append(self._default_enc)
        for _, enc in ENCODINGS:
            if enc not in order:
                order.append(enc)
        return order

    def _load_file(self, path):
        content = None
        used_enc = None
        last_err = None
        for enc in self._encoding_attempt_order():
            # "utf-8-sig" czyta poprawnie zarowno pliki z BOM (typowe dla
            # Notatnika/Excela na Windows) jak i zwykly UTF-8 bez BOM,
            # w obu przypadkach bez pozostawiania widmowego znaku U+FEFF
            # na poczatku dokumentu.
            codec = "utf-8-sig" if enc == "utf-8" else enc
            try:
                with open(path, "r", encoding=codec) as f:
                    content = f.read()
                used_enc = enc
                break
            except (UnicodeDecodeError, LookupError) as e:
                last_err = e
                continue
            except OSError as e:
                self._show_error(STRINGS[self._lang]["error_open"], str(e))
                return

        if content is None:
            self._show_error(STRINGS[self._lang]["error_read"], str(last_err) if last_err else "")
            return

        self._raw_content = content
        self._doc_type = detect_doc_type(path)
        self._dirty = False
        self._edit_mode = False
        self._current_file = path
        self._current_encoding = used_enc.upper()
        self._last_encoding = used_enc
        self.settings.setValue("last_encoding", used_enc)

        self._display_content()
        self._apply_style()
        self._update_title_dirty_marker()
        self.status_bar.update_file(path, content, used_enc)
        self._on_cursor()
        self._update_watermark_visibility()

    def _display_content(self):
        """Wyswietla tresc: surowy kod w trybie edycji, albo sformatowany
        podglad Markdown/HTML w trybie podgladu (jesli plik jest tego
        typu); zwykly tekst bez zmian w pozostalych przypadkach."""
        self._loading_content = True
        try:
            preview = (not self._edit_mode) and self._doc_type in ("markdown", "html")
            if preview:
                t = THEMES[self._theme]
                try:
                    if self._doc_type == "markdown":
                        doc_html = render_markdown_html(self._raw_content, t,
                                                          self._font_family, self._font_size)
                    else:
                        doc_html = render_html_preview(self._raw_content, t,
                                                         self._font_family, self._font_size)
                    self.preview.setHtml(doc_html)
                except Exception:
                    self.preview.setPlainText(self._raw_content)
                self.stack.setCurrentWidget(self.preview)
            else:
                self.text_edit.setPlainText(self._raw_content)
                self.text_edit.setReadOnly(not self._edit_mode)
                self.stack.setCurrentWidget(self.text_edit)
        finally:
            self._loading_content = False
        self._on_cursor()

    def save_file(self):
        if not self._edit_mode:
            return
        if not self._current_file:
            # nie ma jeszcze pliku (np. edycja rozpoczeta bez wczytanego
            # dokumentu) - zamiast cicho nic nie robic, poprosmy o miejsce
            # zapisu, zeby wpisany tekst nie zostal bezpowrotnie utracony
            self.save_file_as()
            return
        try:
            enc = self._current_encoding.lower()
            content = self.text_edit.toPlainText()
            with open(self._current_file, "w", encoding=enc) as f:
                f.write(content)
            self._raw_content = content
            self._dirty = False
            self._update_title_dirty_marker()
            self.status_bar.update_file(self._current_file, content, enc)
        except Exception as e:
            self._show_error(STRINGS[self._lang]["save_err"], str(e))

    def save_file_as(self):
        if not self._edit_mode:
            return
        s = STRINGS[self._lang]
        path, _ = QFileDialog.getSaveFileName(
            self, s["dlg_save_as_title"], "",
            f"{s['dlg_filter_name']} (*.txt *.log *.md *.markdown *.html *.htm *.csv *.ini *.cfg);;"
            f"{s['dlg_filter_all']} (*.*)")
        if not path:
            return
        self._current_file = path
        self.save_file()
        if not self._dirty:
            self._update_title_dirty_marker()
            self._update_watermark_visibility()

    def _show_error(self, title, message):
        QMessageBox.warning(self, title, message)

    # ------------------------------------------------------------------
    # Tryb edycji / zawijanie
    # ------------------------------------------------------------------
    def toggle_edit_mode(self):
        if self._edit_mode:
            # wyjscie z trybu edycji: zapamietaj biezacy (surowy) tekst,
            # nawet jesli nie zostal jeszcze zapisany na dysk, zeby podglad
            # Markdown/HTML odzwierciedlal ostatnie zmiany
            self._raw_content = self.text_edit.toPlainText()
        else:
            self._raw_content = self.text_edit.toPlainText() if self.stack.currentWidget() is self.text_edit else self._raw_content
        self._edit_mode = not self._edit_mode
        self._display_content()
        self._apply_style()
        self._update_title_dirty_marker()

    def toggle_wrap(self):
        self._word_wrap = not self._word_wrap
        self.text_edit.setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth if self._word_wrap
            else QPlainTextEdit.LineWrapMode.NoWrap)
        self.settings.setValue("word_wrap", self._word_wrap)

    # ------------------------------------------------------------------
    # Jezyk
    # ------------------------------------------------------------------
    def set_language(self, lang):
        self._lang = lang
        self.settings.setValue("lang", lang)
        self.find_bar.set_lang(lang)
        self.status_bar.set_lang(lang)

    # ------------------------------------------------------------------
    # Ustawienia
    # ------------------------------------------------------------------
    def open_settings(self):
        self._modal_open = True
        values = {
            "font_family": self._font_family,
            "font_size": self._font_size,
            "tab_size": self._tab_size,
            "encoding": self._default_enc,
            "word_wrap": self._word_wrap,
            "show_lines": self._show_lines,
            "highlight_line": self._highlight_line,
            "win_width": self.width(),
            "win_height": self.height(),
            "lang": self._lang,
            "theme": self._theme,
            "opacity": int(self.settings.value("opacity", 100)),
            "startup_file": self.settings.value("startup_file", ""),
            "restore_size": self.settings.value("restore_size", True),
            "restore_pos": self.settings.value("restore_pos", False),
            "remember_enc": self._remember_enc,
        }
        dlg = SettingsDialog(self, self._lang, self._theme, values)
        dlg.exec()
        self._modal_open = False
        if dlg.result is None:
            return
        r = dlg.result

        self._font_family = r["font_family"]
        self._font_size = r["font_size"]
        self._tab_size = r["tab_size"]
        self._default_enc = r["encoding"]
        self._show_lines = r["show_lines"]
        self._highlight_line = r["highlight_line"]
        self._remember_enc = r["remember_enc"]
        self._theme = r["theme"]
        self._word_wrap = r["word_wrap"]

        self.settings.setValue("font_family", self._font_family)
        self.settings.setValue("font_size", self._font_size)
        self.settings.setValue("tab_size", self._tab_size)
        self.settings.setValue("default_enc", self._default_enc)
        self.settings.setValue("show_lines", self._show_lines)
        self.settings.setValue("highlight_line", self._highlight_line)
        self.settings.setValue("remember_enc", self._remember_enc)
        self.settings.setValue("theme", self._theme)
        self.settings.setValue("word_wrap", r["word_wrap"])
        self.settings.setValue("startup_file", r["startup_file"])
        self.settings.setValue("win_width", r["win_width"])
        self.settings.setValue("win_height", r["win_height"])
        self.settings.setValue("opacity", r["opacity"])
        self.settings.setValue("restore_size", r["restore_size"])
        self.settings.setValue("restore_pos", r["restore_pos"])

        if not self._is_fullscreen:
            self.resize(r["win_width"], r["win_height"])
        try:
            self.setWindowOpacity(r["opacity"] / 100.0)
        except Exception:
            pass
        self.set_language(r["lang"])
        self._display_content()
        self._apply_style()


# ---------------------------------------------------------------------------
def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_ORG)
    win = View()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
