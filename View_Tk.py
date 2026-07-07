#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
View - lekka przeglądarka / edytor plików tekstowych
Autor: Sebastian Januchowski / polsoft.ITS(TM) Group

Napisana w Tkinterze (biblioteka standardowa Pythona) celowo zamiast Qt,
aby skompilowany plik .exe (PyInstaller --onefile) zajmował minimum
miejsca na dysku, przy zachowaniu wszystkich funkcji z wersji Qt:

  * bezramkowe okno, przeciąganie Alt+LPM
  * motyw ciemny / jasny
  * pełne PL/EN
  * tryb podglądu i tryb edycji + zapis pliku
  * pasek statusu (nazwa, rozszerzenie, kodowanie, rozmiar, liczba
    linii/słów/znaków, pozycja kursora, zaznaczenie)
  * pasek wyszukiwania (Ctrl+F, F3, Shift+F3, Enter/Shift+Enter)
  * auto-ukrywający się scrollbar
  * pełny ekran (Alt+Enter)
  * numerowanie linii i podświetlanie aktywnej linii (opcjonalne)
  * dialog Ustawień: Edytor / Okno / Uruchamianie / O programie
  * plik startowy otwierany automatycznie
  * zapamiętywanie rozmiaru / pozycji okna / ostatniego kodowania
  * przenośne (portable) ustawienia w pliku JSON obok programu
"""

import sys
import os
import re
import json
import ctypes
import platform
import webbrowser
from html.parser import HTMLParser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

VERSION = "2.0"
APP_ORG = "polsoft.ITS Group"
APP_NAME = "View"

IS_WINDOWS = platform.system() == "Windows"


# ---------------------------------------------------------------------------
# Resource / portable-path helpers
# ---------------------------------------------------------------------------
def resource_path(filename):
    """Zwraca ścieżkę do zasobu dołączonego do programu - działa zarówno
    z kodu źródłowego jak i po spakowaniu PyInstallerem (--onefile)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, filename)


def executable_dir():
    """Katalog, w którym leży plik .exe (lub skrypt .py) - używany do
    przechowywania przenośnego pliku ustawień obok programu."""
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
        "menu_border": "#454545", "menu_check": "#75beff",
        "dlg_bg": "#1e1e1e", "dlg_panel": "#252526", "dlg_border": "#3c3c3c",
        "dlg_tab_sel": "#0078d4", "dlg_tab_fg": "#969696", "dlg_label": "#cccccc",
        "dlg_input_bg": "#3c3c3c", "dlg_input_fg": "#d4d4d4",
        "dlg_grp_fg": "#0078d4", "dlg_btn_bg": "#3c3c3c", "dlg_btn_fg": "#cccccc",
        "dlg_btn_hbg": "#505050", "dlg_btn_ok_bg": "#0078d4", "dlg_sep": "#3c3c3c",
        "edit_border": "#007acc", "gutter_bg": "#1e1e1e", "gutter_fg": "#5a5a5a",
        "cur_line": "#2a2d2e", "err_fg": "#e87070",
    },
    "light": {
        "bg": "#ffffff", "bg_edit": "#fffffe", "fg": "#1e1e1e",
        "selection": "#add6ff", "border": "#d4d4d4",
        "accent": "#005fb8", "accent2": "#1a85ff",
        "sb_track": "#f3f3f3", "sb_handle": "#c1c1c1",
        "status_bg": "#005fb8", "status_fg": "#ffffff", "status_sep": "#1a85ff",
        "menu_bg": "#f3f3f3", "menu_fg": "#333333",
        "menu_sel_bg": "#005fb8", "menu_sel_fg": "#ffffff",
        "menu_border": "#d4d4d4", "menu_check": "#005fb8",
        "dlg_bg": "#f3f3f3", "dlg_panel": "#ffffff", "dlg_border": "#d4d4d4",
        "dlg_tab_sel": "#005fb8", "dlg_tab_fg": "#6f6f6f", "dlg_label": "#333333",
        "dlg_input_bg": "#ffffff", "dlg_input_fg": "#1e1e1e",
        "dlg_grp_fg": "#005fb8", "dlg_btn_bg": "#e8e8e8", "dlg_btn_fg": "#333333",
        "dlg_btn_hbg": "#d4d4d4", "dlg_btn_ok_bg": "#005fb8", "dlg_sep": "#d4d4d4",
        "edit_border": "#005fb8", "gutter_bg": "#f3f3f3", "gutter_fg": "#9a9a9a",
        "cur_line": "#e8f0fe", "err_fg": "#c0392b",
    },
}

MONO_FONTS = ["Consolas", "Courier New", "Cascadia Code", "Cascadia Mono",
              "Lucida Console", "DejaVu Sans Mono"]

ENCODINGS = [("UTF-8", "utf-8"), ("CP1250", "cp1250"),
             ("CP1252", "cp1252"), ("Latin-2", "iso-8859-2")]

# Rozszerzenia renderowane jako "podgląd" (sformatowany tekst) zamiast
# surowego kodu, gdy tryb edycji jest wyłączony.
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
# Renderowanie Markdown / HTML na "podgląd" w widgetcie tk.Text
# (bez zewnętrznych zależności - tylko biblioteka standardowa).
# W trybie edycji zawsze pokazywany jest surowy kod źródłowy; w trybie
# podglądu (edycja wyłączona) pliki .md / .html są formatowane.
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


def _configure_markup_tags(widget, theme, family, size):
    """Konfiguruje tagi tk.Text używane przez podgląd Markdown/HTML."""
    t = theme
    widget.tag_configure("h1", font=(family, max(size + 10, 20), "bold"),
                          foreground=t["fg"], spacing1=16, spacing3=8)
    widget.tag_configure("h2", font=(family, max(size + 7, 18), "bold"),
                          foreground=t["fg"], spacing1=14, spacing3=7)
    widget.tag_configure("h3", font=(family, max(size + 4, 16), "bold"),
                          foreground=t["fg"], spacing1=12, spacing3=6)
    widget.tag_configure("h4", font=(family, max(size + 2, 15), "bold"),
                          foreground=t["fg"], spacing1=10, spacing3=5)
    widget.tag_configure("h5", font=(family, size, "bold"),
                          foreground=t["fg"], spacing1=8, spacing3=4)
    widget.tag_configure("h6", font=(family, size, "bold"),
                          foreground=t["gutter_fg"], spacing1=8, spacing3=4)
    widget.tag_configure("bold", font=(family, size, "bold"))
    widget.tag_configure("italic", font=(family, size, "italic"))
    widget.tag_configure("bolditalic", font=(family, size, "bold italic"))
    widget.tag_configure("underline", underline=True)
    widget.tag_configure("strike", overstrike=True)
    widget.tag_configure("code_inline", font=("Consolas", size),
                          background=t["dlg_input_bg"], foreground=t["accent"])
    widget.tag_configure("code_block", font=("Consolas", size),
                          background=t["dlg_input_bg"], foreground=t["fg"],
                          lmargin1=20, lmargin2=20, rmargin=20,
                          spacing1=6, spacing3=6)
    widget.tag_configure("link", foreground=t["accent"], underline=True)
    widget.tag_configure("blockquote", lmargin1=26, lmargin2=26, rmargin=10,
                          foreground=t["dlg_tab_fg"], font=(family, size, "italic"))
    widget.tag_configure("hr", foreground=t["border"])
    widget.tag_configure("list_item", lmargin1=24, lmargin2=40)
    widget.tag_configure("normal", font=(family, size))


def _make_link_opener(url):
    def _handler(_event=None, u=url):
        try:
            webbrowser.open(u)
        except Exception:
            pass
    return _handler


def _bind_link_tag(widget, tagname, url, theme):
    widget.tag_configure(tagname, foreground=theme["accent"], underline=True)
    widget.tag_bind(tagname, "<Button-1>", _make_link_opener(url))
    widget.tag_bind(tagname, "<Enter>", lambda e: widget.configure(cursor="hand2"))
    widget.tag_bind(tagname, "<Leave>", lambda e: widget.configure(cursor=""))


