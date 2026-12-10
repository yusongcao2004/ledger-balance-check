# Ledger balance check

[English](README.md) · [简体中文](README.zh-CN.md) · Deutsch

Die zwei Konten und alle Beträge in dieser Übung habe ich mir ausgedacht. Eine Rückerstattung habe ich mit 79 Cent erfasst, wo ich 46 erwartet hatte, und dann eine Gutschrift über 33 Cent weggelassen. Beide Konten schließen trotzdem mit den Salden, die ich erwartet habe. Mit einer separaten Datei laufender Salden finde ich die beiden Fehler.

## Ausführen

Getestet habe ich das mit Python 3.14.6. Ich nutze nur die Standardbibliothek. In dem Verzeichnis, in dem diese README liegt, führe ich aus

```sh
python3 reconcile.py ledger.csv expected.tsv
```

Ich bekomme `wrong_amount` für die Rückerstattung und `missing` für die Gutschrift. Die kombinierte Abschlussdifferenz ist null. Das [worked example](worked-example.md) zeigt die Rechnung und eine Korrektur in zwei Schritten.

Der Befehl gibt zwei tabulatorgetrennte Tabellen aus. Die erste zeigt jede Buchung in Cent. Eine Differenz ist der erfasste Betrag minus der erwartete Betrag. Ein Punkt in einer Änderungsspalte markiert einen fehlenden Eintrag. Die zweite Tabelle zeigt den Abschlusssaldo jedes Kontos und den kombinierten Saldo.

Diese Exit-Codes nutze ich, wenn ich einen Bericht prüfe.

* `0` bedeutet, dass jede Buchung übereinstimmt.
* `1` bedeutet, dass mindestens eine Buchung abweicht oder in einer Datei fehlt. Das ist das erwartete Ergebnis für das mitgelieferte Ledger.
* `2` bedeutet, dass der Befehl, eine Eingabedatei oder die Berichtsausgabe nicht verarbeitet werden konnte. Eine Fehlermeldung geht auf Standard Error.

Die Offline-Tests führe ich aus mit

```sh
python3 tests/smoke.py
```

## Eingabe und Grenzen

In `ledger.csv` verwende ich die Kopfzeile `event,account,change_cents`. Jede Zeile erfasst eine Änderung in ganzen Cent. In `expected.tsv` verwende ich die Spalten `event`, `account` und `balance_cents`, getrennt durch Tabulatoren. Jede Zeile gibt den Saldo an, den ich unabhängig davon direkt nach dieser Buchung erwarte.

Beide Dateien speichere ich als UTF-8. Ein Byte Order Mark am Anfang wird akzeptiert. Labels unterscheiden Groß- und Kleinschreibung und müssen druckbar und nicht leer sein, ohne führende oder nachgestellte Leerzeichen. Ein Feld, das sein Trennzeichen oder ein doppeltes Anführungszeichen enthält, setze ich in doppelte Anführungszeichen und verdopple jedes Anführungszeichen innerhalb des Feldes. Beträge bestehen aus Ziffern von `0` bis `9` mit optionalem führendem Plus- oder Minuszeichen. Es gelten die Eingabegrenzen von Python für Feldgröße und Ganzzahllänge.

Jedes Konto beginnt bei null, und ich verwende durchgehend eine Währung. Ein Anfangssaldo braucht eine Eröffnungsbuchung. Jedes Paar aus Event und Konto kommt pro Datei höchstens einmal vor. Die beiden Seiten der Beispielüberweisung teilen sich ein Event-Label.

Ich ziehe vom erwarteten Saldo jedes Kontos den vorherigen erwarteten Saldo ab, um die erwartete Änderung zu erhalten. Die erfassten Salden zeige ich in der Reihenfolge der Checkpoints und setze zusätzliche Buchungen ans Ende, weil ihre Position unbekannt ist. Ein vertipptes Label kann als fehlende und als zusätzliche Buchung erscheinen. Ein Fehler, den Ledger und Checkpoints gemeinsam haben, kann durchgehen.
