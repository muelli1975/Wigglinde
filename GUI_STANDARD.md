# Wigglinde 1.2 · Entwicklungsstand

[Programmordner, Dokumentation und Prüfablauf](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#programmordner-und-projektstruktur)

Maßgeblich ist der [gemeinsame Gestaltungs- und Bedienstandard 0.18](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md). Er enthält die Regeln für Ausgabeprofile, Abstände, Bedienhilfen, Vorschau und Fensterstart. Die folgenden Nachweise sind versionsgebunden.

## Geltungsbereich und Nachweise

- [Startgeschwindigkeit und Bedienbarkeit](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#startgeschwindigkeit-und-bedienbarkeit) gelten für die Paketprüfung. Für alle geöffneten Menüs gilt [Variante A](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#native-menüs-variante-a). Die Regeln für die getrennte [Eingabe und Ausgabe](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#eingabe-und-ausgabe) und [ExifTool und Bildmetadaten](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#exiftool-und-bildmetadaten) bleiben bestehen. Fassung 0.16 legt die beiden Varianten für [Status und Fortschritt](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#status-und-fortschritt) fest. Fassung 0.15 ergänzt die [Rückmeldung direkt am Auslöser](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#rückmeldung-direkt-am-auslöser). Weiterhin gelten die Regeln für den [sichtbaren Tastaturfokus](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#sichtbarer-tastaturfokus) und die [Sicherheitsabfrage beim Zurücksetzen](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md#sicherheitsabfrage-beim-zurücksetzen). Der Tk-Baustein 0.18 bündelt Menüfarben und Auswahlzeichen.

- Die [lokale Normfassung 0.18](docs/standards/Gestaltungs-und-Bedienstandard_0.18.md) entspricht dem festen Stand in StereoFine (Commit `78209c7eee2a6316dc1345de2f730cd257e7cc18`). Die Git-Dateikennung lautet `7f51aba5e1a486b8cf0d0396dcc9bd83e749d094`. Der Abgleich funktioniert ohne Netzwerk.
- Die Konstante `STANDARD` in [`ui_standard.py`](src/wigglinde/ui_standard.py) nennt die Fassung des gemeinsamen Tk-Bausteins. Für Kopfzeilen und das Anwendungsfenster ist der jeweilige Aufrufer zuständig.
- Der lokale CustomTkinter-Adapter in [`src/wigglinde/ui_ctk.py`](src/wigglinde/ui_ctk.py) setzt die Interaktion für zusammengesetzte Felder um. Die lokale Prüfsumme in `tests/test_ui_standard.py` erfasst seine programmspezifische Fassung.
- Die Windows-Messung 0.5 prüft in der Messfassung zusätzliche interne Zustände. Die reguläre Fassung wird von außen auf Fensterstart, Bedienung und Schließen geprüft. Maßgeblich sind die tatsächlich ausgeführten Fälle mit Archivprüfsumme. Eine bestandene Quellprüfung lässt noch keine Aussage über den Paketstart zu.
- `python tests/test_ui_actions.py` prüft Normkopie, Baustein, Pflichtaktionen und Gegenproben. Bei einer neuen Fassung Referenz, lokale Kopie und Prüfwerte gemeinsam aktualisieren. Vor dem Austausch die unten aufgeführten Besonderheiten am Programm nachprüfen.

## Besonderheiten und Prüffälle

Diagnose und Stapelverarbeitung teilen sich die kompakte Fußleiste. Start und Abbruch bleiben getrennt.

## Zuständigkeiten bei der Bedienung

Die Angaben sind logische Pixel. Die Anwendung verwaltet Eingaben und Rechenaufträge. Der Adapter in `ui_ctk.py` zeichnet Farben und Fokus über `ui_standard.colors`. Die Tastaturbindung `Standard04Keys` behandelt Leertaste, Eingabe und Eingabe am Nummernblock vor der Klassenbindung. Eine gehaltene Taste darf den Auftrag nur einmal auslösen.

| Element in `app.py` | Aktion und Maße | Sperren und Ausnahmen |
| --- | --- | --- |
| Start | `_start`, 150 × 30 | Ohne Eingabe und bei aktiver Verarbeitung gesperrt |
| Abbrechen | `_cancel`, 120 × 30 | Nur im Betrieb aktiv. Ab dem Abbruchsignal gesperrt |
| Gerätewahl | `_menu` mit 270 Pixeln Ausgangsbreite | Einzeilig 30 Pixel hoch, bei langen Namen 48. Platz für Pfeil und Innenabstand einrechnen |
| Diagnose | Eigene Auswertung von Modell, Gerät und Laufzeit | Fehlerstatus und Abbruch der Stapelverarbeitung getrennt prüfen |

Die kompakte Fußleiste hält beide Aktionen auch bei geringer Höhe erreichbar. Der Titel bleibt bei 26 Pixeln. Für beide Sprachen mit langen Gerätebezeichnungen und verringerter Höhe prüfen. Ausgeblendete oder gesperrte Felder müssen bei Tab und Umschalt+Tab übersprungen werden.

## Prüfung der Dialoge und Pakete

Vor dem Einblenden müssen Dialogtasten dieselben Maße anfordern wie im sichtbaren Fenster. Die Tasten der Hauptanwendung verwenden die gemeinsame Tastatursteuerung. Eigenständig geöffnete Dialoge behalten die lokale Steuerung.

Mit `[startup-test] LAUFNUMMER SHA256` lassen sich die ersten sichtbaren Bilder und die sofortige Tab-Reaktion getrennt mit wechselnder Skalierungsreihenfolge am selben regulären ZIP-Archiv prüfen.

Für den Vergleich der Reaktionszeiten und des Speicherbedarfs unter Windows gilt `[response-test] LAUFNUMMER SHA256`. Die Prüfsumme gehört zur ZIP-Datei der regulären Fassung. Die Prüfung vergleicht die beiden Programme auf demselben Desktop.

Die drei nativen Archiv- und Startdateiprüfsummen lassen sich mit `[identity-test] LAUFNUMMER` anhand der Inventare aus demselben nativen Paketlauf belegen. Alle drei Paketaufträge müssen erfolgreich sein.

Beim erneuten Öffnen eines Dialogs darf eine weitere Taste den bereits eingerichteten Stil im selben Tk-Thema nicht neu konfigurieren. Die Maße, die Schriften und die sichtbaren Zustände müssen sich mit denen der ersten Taste decken.

## Wartung

Die lokalen Module [ui_standard.py](src/wigglinde/ui_standard.py), [ui_ctk.py](src/wigglinde/ui_ctk.py) ermöglichen den Offline-Betrieb. [Die gemeinsamen Tests](tests/test_ui_standard.py) prüfen den festgelegten Quellstand und die Interaktion mit Tk. Für die grafischen Tests wird eine aktive Anzeige benötigt.

Änderungen an den gemeinsamen Regeln zuerst in der zentralen Referenz dokumentieren. Bei einer Übernahme die Module mit dem gemeinsamen Stand vergleichen, Prüfsummen abgleichen und die Bedienung am jeweiligen Programm prüfen.

## Abnahme vor einer Veröffentlichung

Abschnitt 9 der Referenz gilt auch für diese Fassung. Am fertigen Paket den ersten sichtbaren Fensteraufbau und wiederholt geöffnete Dialoge prüfen. Auf Deutsch und Englisch die längste mitgelieferte Auswahl geöffnet und geschlossen messen. Mit Full HD bei 100 %, 125 % und 150 % beginnen. Maus, Tab in beiden Richtungen, Eingabetasten, laufende Aufträge und Abbruch prüfen. Die automatisierten Quelltests decken nur einen Teil dieser Abnahme ab.
