View v2.0 (PyQt6) - instrukcja

1. Instalacja zaleznosci:
   pip install PyQt6

2. Uruchomienie:
   python View.py

Pliki view.ico i watermark.png powinny znajdowac sie w tym samym
katalogu co View.py (sa opcjonalne - program dziala bez nich,
po prostu bez ikony/znaku wodnego).

Ustawienia sa zapisywane przenosnie w pliku View.settings.json
tworzonym obok View.py (lub w ~/.view, jesli katalog jest tylko
do odczytu).

Skroty klawiszowe:
  Ctrl+N        - nowy plik
  Ctrl+O        - otworz plik
  Ctrl+R        - przeladuj plik
  Ctrl+E        - tryb edycji
  Ctrl+S        - zapisz
  Ctrl+Shift+S  - zapisz jako
  Ctrl+F        - znajdz
  F3 / Shift+F3 - nastepne / poprzednie dopasowanie
  Alt+Enter     - pelny ekran
  Esc           - zamknij pasek wyszukiwania / zamknij program
  Alt + LPM     - przeciaganie okna (dziala tez pasek tytulu)
