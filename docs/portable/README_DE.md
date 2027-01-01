# Wigglinde 1.2

[English](README_EN.md)

Justierte Full-SBS-Bilder in Wiggle-Animationen oder nummerierte Bildfolgen umwandeln.

## Voraussetzungen und Start

Das vollständige Paket in einen beschreibbaren Ordner entpacken. Unter Windows `Wigglinde.exe` starten. Unter macOS die App im entpackten Ordner öffnen. Unter Linux `./Wigglinde` starten.

## Erste Schritte

1. Einzelbild oder Bildordner auswählen. Nur Bilder direkt im gewählten Ordner
   werden verarbeitet; Unterordner bleiben unberücksichtigt.
2. Den Ausgabeordner neben der Eingabe verwenden oder einen eigenen Ordner auswählen.
3. Format, Größe, Bildrate und Zyklusdauer wählen.
4. **LAS2-H** (Standard) oder **IGEV++ Middlebury** wählen.
5. Bei Bedarf **Tiefenkarten zusätzlich speichern** einschalten.
6. CPU oder Grafikkarte auswählen und **Start** drücken.

Die Eingabe muss Full-SBS sein: das ungestauchte linke Halbbild links, das rechte
rechts. Wigglinde justiert nicht, tauscht keine Ansichten, beschneidet nicht und
ändert die Scheinfensterlage nicht. Unterstützt werden JPEG, PNG, TIFF, BMP, WebP und AVIF als Einzelbild.
PNG und TIFF mit 16 Bit werden für das Modell in eine 8-Bit-Arbeitskopie überführt.
Transparente Flächen erhalten einen weißen Hintergrund. EXIF-Ausrichtung und
eingebettete Farbprofile werden berücksichtigt.

Beim ersten Start gelten **LAS2-H, MP4, 720p, 30 fps, zwei Sekunden pro Zyklus und CPU**.
Kleine Eingaben werden nicht vergrößert. Seitenverhältnis und vollständige Bildränder
bleiben erhalten. Vor der Tiefenberechnung wird mit Lanczos verkleinert.

## Bedienung

### Animationsausgabe

| Format | Maximale Größe | Bildrate | Ablauf |
| --- | --- | --- | --- |
| MP4 | 720 / 1080 / 1440 / 2160 Pixel Höhe | 30 / 60 fps | Zyklusanzahl wählbar (Standard: 5) |
| AVIF | 720 / 1080 / 1440 / 2160 Pixel Höhe | 30 / 60 fps | Endlosschleife; Qualität 60, 4:2:0 |
| GIF | 512 / 640 / 800 / 1024 Pixel lange Seite | 10 / 15 / 20 / 25 fps | Endlosschleife |
| PNG-Bildfolge | 720 / 1080 / 1440 / 2160 Pixel Höhe | 30 / 60 fps | Ein nummerierter Zyklus |

Größe und Bildrate werden je Format gespeichert, die Zyklusdauer gilt gemeinsam.
Die Zyklusdauer ist von 0,5 bis 30 Sekunden einstellbar. Die Bewegung ist sinusförmig,
ohne doppeltes Schlussbild. Rückweg und Wiederholungen verwenden dieselben gerenderten
Ansichten. MP4 nutzt H.264 CRF 18/slow; GIF eine gemeinsame Palette für den gesamten
Zyklus. Ungerade MP4-Maße werden um höchstens eine schwarze Pixelzeile/-spalte ergänzt,
ohne Bildränder abzuschneiden.

LAS2-H bleibt der bewährte Standard und verwendet vier feste Iterationen.
IGEV++ Middlebury verwendet 16 feste Iterationen und ist eine langsamere Alternative
für schwierige Strukturen, etwa Geländer. Das Ergebnis hängt vom Motiv ab; keines
der Modelle ist bei jedem Bild besser. Auf CPU wird Float32 verwendet; auf GPU eine
separate Mixed-Precision-Fassung mit Float16/Float32. Ausgewählte Normalisierungs-,
Wahrscheinlichkeits-, Summen- und Abtastoperationen bleiben in Float32.
**RVS rendert in beiden Modi auf CPU**, mit Precision 1, RGB und Simple-Blending mit Faktor 5.
Unabhängige Ansichten werden innerhalb der CPU- und Speichergrenzen parallel berechnet.

