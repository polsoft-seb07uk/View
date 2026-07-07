# View

**Lekka przeglądarka i edytor plików tekstowych dla Windows**

![Version](https://img.shields.io/badge/version-2.0-0078d4)
![Platform](https://img.shields.io/badge/platform-Windows-lightgrey)
![License](https://img.shields.io/badge/license-Freeware-brightgreen)
![Language](https://img.shields.io/badge/PL%2FEN-supported-blue)

> Wydane w ramach **polsoft.ITS™ Group**

---

<p align="center">
  <img src="screenshot.png" alt="View v2.0 — ekran startowy" width="800">
</p>

---

## O programie

**View** to szybka, przenośna (portable) przeglądarka i edytor plików tekstowych. Nie wymaga instalacji — wystarczy uruchomić `View.exe`. Program zapamiętuje ustawienia w pliku JSON obok siebie, więc możesz nosić go na pendrive i uruchamiać na dowolnym komputerze bez pozostawiania śladu w systemie.

Aplikacja została w całości przepisana z Tkintera na **PyQt6**, zachowując wszystkie funkcje poprzedniej wersji i dodając bezramkowe okno z własnym paskiem tytułu.

---

## ✨ Funkcje

- 🖼️ **Bezramkowe okno** z własnym paskiem tytułu — przeciąganie <kbd>Alt</kbd>+<kbd>LPM</kbd> w dowolnym miejscu okna
- 🌗 **Motyw ciemny / jasny** inspirowany kolorystyką VS Code
- 🇵🇱🇬🇧 **Pełne wsparcie PL/EN** — przełączanie języka w ustawieniach
- 👁️ **Tryb podglądu i tryb edycji** z zapisem pliku
- 📝 **Podgląd Markdown / HTML** renderowany jako sformatowany tekst (bez trybu edycji)
- 📊 **Pasek statusu**: nazwa pliku, rozszerzenie, kodowanie, rozmiar, liczba linii/słów/znaków, pozycja kursora, zaznaczenie
- 🔍 **Pasek wyszukiwania** (<kbd>Ctrl</kbd>+<kbd>F</kbd>, <kbd>F3</kbd>, <kbd>Shift</kbd>+<kbd>F3</kbd>, <kbd>Enter</kbd>/<kbd>Shift</kbd>+<kbd>Enter</kbd>, <kbd>Esc</kbd>)
- 🖥️ **Pełny ekran** (<kbd>Alt</kbd>+<kbd>Enter</kbd>)
- 🔢 **Numerowanie linii** i podświetlanie aktywnej linii (opcjonalne)
- ⚙️ **Dialog ustawień** z zakładkami: Edytor / Okno / Uruchamianie / O programie
- 🚀 **Plik startowy** otwierany automatycznie przy uruchomieniu
- 💾 **Zapamiętywanie** rozmiaru i pozycji okna oraz ostatniego kodowania
- 📦 **W pełni przenośne** — ustawienia trzymane w pliku JSON obok programu, brak wpisów w rejestrze

---

## 📥 Pobieranie i uruchomienie

1. Pobierz `View.exe` (nie wymaga instalatora).
2. Umieść go w dowolnym folderze — najlepiej osobnym, bo obok pojawi się plik ustawień.
3. Uruchom dwuklikiem. Gotowe.

Brak wymaganych zależności — wszystko jest wbudowane w plik `.exe`.

---

## ⌨️ Skróty klawiszowe

| Skrót | Akcja |
|---|---|
| <kbd>Ctrl</kbd>+<kbd>N</kbd> | Nowy plik |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | Otwórz plik |
| <kbd>Ctrl</kbd>+<kbd>R</kbd> | Wczytaj ponownie |
| <kbd>Ctrl</kbd>+<kbd>E</kbd> | Przełącz tryb edycji |
| <kbd>Ctrl</kbd>+<kbd>S</kbd> | Zapisz |
| <kbd>Ctrl</kbd>+<kbd>Shift</kbd>+<kbd>S</kbd> | Zapisz jako... |
| <kbd>Ctrl</kbd>+<kbd>F</kbd> | Znajdź |
| <kbd>F3</kbd> / <kbd>Shift</kbd>+<kbd>F3</kbd> | Następny / poprzedni wynik wyszukiwania |
| <kbd>Ctrl</kbd>+<kbd>A</kbd> | Zaznacz wszystko |
| <kbd>Alt</kbd>+<kbd>Enter</kbd> | Pełny ekran |
| <kbd>Alt</kbd>+<kbd>LPM</kbd> | Przeciąganie okna |
| <kbd>Esc</kbd> | Zamknij pasek wyszukiwania / zamknij program |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | Zamknij program |

---

## 🗂️ Obsługiwane pliki

Domyślnie jako zwykły tekst, z dedykowanym podglądem dla:

| Rozszerzenie | Podgląd |
|---|---|
| `.md`, `.markdown`, `.mkd`, `.mdown` | Markdown → sformatowany tekst |
| `.html`, `.htm`, `.xhtml` | HTML → sformatowany tekst |
| `.txt`, `.log`, `.csv`, `.ini`, `.cfg` i inne | Zwykły tekst |

Obsługiwane kodowania: **UTF-8**, **CP1250**, **CP1252**, **Latin-2**.

---

## ⚙️ Ustawienia

Dostępne z poziomu menu (⚙ Ustawienia) w czterech zakładkach:

- **Edytor** — czcionka, rozmiar, szerokość tabulacji, zawijanie wierszy, numery linii, podświetlanie linii, domyślne kodowanie
- **Okno** — rozmiar startowy, przezroczystość, motyw, język
- **Uruchamianie** — plik otwierany automatycznie przy starcie, zapamiętywanie rozmiaru/pozycji okna
- **O programie** — informacje o wersji i autorze

Wszystkie ustawienia zapisywane są w przenośnym pliku JSON obok `View.exe` — usunięcie tego pliku przywraca ustawienia domyślne.

---

## 📄 Licencja

**Freeware** — program jest bezpłatny do użytku prywatnego i firmowego.

---

## 👤 Autor

**Sebastian Januchowski**
polsoft.ITS™ Group

---

<sub>View v2.0 · Zbudowano w PyQt6</sub>