def render_markdown(widget, source, theme, family, size):
    """Renderuje tekst Markdown do widgetu tk.Text jako sformatowany podgląd."""
    _configure_markup_tags(widget, theme, family, size)
    lines = source.splitlines()
    link_counter = [0]

    def insert_inline(text, extra_tags=()):
        pos = 0
        for m in _INLINE_RE.finditer(text):
            if m.start() > pos:
                widget.insert("end", text[pos:m.start()], extra_tags)
            g = m.groupdict()
            if g.get("code"):
                widget.insert("end", g["code"][1:-1], extra_tags + ("code_inline",))
            elif g.get("img"):
                mm = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', g["img"])
                alt, src = mm.groups() if mm else ("obraz", "")
                tagname = f"link_{id(widget)}_{link_counter[0]}"
                link_counter[0] += 1
                _bind_link_tag(widget, tagname, src, theme)
                widget.insert("end", "\U0001F5BC " + (alt or src),
                               extra_tags + ("link", tagname))
            elif g.get("boldital"):
                widget.insert("end", g["boldital"][3:-3], extra_tags + ("bolditalic",))
            elif g.get("bold"):
                widget.insert("end", g["bold"][2:-2], extra_tags + ("bold",))
            elif g.get("ital"):
                widget.insert("end", g["ital"][1:-1], extra_tags + ("italic",))
            elif g.get("link"):
                mm = re.match(r'\[([^\]]+)\]\(([^)]+)\)', g["link"])
                label, url = mm.groups()
                tagname = f"link_{id(widget)}_{link_counter[0]}"
                link_counter[0] += 1
                _bind_link_tag(widget, tagname, url, theme)
                widget.insert("end", label, extra_tags + ("link", tagname))
            pos = m.end()
        if pos < len(text):
            widget.insert("end", text[pos:], extra_tags)

    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]

        fence_m = _MD_FENCE_RE.match(raw)
        if fence_m:
            code_lines = []
            i += 1
            while i < n and not _MD_FENCE_END_RE.match(lines[i]):
                code_lines.append(lines[i])
                i += 1
            widget.insert("end", "\n".join(code_lines) + "\n", ("code_block",))
            i += 1
            continue

        if _MD_HR_RE.match(raw):
            widget.insert("end", ("\u2500" * 50) + "\n", ("hr",))
            i += 1
            continue

        h_m = _MD_HEADER_RE.match(raw)
        if h_m:
            level = len(h_m.group(1))
            insert_inline(h_m.group(2), (f"h{level}",))
            widget.insert("end", "\n")
            i += 1
            continue

        bq_m = _MD_QUOTE_RE.match(raw)
        if bq_m:
            widget.insert("end", "\u2503 ", ("blockquote",))
            insert_inline(bq_m.group(1), ("blockquote",))
            widget.insert("end", "\n")
            i += 1
            continue

        ul_m = _MD_UL_RE.match(raw)
        ol_m = _MD_OL_RE.match(raw)
        if ul_m:
            widget.insert("end", "  \u2022  ", ("list_item",))
            insert_inline(ul_m.group(2), ("list_item",))
            widget.insert("end", "\n")
            i += 1
            continue
        if ol_m:
            widget.insert("end", f"  {ol_m.group(2)}.  ", ("list_item",))
            insert_inline(ol_m.group(3), ("list_item",))
            widget.insert("end", "\n")
            i += 1
            continue

        if raw.strip() == "":
            widget.insert("end", "\n")
            i += 1
            continue

        insert_inline(raw)
        widget.insert("end", "\n")
        i += 1


class _HTMLToTextParser(HTMLParser):
    """Prosty parser HTML -> sformatowany tekst w tk.Text (bez zależności
    zewnętrznych). Obsługuje najczęstsze znaczniki spotykane w README /
    prostych stronach: nagłówki, pogrubienie, kursywa, listy, linki,
    bloki kodu, cytaty, separatory."""

    _SKIP_TAGS = ("script", "style", "head", "title")
    _INLINE_STYLE_TAGS = {
        "b": "bold", "strong": "bold", "i": "italic", "em": "italic",
        "u": "underline", "s": "strike", "strike": "strike", "del": "strike",
        "code": "code_inline", "blockquote": "blockquote",
    }

    def __init__(self, widget, theme):
        super().__init__(convert_charrefs=True)
        self.widget = widget
        self.theme = theme
        self._skip_depth = 0
        self._tag_stack = []
        self._list_stack = []
        self._link_counter = 0
        self._pending_href = None
        self._pre_depth = 0

    def _style_tags(self):
        tags = []
        for t in self._tag_stack:
            mapped = self._INLINE_STYLE_TAGS.get(t)
            if mapped:
                tags.append(mapped)
        return tuple(tags)

    def _current_header(self):
        for t in reversed(self._tag_stack):
            if t in ("h1", "h2", "h3", "h4", "h5", "h6"):
                return t
        return None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth += 1
            return
        if self._skip_depth:
            return
        a = dict(attrs)
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.widget.insert("end", "\n")
            self._tag_stack.append(tag)
        elif tag == "p" or tag == "div":
            self.widget.insert("end", "\n")
        elif tag == "br":
            self.widget.insert("end", "\n")
        elif tag == "hr":
            self.widget.insert("end", "\n" + ("\u2500" * 50) + "\n", ("hr",))
        elif tag in self._INLINE_STYLE_TAGS:
            self._tag_stack.append(tag)
        elif tag == "pre":
            self._pre_depth += 1
            self.widget.insert("end", "\n")
        elif tag == "a":
            self._pending_href = a.get("href", "")
        elif tag in ("ul", "ol"):
            self._list_stack.append([tag, 0])
        elif tag == "li":
            if self._list_stack:
                kind, count = self._list_stack[-1]
                if kind == "ol":
                    count += 1
                    self._list_stack[-1][1] = count
                    self.widget.insert("end", f"  {count}.  ", ("list_item",))
                else:
                    self.widget.insert("end", "  \u2022  ", ("list_item",))

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in self._SKIP_TAGS:
            self._skip_depth = max(0, self._skip_depth - 1)
            return
        if self._skip_depth:
            return
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            if self._tag_stack and self._tag_stack[-1] == tag:
                self._tag_stack.pop()
            self.widget.insert("end", "\n")
        elif tag == "p" or tag == "div":
            self.widget.insert("end", "\n")
        elif tag in self._INLINE_STYLE_TAGS:
            if self._tag_stack and self._tag_stack[-1] == tag:
                self._tag_stack.pop()
        elif tag == "pre":
            self._pre_depth = max(0, self._pre_depth - 1)
        elif tag == "a":
            self._pending_href = None
        elif tag in ("ul", "ol"):
            if self._list_stack:
                self._list_stack.pop()
            self.widget.insert("end", "\n")
        elif tag == "li":
            self.widget.insert("end", "\n")

    def handle_data(self, data):
        if self._skip_depth:
            return
        if self._pre_depth > 0:
            self.widget.insert("end", data, self._style_tags() + ("code_block",))
            return
        text = re.sub(r'[ \t\r\n]+', ' ', data)
        if text == "":
            return
        tags = self._style_tags()
        header = self._current_header()
        if header:
            tags = (header,) + tuple(t for t in tags if t not in ("bold", "italic"))
        if self._pending_href:
            tagname = f"link_{id(self.widget)}_{self._link_counter}"
            self._link_counter += 1
            _bind_link_tag(self.widget, tagname, self._pending_href, self.theme)
            tags = tags + ("link", tagname)
        self.widget.insert("end", text, tags)


def render_html(widget, source, theme, family, size):
    """Renderuje tekst HTML do widgetu tk.Text jako sformatowany podgląd."""
    _configure_markup_tags(widget, theme, family, size)
    parser = _HTMLToTextParser(widget, theme)
    try:
        parser.feed(source)
        parser.close()
    except Exception:
        # w razie błędnie sformowanego HTML pokaż to, co się udało wyrenderować
        pass