Große Bilder benötigen mehr Speicher. Mixed Precision garantiert nicht, dass 2160p
auf jede Grafikkarte passt. Speicherfehler ändern Gerät, Modell, Auflösung oder
Präzision nicht automatisch. Feine Strukturen, Verdeckungen, Glas und Spiegelungen
können weiterhin Doppelkonturen oder Übergangsstörungen verursachen.

AVIF startet mit 720p bei 30 fps und wird als Endlosschleife abgespielt.

## Eingabe und Ausgabe

Bei Full-SBS-Fotos mit ungerader Breite entfällt nur die mittlere Pixelspalte. Beide Halbbilder bleiben gleich breit, die Außenkanten bleiben erhalten.

### Ausgabe und Tiefenkarten

Standardziel ist `output` neben dem Einzelbild beziehungsweise im gewählten Bildordner.
Alternativ kann ein eigener Ausgabeordner verwendet werden.

| Ordner | Inhalt |
| --- | --- |
| `wiggle` | MP4, GIF, AVIF oder ein Ordner je PNG-Bildfolge |
| `depth_maps` | Optionale linke/rechte 16-Bit-PNG-Tiefenkarten und Angaben zur Skala |
| `_temp` | Temporäre Arbeitsdateien, die nach der Verarbeitung entfernt werden |

Namen behalten den ursprünglichen Stamm, beispielsweise `Bild_wiggle_30fps_720p_las2-h.mp4`,
ohne Quellordnerpräfixe. Zusätze werden klein geschrieben. Der feste Modellzusatz lautet
`las2-h` oder `igev-middlebury`, auch bei GIFs, PNG-Bildfolgen und Tiefenkarten.
Dadurch bleiben Ergebnisse beider Modelle nebeneinander erhalten, beispielsweise
`Bild_depth_720p_igev-middlebury_left.png`. Fertige Animationen werden
erst nach erfolgreichem Export ersetzt. **Abbrechen** stoppt die Verarbeitung;
bereits fertige Dateien bleiben erhalten. Originale werden nicht verändert.
Auch ein leerer `_temp`-Ordner wird entfernt.

**Tiefenkarten zusätzlich speichern** verwendet die bereits berechneten Karten ohne
weiteren Modelldurchlauf. Jede gehört zum jeweiligen linken/rechten Halbbild in der
Berechnungsgröße. Beide teilen eine lineare Skala: Weiß ist nah, Schwarz ist fern.
Sie enthalten **relative Disparität, keine Entfernung in Metern**. Eine JSON-Datei dokumentiert Skala, Rückrechnung, Modell, Iterationszahl,
Rechengenauigkeit und Berechnungsgerät. Lentikular-Druckvorbereitung ist nicht enthalten.

## Modelle und Downloads

LAS2-H und IGEV++ Middlebury verarbeiten die beiden Halbbilder. Nach einem Modellwechsel die Tiefenkarten und die Bewegung an Objektkanten vergleichen.

## Einstellungen und Datenablage

Die persönlichen Einstellungen stehen in `settings.json`. Videos und Animationen liegen in `wiggle/`, PNG-Folgen dort in eigenen Ordnern mit der Endung `_png`. Die beiden Tiefenkarten und die zugehörige JSON-Datei unter `depth_maps/` zusammenhalten. `_temp/` dient der laufenden Berechnung.

## Tastenkürzel

Mit Tab und Umschalt+Tab zwischen den Bedienelementen wechseln. Die Leertaste schaltet das fokussierte Kontrollkästchen um.

## Fehlerbehebung

Bei fehlender Ausgabe zuerst den Zielpfad und den freien Speicherplatz prüfen. Bei verschobenen Konturen prüfen, ob beide Halbbilder in voller Breite und in der richtigen Reihenfolge vorliegen.

## Lizenzen und Quellen

Für den eigenen Programmcode und die eigene Dokumentation gilt die [MIT-Lizenz](LICENSE.txt). Für Komponenten und Modelle Dritter gelten deren jeweilige Bedingungen.

Lizenzhinweise im Ordner `licenses/`.

[Projektseite](https://github.com/muelli1975/Wigglinde)
