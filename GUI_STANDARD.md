# Wigglinde 1.2 · Entwicklungsstand

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.5](https://github.com/muelli1975/StereoFine/blob/d6649a873bc6033926d60293cc300134f1c2545e/docs/Gestaltungs-und-Bedienstandard_0.5.md). Die Fassung vom 28. Dezember 2026 legt auch F1-Bedienhilfe, Fenstergrenzen, scrollbare Bereiche und lesbare Auswahlmarkierungen fest. Sie ergänzt die bisherigen projektspezifischen Vorgaben.

## Besonderheiten und Prüffälle

Diagnose und Stapelverarbeitung teilen sich die kompakte Fußleiste. Start und Abbruch bleiben getrennt.

## Wartung

Die lokalen Module [ui_standard.py](src/wigglinde/ui_standard.py), [ui_ctk.py](src/wigglinde/ui_ctk.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