# ---------------------------------------------------------------------------
# Ustawienia (przenośny plik JSON obok programu, z awaryjnym fallbackiem
# do katalogu użytkownika, gdyby katalog programu był tylko-do-odczytu -
# np. uruchomienie z płyty CD lub folderu chronionego).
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
            # sprawdź, czy katalog jest zapisywalny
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
# Pomocnicze: ttk.Style skonfigurowany pod dany motyw (silnik "clam" daje
# pełną kontrolę nad kolorami na Windows, w przeciwieństwie do "vista").
# ---------------------------------------------------------------------------
def build_ttk_style(root, theme_name):
    t = THEMES[theme_name]
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("Dlg.TFrame", background=t["dlg_bg"])
    style.configure("Panel.TFrame", background=t["dlg_panel"])

    style.configure("Dlg.TLabel", background=t["dlg_bg"], foreground=t["dlg_label"],
                     font=("Segoe UI", 9))
    style.configure("Panel.TLabel", background=t["dlg_panel"], foreground=t["dlg_label"],
                     font=("Segoe UI", 9))

    style.configure("Dlg.TLabelframe", background=t["dlg_bg"], foreground=t["dlg_grp_fg"],
                     bordercolor=t["dlg_border"], relief="solid", borderwidth=1)
    style.configure("Dlg.TLabelframe.Label", background=t["dlg_bg"],
                     foreground=t["dlg_grp_fg"], font=("Segoe UI", 9, "bold"))

    style.configure("Dlg.TNotebook", background=t["dlg_bg"], borderwidth=0)
    style.configure("Dlg.TNotebook.Tab", background=t["dlg_bg"], foreground=t["dlg_tab_fg"],
                     padding=(16, 6), font=("Segoe UI", 9))
    style.map("Dlg.TNotebook.Tab",
              foreground=[("selected", t["dlg_label"])],
              background=[("selected", t["dlg_bg"])])

    style.configure("Dlg.TCombobox", fieldbackground=t["dlg_input_bg"],
                     background=t["dlg_input_bg"], foreground=t["dlg_input_fg"],
                     arrowcolor=t["dlg_input_fg"], bordercolor=t["dlg_border"],
                     lightcolor=t["dlg_input_bg"], darkcolor=t["dlg_input_bg"])
    style.map("Dlg.TCombobox",
              fieldbackground=[("readonly", t["dlg_input_bg"])],
              foreground=[("readonly", t["dlg_input_fg"])])
    root.option_add("*TCombobox*Listbox.background", t["dlg_input_bg"])
    root.option_add("*TCombobox*Listbox.foreground", t["dlg_input_fg"])
    root.option_add("*TCombobox*Listbox.selectBackground", t["dlg_tab_sel"])
    root.option_add("*TCombobox*Listbox.selectForeground", "#ffffff")

    style.configure("Dlg.TSpinbox", fieldbackground=t["dlg_input_bg"],
                     background=t["dlg_input_bg"], foreground=t["dlg_input_fg"],
                     arrowcolor=t["dlg_input_fg"], bordercolor=t["dlg_border"])

    style.configure("Dlg.TCheckbutton", background=t["dlg_bg"], foreground=t["dlg_label"],
                     font=("Segoe UI", 9))
    style.map("Dlg.TCheckbutton", background=[("active", t["dlg_bg"])])

    style.configure("Dlg.Horizontal.TScale", background=t["dlg_bg"],
                     troughcolor=t["dlg_input_bg"])

    style.configure("Dlg.TButton", background=t["dlg_btn_bg"], foreground=t["dlg_btn_fg"],
                     bordercolor=t["dlg_border"], relief="flat", padding=(14, 5),
                     font=("Segoe UI", 9))
    style.map("Dlg.TButton", background=[("active", t["dlg_btn_hbg"])])

    style.configure("Ok.TButton", background=t["dlg_btn_ok_bg"], foreground="#ffffff",
                     bordercolor=t["dlg_btn_ok_bg"], relief="flat", padding=(20, 5),
                     font=("Segoe UI", 9, "bold"))
    style.map("Ok.TButton", background=[("active", t["accent2"])])

    style.configure("Hidden.Vertical.TScrollbar", background=t["bg"], troughcolor=t["bg"],
                     bordercolor=t["bg"], arrowcolor=t["bg"], relief="flat")
    style.configure("Visible.Vertical.TScrollbar", background=t["sb_handle"],
                     troughcolor=t["sb_track"], bordercolor=t["sb_track"],
                     arrowcolor=t["sb_track"], relief="flat")
    return style


# ---------------------------------------------------------------------------
# Pasek statusu
# ---------------------------------------------------------------------------
class StatusBar(tk.Frame):
    def __init__(self, master, lang, theme):
        super().__init__(master, height=26)
        self.pack_propagate(False)
        self._lang = lang
        self._theme = theme
        self._file_path = None
        self._content = ""
        self._enc = "UTF-8"

        self.lbl_filename = self._lbl(bold=True)
        self.lbl_ext = self._lbl()
        self.lbl_enc = self._lbl()
        self.lbl_size = self._lbl()
        self.lbl_lines = self._lbl()
        self.lbl_words = self._lbl()
        self.lbl_chars = self._lbl()
        self.lbl_cursor = self._lbl(bold=True)

        left = [self.lbl_filename, self.lbl_ext, self.lbl_enc, self.lbl_size,
                self.lbl_lines, self.lbl_words, self.lbl_chars]
        self._seps = []
        for i, w in enumerate(left):
            w.pack(side="left", padx=(10, 0))
            if i < len(left) - 1:
                sep = tk.Label(self, text="\u2502")
                sep.pack(side="left")
                self._seps.append(sep)
        self.lbl_cursor.pack(side="right", padx=(0, 10))

        self.reset()
        self.apply_theme(theme)

    def _lbl(self, bold=False):
        return tk.Label(self, text="\u2014", font=("Consolas", 9, "bold" if bold else "normal"))

    def apply_theme(self, theme):
        self._theme = theme
        t = THEMES[theme]
        self.configure(bg=t["status_bg"])
        for w in (self.lbl_filename, self.lbl_ext, self.lbl_enc, self.lbl_size,
                  self.lbl_lines, self.lbl_words, self.lbl_chars, self.lbl_cursor):
            w.configure(bg=t["status_bg"], fg=t["status_fg"])
        for s in self._seps:
            s.configure(bg=t["status_bg"], fg=t["status_sep"])

    def _t(self, key, **kw):
        s = STRINGS[self._lang][key]
        return s.format(**kw) if kw else s

    def set_lang(self, lang):
        self._lang = lang
        if self._file_path:
            self.update_file(self._file_path, self._content, self._enc)
        else:
            self.lbl_cursor.configure(text=self._t("stat_cursor", ln=1, col=1))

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

        self.lbl_filename.configure(text=name)
        self.lbl_ext.configure(text=self._t("stat_ext", e=ext))
        self.lbl_enc.configure(text=encoding.upper())
        self.lbl_size.configure(text=size_str)
        self.lbl_lines.configure(text=self._t("stat_lines", n=lines))
        self.lbl_words.configure(text=self._t("stat_words", n=words_str))
        self.lbl_chars.configure(text=self._t("stat_chars", n=chars_str))

    def update_cursor(self, line, col, selected):
        txt = self._t("stat_cursor", ln=line, col=col)
        if selected:
            txt += self._t("stat_selected", n=selected)
        self.lbl_cursor.configure(text=txt)

    def reset(self):
        for lbl in (self.lbl_filename, self.lbl_ext, self.lbl_enc,
                    self.lbl_size, self.lbl_lines, self.lbl_words, self.lbl_chars):
            lbl.configure(text="\u2014")
        self.lbl_cursor.configure(text=self._t("stat_cursor", ln=1, col=1))


# ---------------------------------------------------------------------------
# Pasek wyszukiwania
# ---------------------------------------------------------------------------
class FindBar(tk.Frame):
    def __init__(self, master, lang, on_next, on_prev, on_close, on_text_changed):
        super().__init__(master, height=36)
        self.pack_propagate(False)
        self._lang = lang
        self._on_next = on_next
        self._on_prev = on_prev
        self._on_close = on_close

        self.lbl = tk.Label(self, font=("Segoe UI", 9))
        self.lbl.pack(side="left", padx=(8, 4))

        self.var = tk.StringVar()
        self.var.trace_add("write", lambda *a: on_text_changed(self.var.get()))
        self.entry = tk.Entry(self, textvariable=self.var, relief="flat",
                               font=("Segoe UI", 9))
        self.entry.pack(side="left", fill="x", expand=True, padx=4, ipady=3)
        self.entry.bind("<Return>", self._on_return)
        self.entry.bind("<Shift-Return>", lambda e: self._on_prev())
        self.entry.bind("<Escape>", lambda e: self._on_close())

        self.btn_prev = tk.Button(self, text="\u25B2", width=3, relief="flat",
                                   command=self._on_prev, bd=0)
        self.btn_next = tk.Button(self, text="\u25BC", width=3, relief="flat",
                                   command=self._on_next, bd=0)
        self.lbl_info = tk.Label(self, text="", width=14, font=("Segoe UI", 8), anchor="w")
        self.btn_close = tk.Button(self, text="\u2715", width=3, relief="flat",
                                    command=self._on_close, bd=0)

        self.btn_prev.pack(side="left", padx=1)
        self.btn_next.pack(side="left", padx=1)
        self.lbl_info.pack(side="left", padx=6)
        self.btn_close.pack(side="left", padx=(1, 6))

        self.set_lang(lang)
        self.pack_forget()  # domyślnie ukryty

    def set_lang(self, lang):
        self._lang = lang
        s = STRINGS[lang]
        self.lbl.configure(text=s["find_label"])
        self._placeholder = s["find_placeholder"]

    def _on_return(self, event):
        self._on_next()

    def apply_theme(self, theme):
        t = THEMES[theme]
        self.configure(bg=t["menu_bg"], highlightbackground=t["border"],
                        highlightthickness=1)
        self.lbl.configure(bg=t["menu_bg"], fg=t["menu_fg"])
        self.entry.configure(bg=t["dlg_input_bg"], fg=t["dlg_input_fg"],
                              insertbackground=t["dlg_input_fg"],
                              highlightbackground=t["dlg_border"],
                              highlightcolor=t["accent"], highlightthickness=1)
        for b in (self.btn_prev, self.btn_next, self.btn_close):
            b.configure(bg=t["dlg_btn_bg"], fg=t["menu_fg"],
                        activebackground=t["dlg_btn_hbg"], activeforeground=t["menu_fg"])
        self.lbl_info.configure(bg=t["menu_bg"], fg=t["menu_fg"])

    def set_info(self, text, found=True):
        t = THEMES.get(getattr(self, "_theme", "dark"), THEMES["dark"])
        color = t.get("err_fg", "#e87070") if not found else t["menu_fg"]
        self.lbl_info.configure(text=text, fg=color)

    def show(self):
        self.pack(side="top", fill="x", before=self._status_ref if hasattr(self, "_status_ref") else None)
        self.entry.focus_set()
        self.entry.select_range(0, "end")

    def hide(self):
        self.pack_forget()
        self.set_info("")


# ---------------------------------------------------------------------------
# Numeracja linii (gutter) - opcjonalna, synchronizowana z widgetem Text
# ---------------------------------------------------------------------------
class LineNumbers(tk.Canvas):
    def __init__(self, master, text_widget, **kwargs):
        super().__init__(master, width=44, highlightthickness=0, **kwargs)
        self.text_widget = text_widget

    def redraw(self, theme):
        self.delete("all")
        t = THEMES[theme]
        self.configure(bg=t["gutter_bg"])
        i = self.text_widget.index("@0,0")
        while True:
            dline = self.text_widget.dlineinfo(i)
            if dline is None:
                break
            y = dline[1]
            linenum = str(i).split(".")[0]
            self.create_text(38, y, anchor="ne", text=linenum,
                              fill=t["gutter_fg"], font=("Consolas", 9))
            i = self.text_widget.index(f"{i}+1line")


# ---------------------------------------------------------------------------
# Dialog Ustawień
# ---------------------------------------------------------------------------
class SettingsDialog(tk.Toplevel):
    def __init__(self, master, lang, theme, values):
        """values: dict z kluczami odpowiadającymi bieżącym ustawieniom."""
        super().__init__(master)
        self.result = None
        self._lang = lang
        self._theme = theme
        self._values = dict(values)
        s = STRINGS[lang]

        self.title(s["settings_title"])
        self.resizable(False, False)
        self.transient(master)
        self.grab_set()
        icon = app_icon_path()
        if icon and IS_WINDOWS and icon.endswith(".ico"):
            try:
                self.iconbitmap(icon)
            except Exception:
                pass

        self._style = build_ttk_style(self, theme)

        root = ttk.Frame(self, style="Dlg.TFrame", padding=12)
        root.pack(fill="both", expand=True)

        self.notebook = ttk.Notebook(root, style="Dlg.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        self._build_tab_editor(s)
        self._build_tab_window(s)
        self._build_tab_startup(s)
        self._build_tab_about(s)

        btn_row = ttk.Frame(root, style="Dlg.TFrame")
        btn_row.pack(fill="x", pady=(10, 0))
        btn_cancel = ttk.Button(btn_row, text=s["btn_cancel"], style="Dlg.TButton",
                                 command=self._on_cancel)
        btn_ok = ttk.Button(btn_row, text=s["btn_ok"], style="Ok.TButton",
                             command=self._on_ok)
        btn_ok.pack(side="right")
        btn_cancel.pack(side="right", padx=(0, 8))

        self.configure(bg=THEMES[theme]["dlg_bg"])
        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.update_idletasks()
        self._center_over(master)
        self.wait_window(self)

    # -- pomocnicze budowanie zakładek --------------------------------
    def _group(self, parent, title):
        g = ttk.Labelframe(parent, text=title, style="Dlg.TLabelframe", padding=10)
        return g

    def _build_tab_editor(self, s):
        v = self._values
        tab = ttk.Frame(self.notebook, style="Dlg.TFrame", padding=8)
        self.notebook.add(tab, text=s["stab_editor"])

        g_font = self._group(tab, s["sg_font"])
        g_font.pack(fill="x", pady=(0, 8))

        ttk.Label(g_font, text=s["s_font_family"], style="Dlg.TLabel").grid(row=0, column=0, sticky="w", pady=3)
        self.var_font_family = tk.StringVar(value=v["font_family"])
        cb = ttk.Combobox(g_font, textvariable=self.var_font_family, values=MONO_FONTS,
                           state="readonly", style="Dlg.TCombobox", width=16)
        cb.grid(row=0, column=1, sticky="w", padx=(6, 20))

        ttk.Label(g_font, text=s["s_font_size"], style="Dlg.TLabel").grid(row=0, column=2, sticky="w")
        self.var_font_size = tk.IntVar(value=v["font_size"])
        sp = ttk.Spinbox(g_font, from_=8, to=32, textvariable=self.var_font_size,
                          style="Dlg.TSpinbox", width=6)
        sp.grid(row=0, column=3, sticky="w", padx=6)

        ttk.Label(g_font, text=s["s_tab_size"], style="Dlg.TLabel").grid(row=1, column=0, sticky="w", pady=3)
        self.var_tab_size = tk.IntVar(value=v["tab_size"])
        ttk.Spinbox(g_font, from_=2, to=16, textvariable=self.var_tab_size,
                    style="Dlg.TSpinbox", width=6).grid(row=1, column=1, sticky="w", padx=(6, 20))

        ttk.Label(g_font, text=s["s_encoding"], style="Dlg.TLabel").grid(row=1, column=2, sticky="w")
        self.var_encoding = tk.StringVar(
            value=next((n for n, val in ENCODINGS if val == v["encoding"]), "UTF-8"))
        ttk.Combobox(g_font, textvariable=self.var_encoding,
                     values=[n for n, _ in ENCODINGS], state="readonly",
                     style="Dlg.TCombobox", width=10).grid(row=1, column=3, sticky="w", padx=6)

        g_beh = self._group(tab, s["sg_behavior"])
        g_beh.pack(fill="x")
        self.var_wrap = tk.BooleanVar(value=v["word_wrap"])
        ttk.Checkbutton(g_beh, text=s["s_word_wrap"], variable=self.var_wrap,
                         style="Dlg.TCheckbutton").grid(row=0, column=0, sticky="w", pady=2)
        self.var_show_lines = tk.BooleanVar(value=v["show_lines"])
        ttk.Checkbutton(g_beh, text=s["s_show_lines"], variable=self.var_show_lines,
                         style="Dlg.TCheckbutton").grid(row=0, column=1, sticky="w", padx=20)
        self.var_highlight = tk.BooleanVar(value=v["highlight_line"])
        ttk.Checkbutton(g_beh, text=s["s_highlight"], variable=self.var_highlight,
                         style="Dlg.TCheckbutton").grid(row=1, column=0, sticky="w", pady=2)

    def _build_tab_window(self, s):
        v = self._values
        tab = ttk.Frame(self.notebook, style="Dlg.TFrame", padding=8)
        self.notebook.add(tab, text=s["stab_window"])

        g_size = self._group(tab, s["sg_size"])
        g_size.pack(fill="x", pady=(0, 8))
        ttk.Label(g_size, text=s["s_win_w"], style="Dlg.TLabel").grid(row=0, column=0, sticky="w")
        self.var_win_w = tk.IntVar(value=v["win_width"])
        ttk.Spinbox(g_size, from_=400, to=3840, textvariable=self.var_win_w,
                    style="Dlg.TSpinbox", width=8).grid(row=0, column=1, sticky="w", padx=(6, 20))
        ttk.Label(g_size, text=s["s_win_h"], style="Dlg.TLabel").grid(row=0, column=2, sticky="w")
        self.var_win_h = tk.IntVar(value=v["win_height"])
        ttk.Spinbox(g_size, from_=300, to=2160, textvariable=self.var_win_h,
                    style="Dlg.TSpinbox", width=8).grid(row=0, column=3, sticky="w", padx=6)

        g_app = self._group(tab, s["sg_appearance"])
        g_app.pack(fill="x")
        ttk.Label(g_app, text=s["s_lang"], style="Dlg.TLabel").grid(row=0, column=0, sticky="w", pady=3)
        self.var_lang = tk.StringVar(value="\U0001F1EC\U0001F1E7  English" if v["lang"] == "en" else "\U0001F1F5\U0001F1F1  Polski")
        ttk.Combobox(g_app, textvariable=self.var_lang,
                     values=["\U0001F1EC\U0001F1E7  English", "\U0001F1F5\U0001F1F1  Polski"],
                     state="readonly", style="Dlg.TCombobox", width=14).grid(row=0, column=1, columnspan=2, sticky="w", padx=6)

        ttk.Label(g_app, text=s["s_theme"], style="Dlg.TLabel").grid(row=1, column=0, sticky="w", pady=3)
        self.var_theme = tk.StringVar(value=s["s_theme_dark"] if v["theme"] == "dark" else s["s_theme_light"])
        cb_theme = ttk.Combobox(g_app, textvariable=self.var_theme,
                                 values=[s["s_theme_dark"], s["s_theme_light"]],
                                 state="readonly", style="Dlg.TCombobox", width=16)
        cb_theme.grid(row=1, column=1, columnspan=2, sticky="w", padx=6)
        cb_theme.bind("<<ComboboxSelected>>", lambda e: self._on_theme_changed(s))

        ttk.Label(g_app, text=s["s_opacity"], style="Dlg.TLabel").grid(row=2, column=0, sticky="w", pady=3)
        self.var_opacity = tk.IntVar(value=v["opacity"])
        scale = ttk.Scale(g_app, from_=30, to=100, orient="horizontal",
                           variable=self.var_opacity, style="Dlg.Horizontal.TScale", length=130)
        scale.grid(row=2, column=1, sticky="w", padx=6)
        self.lbl_opacity_val = ttk.Label(g_app, text=f"{v['opacity']} %", style="Dlg.TLabel")
        self.lbl_opacity_val.grid(row=2, column=2, sticky="w")
        self.var_opacity.trace_add(
            "write", lambda *a: self.lbl_opacity_val.configure(text=f"{int(self.var_opacity.get())} %"))

    def _build_tab_startup(self, s):
        v = self._values
        tab = ttk.Frame(self.notebook, style="Dlg.TFrame", padding=8)
        self.notebook.add(tab, text=s["stab_startup"])

        g_sf = self._group(tab, s["sg_startup"])
        g_sf.pack(fill="x", pady=(0, 8))
        ttk.Label(g_sf, text=s["s_startup_f"], style="Dlg.TLabel").pack(anchor="w")
        row = ttk.Frame(g_sf, style="Dlg.TFrame")
        row.pack(fill="x", pady=(4, 0))
        self.var_startup = tk.StringVar(value=v["startup_file"])
        entry = tk.Entry(row, textvariable=self.var_startup,
                          bg=THEMES[self._theme]["dlg_input_bg"],
                          fg=THEMES[self._theme]["dlg_input_fg"],
                          insertbackground=THEMES[self._theme]["dlg_input_fg"],
                          relief="flat")
        entry.pack(side="left", fill="x", expand=True, ipady=3)
        self._startup_entry = entry
        ttk.Button(row, text=s["settings_startup_browse"], style="Dlg.TButton",
                   command=self._browse_startup).pack(side="left", padx=(6, 0))
        ttk.Button(row, text=s["settings_startup_clear"], style="Dlg.TButton",
                   command=lambda: self.var_startup.set("")).pack(side="left", padx=(4, 0))

        g_beh2 = self._group(tab, s["sg_behavior2"])
        g_beh2.pack(fill="x")
        self.var_restore_sz = tk.BooleanVar(value=v["restore_size"])
        ttk.Checkbutton(g_beh2, text=s["s_restore_sz"], variable=self.var_restore_sz,
                         style="Dlg.TCheckbutton").pack(anchor="w", pady=2)
        self.var_restore_pos = tk.BooleanVar(value=v["restore_pos"])
        ttk.Checkbutton(g_beh2, text=s["s_restore_pos"], variable=self.var_restore_pos,
                         style="Dlg.TCheckbutton").pack(anchor="w", pady=2)
        self.var_remember_enc = tk.BooleanVar(value=v["remember_enc"])
        ttk.Checkbutton(g_beh2, text=s["s_remember_enc"], variable=self.var_remember_enc,
                         style="Dlg.TCheckbutton").pack(anchor="w", pady=2)

    def _build_tab_about(self, s):
        tab = ttk.Frame(self.notebook, style="Dlg.TFrame", padding=20)
        self.notebook.add(tab, text=s["stab_about"])
        t = THEMES[self._theme]

        tk.Label(tab, text=f"View  v{VERSION}", font=("Segoe UI", 16, "bold"),
                 bg=t["dlg_bg"], fg=t["accent"]).pack(pady=(4, 2))
        tk.Label(tab, text=s["about_tagline"], font=("Segoe UI", 9),
                 bg=t["dlg_bg"], fg=t["dlg_label"]).pack(pady=(0, 14))
        ttk.Separator(tab, orient="horizontal").pack(fill="x", pady=(0, 14))

        tk.Label(tab, text="Sebastian Januchowski", font=("Segoe UI", 10, "bold"),
                 bg=t["dlg_bg"], fg=t["dlg_label"]).pack()
        tk.Label(tab, text="polsoft.ITS\u2122 Group", font=("Segoe UI", 9),
                 bg=t["dlg_bg"], fg=t["dlg_label"]).pack(pady=(0, 10))

        lbl_gh = tk.Label(tab, text="github.com/polsoft-seb07uk", font=("Segoe UI", 8, "underline"),
                           bg=t["dlg_bg"], fg=t["accent"], cursor="hand2")
        lbl_gh.pack()
        lbl_mail = tk.Label(tab, text="polsoft.its@mail.com", font=("Segoe UI", 8, "underline"),
                             bg=t["dlg_bg"], fg=t["accent"], cursor="hand2")
        lbl_mail.pack(pady=(0, 12))

        ttk.Separator(tab, orient="horizontal").pack(fill="x", pady=(0, 12))
        tk.Label(tab, text=s["about_license"], font=("Segoe UI", 8),
                 bg=t["dlg_bg"], fg=t["dlg_label"]).pack()

    # -- akcje ----------------------------------------------------------
    def _on_theme_changed(self, s):
        theme = "dark" if self.var_theme.get() == s["s_theme_dark"] else "light"
        self._theme = theme
        self._style = build_ttk_style(self, theme)
        self.configure(bg=THEMES[theme]["dlg_bg"])

    def _browse_startup(self):
        s = STRINGS[self._lang]
        path = filedialog.askopenfilename(
            parent=self, title=s["dlg_open_title"],
            filetypes=[(s["dlg_filter_name"], "*.txt *.log *.md *.markdown *.html *.htm *.csv *.ini *.cfg"),
                       (s["dlg_filter_all"], "*.*")])
        if path:
            self.var_startup.set(path)

    def _center_over(self, master):
        self.update_idletasks()
        mx, my = master.winfo_rootx(), master.winfo_rooty()
        mw, mh = master.winfo_width(), master.winfo_height()
        w, h = self.winfo_width(), self.winfo_height()
        x = mx + (mw - w) // 2
        y = my + (mh - h) // 2
        self.geometry(f"+{max(x, 0)}+{max(y, 0)}")

    def _on_ok(self):
        s = STRINGS[self._lang]
        self.result = {
            "font_family": self.var_font_family.get(),
            "font_size": int(self.var_font_size.get()),
            "tab_size": int(self.var_tab_size.get()),
            "encoding": dict((n, val) for n, val in ENCODINGS)[self.var_encoding.get()],
            "word_wrap": bool(self.var_wrap.get()),
            "show_lines": bool(self.var_show_lines.get()),
            "highlight_line": bool(self.var_highlight.get()),
            "win_width": int(self.var_win_w.get()),
            "win_height": int(self.var_win_h.get()),
            "lang": "en" if "English" in self.var_lang.get() else "pl",
            "theme": "dark" if self.var_theme.get() == s["s_theme_dark"] else "light",
            "opacity": int(self.var_opacity.get()),
            "startup_file": self.var_startup.get().strip(),
            "restore_size": bool(self.var_restore_sz.get()),
            "restore_pos": bool(self.var_restore_pos.get()),
            "remember_enc": bool(self.var_remember_enc.get()),
        }
        self.grab_release()
        self.destroy()

    def _on_cancel(self):
        self.result = None
        self.grab_release()
        self.destroy()


# ---------------------------------------------------------------------------
# Główne okno aplikacji
# ---------------------------------------------------------------------------
class View(tk.Tk):
    def __init__(self):
        super().__init__()
        self.settings = Settings()

        self._lang = self.settings.value("lang", "en")
        self._theme = self.settings.value("theme", "dark")
        self._font_family = self.settings.value("font_family", "Consolas")
        self._font_size = int(self.settings.value("font_size", 14))
        self._tab_size = int(self.settings.value("tab_size", 4))
        self._show_lines = self.settings.value("show_lines", False)
        self._highlight_line = self.settings.value("highlight_line", False)
        self._default_enc = self.settings.value("default_enc", "utf-8")
        self._last_encoding = self.settings.value("last_encoding", "utf-8")
        self._remember_enc = self.settings.value("remember_enc", False)

        self._current_file = None
        self._current_encoding = "UTF-8"
        self._raw_content = ""
        self._doc_type = "text"       # "text" | "markdown" | "html"
        self._edit_mode = False
        self._dirty = False           # True <=> sa niezapisane zmiany w edytorze
        self._loading_content = False # True podczas programowego wypelniania text_edit
        self._is_fullscreen = False
        self._pre_fs_geometry = None
        self._dragging = False
        self._drag_offset = (0, 0)
        self._modal_open = False
        self._sb_visible = False
        self._sb_hide_job = None

        self.title(f"View v{VERSION}")
        self.overrideredirect(True)          # okno bez ramki systemowej
        self.geometry("860x620")

        icon = app_icon_path()
        if icon and IS_WINDOWS and icon.endswith(".ico"):
            try:
                self.iconbitmap(icon)
            except Exception:
                pass

        self._style = build_ttk_style(self, self._theme)

        self._build_ui()
        self._build_watermark()
        self._bind_shortcuts()
        self._apply_style()
        self._restore_geometry()
        self._restore_window_position()

        self.after(50, self._fix_taskbar_icon)

        startup = self.settings.value("startup_file", "")
        if startup and os.path.isfile(startup):
            self.after(80, lambda: self._load_file(startup))

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    # Budowa interfejsu
    # ------------------------------------------------------------------
    def _build_ui(self):
        container = tk.Frame(self)
        container.pack(fill="both", expand=True)
        self._container = container

        editor_row = tk.Frame(container)
        editor_row.pack(fill="both", expand=True)

        self.text_edit = tk.Text(editor_row, wrap="none", undo=True, relief="flat",
                                  padx=32, pady=24, borderwidth=0,
                                  font=(self._font_family, self._font_size))
        self.text_edit.configure(state="disabled")

        self.gutter = LineNumbers(editor_row, self.text_edit)

        self.vsb = ttk.Scrollbar(editor_row, orient="vertical",
                                  command=self._on_vsb, style="Hidden.Vertical.TScrollbar")
        self.text_edit.configure(yscrollcommand=self._on_yscroll)

        self.gutter.pack(side="left", fill="y")
        self.gutter.pack_forget()  # domyślnie ukryty (włączany w ustawieniach)
        self.text_edit.pack(side="left", fill="both", expand=True)
        self.vsb.pack(side="right", fill="y")

        self.find_bar = FindBar(container, self._lang, self.find_next, self.find_prev,
                                 self.close_find, self._on_find_text_changed)
        self.find_bar._status_ref = None

        self.status_bar = StatusBar(container, self._lang, self._theme)
        self.status_bar.pack(side="bottom", fill="x")

        # zdarzenia edytora
        self.text_edit.bind("<<Modified>>", self._on_modified)
        self.text_edit.bind("<KeyRelease>", self._on_cursor)
        self.text_edit.bind("<ButtonRelease-1>", self._on_cursor)
        self.text_edit.bind("<<Selection>>", self._on_cursor)
        self.text_edit.bind("<MouseWheel>", self._on_scroll_activity)
        self.text_edit.bind("<Button-4>", self._on_scroll_activity)
        self.text_edit.bind("<Button-5>", self._on_scroll_activity)
        self.text_edit.bind("<Enter>", lambda e: self._show_scrollbar())
        self.text_edit.bind("<Leave>", lambda e: self._schedule_hide_scrollbar())
        self.text_edit.bind("<Configure>", lambda e: self._redraw_gutter())

        # przeciąganie okna Alt+LPM (na całej powierzchni okna)
        for widget in (self, container, editor_row, self.text_edit, self.status_bar):
            widget.bind("<Alt-ButtonPress-1>", self._drag_start)
            widget.bind("<Alt-B1-Motion>", self._drag_move)
            widget.bind("<Alt-ButtonRelease-1>", self._drag_end)

        # menu kontekstowe (PPM)
        self.text_edit.bind("<Button-3>", self._show_context_menu)
        self.status_bar.bind("<Button-3>", self._show_context_menu)

    # ------------------------------------------------------------------
    # Watermark (widoczny na środku ekranu tylko, gdy nie wczytano
    # jeszcze żadnego pliku)
    # ------------------------------------------------------------------
    def _build_watermark(self):
        self._watermark_img = None
        wm_path = watermark_path()
        if not wm_path:
            self.watermark_label = None
            return
        try:
            self._watermark_img = tk.PhotoImage(file=wm_path)
        except Exception:
            self.watermark_label = None
            return

        self.watermark_label = tk.Label(
            self.text_edit, image=self._watermark_img,
            borderwidth=0, highlightthickness=0)
        self.watermark_label.bind("<Alt-ButtonPress-1>", self._drag_start)
        self.watermark_label.bind("<Alt-B1-Motion>", self._drag_move)
        self.watermark_label.bind("<Alt-ButtonRelease-1>", self._drag_end)
        self.watermark_label.bind("<Button-3>", self._show_context_menu)
        self._update_watermark_visibility()

    def _update_watermark_visibility(self):
        if not self.watermark_label:
            return
        if self._current_file is None:
            self.watermark_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self.watermark_label.place_forget()

    # ------------------------------------------------------------------
    # Skróty klawiszowe
    # ------------------------------------------------------------------
    def _bind_shortcuts(self):
        binds = {
            "<Control-q>": lambda e: self._on_close(),
            "<Control-o>": lambda e: self.open_file(),
            "<Control-n>": lambda e: self.new_file(),
            "<Escape>": lambda e: self._on_escape(),
            "<Control-r>": lambda e: self.reload_file(),
            "<Control-e>": lambda e: self.toggle_edit_mode(),
            "<Control-s>": lambda e: self.save_file(),
            "<Control-Shift-S>": lambda e: self.save_file_as(),
            "<Alt-Return>": lambda e: self.toggle_fullscreen(),
            "<Control-f>": lambda e: self.open_find(),
            "<F3>": lambda e: self.find_next(),
            "<Shift-F3>": lambda e: self.find_prev(),
            "<Control-a>": lambda e: self._select_all(),
        }
        for seq, fn in binds.items():
            self.bind_all(seq, fn)

    # ------------------------------------------------------------------
    # Ikona na pasku zadań mimo overrideredirect (tylko Windows)
    # ------------------------------------------------------------------
    def _fix_taskbar_icon(self):
        if not IS_WINDOWS:
            return
        try:
            GWL_EXSTYLE = -20
            WS_EX_APPWINDOW = 0x00040000
            WS_EX_TOOLWINDOW = 0x00000080
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            style = ctypes.windll.user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            style = (style & ~WS_EX_TOOLWINDOW) | WS_EX_APPWINDOW
            ctypes.windll.user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style)
            self.withdraw()
            self.after(10, self.deiconify)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Przeciąganie okna (Alt + LPM)
    # ------------------------------------------------------------------
    def _drag_start(self, event):
        if self._modal_open or self._is_fullscreen:
            return
        self._dragging = True
        self._drag_offset = (event.x_root - self.winfo_x(), event.y_root - self.winfo_y())

    def _drag_move(self, event):
        if not self._dragging:
            return
        x = event.x_root - self._drag_offset[0]
        y = event.y_root - self._drag_offset[1]
        self.geometry(f"+{x}+{y}")

    def _drag_end(self, event):
        self._dragging = False

    # ------------------------------------------------------------------
    # Zamykanie / geometria
    # ------------------------------------------------------------------
    def _on_close(self):
        if not self._confirm_discard_changes():
            return
        if self.settings.value("restore_size", True) and not self._is_fullscreen:
            self.settings.setValue("win_width", self.winfo_width())
            self.settings.setValue("win_height", self.winfo_height())
        if self.settings.value("restore_pos", False) and not self._is_fullscreen:
            self.settings.setValue("win_x", self.winfo_x())
            self.settings.setValue("win_y", self.winfo_y())
        self.destroy()

    def _restore_geometry(self):
        if self.settings.value("restore_size", True):
            w = int(self.settings.value("win_width", 860))
            h = int(self.settings.value("win_height", 620))
            self.geometry(f"{w}x{h}")

    def _restore_window_position(self):
        if self.settings.value("restore_pos", False):
            x = self.settings.value("win_x", None)
            y = self.settings.value("win_y", None)
            if x is not None and y is not None:
                sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
                rx = max(0, min(int(x), sw - 100))
                ry = max(0, min(int(y), sh - 100))
                self.geometry(f"+{rx}+{ry}")
        opacity = int(self.settings.value("opacity", 100))
        try:
            self.attributes("-alpha", opacity / 100.0)
        except Exception:
            pass

    def _on_escape(self):
        if self.find_bar.winfo_ismapped():
            self.close_find()
        else:
            self._on_close()

    # ------------------------------------------------------------------
    # Pełny ekran
    # ------------------------------------------------------------------
    def toggle_fullscreen(self):
        if not self._is_fullscreen:
            self._pre_fs_geometry = self.geometry()
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            self.geometry(f"{sw}x{sh}+0+0")
            self._is_fullscreen = True
        else:
            if self._pre_fs_geometry:
                self.geometry(self._pre_fs_geometry)
            self._is_fullscreen = False

    # ------------------------------------------------------------------
    # Scrollbar auto-hide
    # ------------------------------------------------------------------
    def _on_vsb(self, *args):
        self.text_edit.yview(*args)
        self._redraw_gutter()

    def _on_yscroll(self, *args):
        self.vsb.set(*args)
        self._redraw_gutter()

    def _on_scroll_activity(self, event=None):
        self._show_scrollbar()
        self._schedule_hide_scrollbar()

    def _show_scrollbar(self):
        if not self._sb_visible:
            self._sb_visible = True
            self.vsb.configure(style="Visible.Vertical.TScrollbar")
        if self._sb_hide_job:
            self.after_cancel(self._sb_hide_job)
            self._sb_hide_job = None

    def _schedule_hide_scrollbar(self):
        if self._sb_hide_job:
            self.after_cancel(self._sb_hide_job)
        self._sb_hide_job = self.after(1200, self._hide_scrollbar)

    def _hide_scrollbar(self):
        self._sb_visible = False
        self.vsb.configure(style="Hidden.Vertical.TScrollbar")

    # ------------------------------------------------------------------
    # Numeracja linii / podświetlenie aktywnej linii
    # ------------------------------------------------------------------
    def _redraw_gutter(self):
        if self._show_lines:
            self.gutter.redraw(self._theme)

    def _apply_line_highlight(self):
        self.text_edit.tag_remove("curline", "1.0", "end")
        if self._highlight_line:
            t = THEMES[self._theme]
            self.text_edit.tag_configure("curline", background=t["cur_line"])
            line = self.text_edit.index("insert").split(".")[0]
            self.text_edit.tag_add("curline", f"{line}.0", f"{line}.0+1line")

    # ------------------------------------------------------------------
    # Kursor / status
    # ------------------------------------------------------------------
    def _on_cursor(self, event=None):
        idx = self.text_edit.index("insert")
        line, col = idx.split(".")
        selected = 0
        try:
            sel = self.text_edit.get("sel.first", "sel.last")
            selected = len(sel)
        except tk.TclError:
            selected = 0
        self.status_bar.update_cursor(int(line), int(col) + 1, selected)
        self._apply_line_highlight()
        self._redraw_gutter()

    def _on_modified(self, event=None):
        if self._edit_mode and not self._loading_content:
            self._dirty = True
            self._update_title_dirty_marker()
        self.text_edit.edit_modified(False)
        self._on_cursor()

    def _update_title_dirty_marker(self):
        base_title = os.path.basename(self._current_file) if self._current_file else "View"
        prefix = "\u25CF " if self._dirty else ("\u270F " if self._edit_mode else "")
        self.title(prefix + base_title)

    def _select_all(self):
        self.text_edit.tag_add("sel", "1.0", "end")
        return "break"

    # ------------------------------------------------------------------
    # Wyszukiwanie
    # ------------------------------------------------------------------
    def open_find(self):
        self.find_bar.set_lang(self._lang)
        self.find_bar.apply_theme(self._theme)
        self.find_bar.pack(side="bottom", fill="x", before=self.status_bar)
        self.find_bar.entry.focus_set()
        self.find_bar.entry.select_range(0, "end")

    def close_find(self):
        self.find_bar.hide()
        self.text_edit.tag_remove("found", "1.0", "end")
        self.text_edit.focus_set()

    def _on_find_text_changed(self, text):
        self.text_edit.tag_remove("found", "1.0", "end")
        if not text:
            self.find_bar.set_info("")
            return
        idx = self.text_edit.search(text, "1.0", stopindex="end", nocase=True)
        if not idx:
            self.find_bar.set_info(STRINGS[self._lang]["find_not_found"], found=False)
        else:
            self.find_bar.set_info("")
            self._highlight_match(idx, text)

    def _highlight_match(self, idx, text):
        end = f"{idx}+{len(text)}c"
        self.text_edit.tag_configure("found", background=THEMES[self._theme]["selection"])
        self.text_edit.tag_remove("found", "1.0", "end")
        self.text_edit.tag_add("found", idx, end)
        self.text_edit.see(idx)

    def find_next(self):
        text = self.find_bar.var.get()
        if not text:
            return
        start = self.text_edit.index("insert+1c")
        idx = self.text_edit.search(text, start, stopindex="end", nocase=True)
        if not idx:
            idx = self.text_edit.search(text, "1.0", stopindex="end", nocase=True)
        if idx:
            self.text_edit.mark_set("insert", idx)
            self._highlight_match(idx, text)
            self.find_bar.set_info("")
        else:
            self.find_bar.set_info(STRINGS[self._lang]["find_not_found"], found=False)

    def find_prev(self):
        text = self.find_bar.var.get()
        if not text:
            return
        idx = self.text_edit.search(text, "insert", stopindex="1.0", backwards=True, nocase=True)
        if not idx:
            idx = self.text_edit.search(text, "end", stopindex="1.0", backwards=True, nocase=True)
        if idx:
            self.text_edit.mark_set("insert", idx)
            self._highlight_match(idx, text)
            self.find_bar.set_info("")
        else:
            self.find_bar.set_info(STRINGS[self._lang]["find_not_found"], found=False)

    # ------------------------------------------------------------------
    # Menu kontekstowe
    # ------------------------------------------------------------------
    def _show_context_menu(self, event):
        s = STRINGS[self._lang]
        menu = tk.Menu(self, tearoff=0)
        t = THEMES[self._theme]
        menu.configure(bg=t["menu_bg"], fg=t["menu_fg"],
                       activebackground=t["menu_sel_bg"], activeforeground=t["menu_sel_fg"],
                       bd=0, relief="flat")

        has_selection = bool(self.text_edit.tag_ranges("sel"))

        menu.add_command(label=s["menu_new"] + "\tCtrl+N", command=self.new_file)
        menu.add_command(label=s["menu_open"] + "\tCtrl+O", command=self.open_file)
        menu.add_command(label=s["menu_reload"] + "\tCtrl+R", command=self.reload_file,
                          state="normal" if self._current_file else "disabled")
        menu.add_separator()
        menu.add_checkbutton(label=s["menu_edit"] + "\tCtrl+E", command=self.toggle_edit_mode,
                              onvalue=True, offvalue=False,
                              variable=tk.BooleanVar(value=self._edit_mode))
        menu.add_command(label=s["menu_save"] + "\tCtrl+S", command=self.save_file,
                          state="normal" if self._edit_mode else "disabled")
        menu.add_command(label=s["menu_save_as"] + "\tCtrl+Shift+S", command=self.save_file_as,
                          state="normal" if self._edit_mode else "disabled")
        menu.add_separator()
        menu.add_command(label=s["menu_copy"] + "\tCtrl+C", command=self._copy_selection,
                          state="normal" if has_selection else "disabled")
        menu.add_command(label=s["menu_selall"] + "\tCtrl+A", command=self._select_all)
        menu.add_separator()
        wrap_on = self.text_edit.cget("wrap") == "word"
        menu.add_checkbutton(label=s["menu_wrap"], command=self.toggle_wrap,
                              onvalue=True, offvalue=False,
                              variable=tk.BooleanVar(value=wrap_on))
        menu.add_checkbutton(label=s["menu_fullscreen"] + "\tAlt+Enter", command=self.toggle_fullscreen,
                              onvalue=True, offvalue=False,
                              variable=tk.BooleanVar(value=self._is_fullscreen))
        menu.add_command(label=s["menu_find"] + "\tCtrl+F", command=self.open_find)
        menu.add_separator()
        menu.add_command(label=s["menu_settings"], command=self.open_settings)
        menu.add_separator()
        menu.add_command(label=s["menu_close"] + "\tEsc", command=self._on_close)

        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.grab_release()

    def _copy_selection(self):
        try:
            sel = self.text_edit.get("sel.first", "sel.last")
            self.clipboard_clear()
            self.clipboard_append(sel)
        except tk.TclError:
            pass

    # ------------------------------------------------------------------
    # Otwieranie / wczytywanie / odświeżanie plików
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
        resp = messagebox.askyesnocancel(
            s["unsaved_title"], s["unsaved_msg"], parent=self)
        if resp is None:
            return False
        if resp:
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
        self.text_edit.focus_set()

    def open_file(self):
        if not self._confirm_discard_changes():
            return
        s = STRINGS[self._lang]
        path = filedialog.askopenfilename(
            parent=self, title=s["dlg_open_title"],
            filetypes=[(s["dlg_filter_name"], "*.txt *.log *.md *.markdown *.html *.htm *.csv *.ini *.cfg"),
                       (s["dlg_filter_all"], "*.*")])
        if path:
            self._load_file(path)

    def reload_file(self):
        if self._current_file and self._confirm_discard_changes():
            self._load_file(self._current_file)

    def _encoding_attempt_order(self):
        """Kolejność prób kodowania przy wczytywaniu pliku - respektuje
        ustawienia 'zapamiętaj ostatnie kodowanie' oraz 'domyślne kodowanie'."""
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
            # "utf-8-sig" czyta poprawnie zarówno pliki z BOM (typowe dla
            # Notatnika/Excela na Windows) jak i zwykle UTF-8 bez BOM,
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
        self._display_content()

        self.title(os.path.basename(path))
        self._current_file = path
        self._current_encoding = used_enc.upper()
        self._last_encoding = used_enc
        self.settings.setValue("last_encoding", used_enc)
        self.status_bar.update_file(path, content, used_enc)
        self._redraw_gutter()
        self._on_cursor()
        self._update_watermark_visibility()

    def _display_content(self):
        """Wyświetla treść w text_edit: surowy kod w trybie edycji, albo
        sformatowany podgląd Markdown/HTML w trybie podglądu (jeśli plik
        jest tego typu); zwykły tekst bez zmian w pozostałych przypadkach."""
        self._loading_content = True
        self.text_edit.configure(state="normal")
        self.text_edit.delete("1.0", "end")

        preview = (not self._edit_mode) and self._doc_type in ("markdown", "html")
        if preview:
            try:
                if self._doc_type == "markdown":
                    render_markdown(self.text_edit, self._raw_content, THEMES[self._theme],
                                     self._font_family, self._font_size)
                else:
                    render_html(self.text_edit, self._raw_content, THEMES[self._theme],
                                self._font_family, self._font_size)
            except Exception:
                # w razie problemu z renderowaniem - pokaż surowy tekst
                self.text_edit.delete("1.0", "end")
                self.text_edit.insert("1.0", self._raw_content)
            self.text_edit.configure(wrap="word")
        else:
            self.text_edit.insert("1.0", self._raw_content)
            self.text_edit.configure(
                wrap="word" if self.settings.value("word_wrap", False) else "none")

        if not self._edit_mode:
            self.text_edit.configure(state="disabled")
        self.text_edit.edit_modified(False)
        self._loading_content = False
        self._redraw_gutter()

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
            content = self.text_edit.get("1.0", "end-1c")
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
        path = filedialog.asksaveasfilename(
            parent=self, title=s["dlg_save_as_title"], defaultextension=".txt",
            filetypes=[(s["dlg_filter_name"],
                        "*.txt *.log *.md *.markdown *.html *.htm *.csv *.ini *.cfg"),
                       (s["dlg_filter_all"], "*.*")])
        if not path:
            return
        self._current_file = path
        self.save_file()
        if not self._dirty:
            self._update_title_dirty_marker()
            self._update_watermark_visibility()

    def _show_error(self, title, message):
        messagebox.showwarning(title, message, parent=self)

    # ------------------------------------------------------------------
    # Tryb edycji / zawijanie / styl
    # ------------------------------------------------------------------
    def toggle_edit_mode(self):
        if self._edit_mode:
            # wyjście z trybu edycji: zapamiętaj bieżący (surowy) tekst,
            # nawet jeśli nie został jeszcze zapisany na dysk, żeby podgląd
            # Markdown/HTML odzwierciedlał ostatnie zmiany
            self._raw_content = self.text_edit.get("1.0", "end-1c")
        self._edit_mode = not self._edit_mode
        self._display_content()
        self._apply_style()
        self._update_title_dirty_marker()

    def toggle_wrap(self):
        wrap_on = self.text_edit.cget("wrap") == "word"
        new_wrap = "none" if wrap_on else "word"
        self.text_edit.configure(wrap=new_wrap)
        self.settings.setValue("word_wrap", new_wrap == "word")

    def _apply_style(self):
        t = THEMES[self._theme]
        base = t["bg_edit"] if self._edit_mode else t["bg"]
        border_color = t["edit_border"] if self._edit_mode else base
        self._container.configure(bg=base)
        self.text_edit.configure(
            bg=base, fg=t["fg"], insertbackground=t["fg"],
            selectbackground=t["selection"], selectforeground=t["fg"],
            highlightthickness=3 if self._edit_mode else 0,
            highlightbackground=border_color, highlightcolor=border_color,
            font=(self._font_family, self._font_size))
        tabwidth = self._tab_size * tk_font_char_width(self.text_edit, self._font_family, self._font_size)
        self.text_edit.configure(tabs=(tabwidth,))
        if self.watermark_label:
            self.watermark_label.configure(bg=base)
        self.status_bar.apply_theme(self._theme)
        self.find_bar.apply_theme(self._theme)
        self._style = build_ttk_style(self, self._theme)
        self.vsb.configure(style="Hidden.Vertical.TScrollbar" if not self._sb_visible
                            else "Visible.Vertical.TScrollbar")
        if self._show_lines:
            self.gutter.pack(side="left", fill="y", before=self.text_edit)
        else:
            self.gutter.pack_forget()
        self._redraw_gutter()
        self._apply_line_highlight()

    # ------------------------------------------------------------------
    # Język
    # ------------------------------------------------------------------
    def set_language(self, lang):
        self._lang = lang
        self.settings.setValue("lang", lang)
        self.status_bar.set_lang(lang)
        self.find_bar.set_lang(lang)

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
            "word_wrap": self.text_edit.cget("wrap") == "word",
            "show_lines": self._show_lines,
            "highlight_line": self._highlight_line,
            "win_width": self.winfo_width(),
            "win_height": self.winfo_height(),
            "lang": self._lang,
            "theme": self._theme,
            "opacity": int(self.settings.value("opacity", 100)),
            "startup_file": self.settings.value("startup_file", ""),
            "restore_size": self.settings.value("restore_size", True),
            "restore_pos": self.settings.value("restore_pos", False),
            "remember_enc": self._remember_enc,
        }
        dlg = SettingsDialog(self, self._lang, self._theme, values)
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

        if self._edit_mode or self._doc_type not in ("markdown", "html"):
            self.text_edit.configure(wrap="word" if r["word_wrap"] else "none")
        if not self._is_fullscreen:
            self.geometry(f"{r['win_width']}x{r['win_height']}")
        try:
            self.attributes("-alpha", r["opacity"] / 100.0)
        except Exception:
            pass
        self.set_language(r["lang"])
        self._display_content()
        self._apply_style()


def tk_font_char_width(widget, family, size):
    """Szerokość znaku spacji dla danej czcionki - do wyliczenia szerokości taba."""
    import tkinter.font as tkfont
    f = tkfont.Font(root=widget, family=family, size=size)
    return f.measure(" ")


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    app = View()
    app.mainloop()
