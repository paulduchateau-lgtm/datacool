# Chrome-Web-Store-Eintrag, Deutsch

## Name

datacool

## Kurzbeschreibung (127 von 132 Zeichen)

Der Chrome Web Store übernimmt die Beschreibung aus dem Manifest (`_locales/de/messages.json`, erzeugt von `build.mjs`). Nichts einzugeben.

> Pseudonymisiert Ihre Nachrichten vor Claude, ChatGPT und Gemini und setzt die echten Namen in einem lokalen Bereich wieder ein.

## Ausführliche Beschreibung

```text
datacool ersetzt Namen, E-Mail-Adressen, Nummern und Kennungen in Ihren Nachrichten durch Codes, bevor sie an Claude, ChatGPT oder Gemini gehen. Kommt die Antwort zurück, zeigt der Seitenbereich sie mit den echten Namen. Die Tabelle, die jeden Code mit seinem Wert verbindet, bleibt verschlüsselt in Ihrem Browser.

So funktioniert es
• Sie schreiben wie gewohnt. Beim Senden zeigt der Bereich, was ersetzt wird und was die Website erhält: Aus „Claire Martin“ wird [[PER_5A1B2C]]. Sie senden die geschützte Fassung oder brechen ab.
• Eine Variante behält denselben Code. „Claire“, „Martin“ oder ein Tippfehler werden dem bereits bekannten Namen zugeordnet, und der Bereich nennt den Grund.
• Die Antwort der KI erscheint mit den echten Namen im Bereich, nicht in der Seite der Website.
• Auf einer anderen Website (einem CRM, einem Webmailer) aktivieren Sie datacool im Bereich. Chrome fragt nur nach dem Zugriff auf diese Website, und in ihren Eingabefeldern erscheint eine Schaltfläche „Schützen“.

Namenserkennung
Ihr Wörterbuch listet die Personen, Unternehmen und Projekte, die immer ersetzt werden. Optional findet ein Erkennungsmodell (GLiNER, 580 MB, auf Ihren Wunsch von Hugging Face heruntergeladen) auch Namen, die nicht im Wörterbuch stehen. Es läuft im Browser.

Was bei Ihnen bleibt
Die Erweiterung hat keinen Server, kein Konto und keine Telemetrie. Der Tresor ist mit einem Schlüssel verschlüsselt, der aus Ihrer Passphrase abgeleitet wird (PBKDF2, AES-256-GCM). Im Zweifel geht nichts hinaus: Ein gesperrter Tresor, ein geschlossener Bereich oder ein nicht auffindbares Eingabefeld blockieren das Senden.

Grenzen
• Nur Text: Angehängte Dateien werden nicht geschützt.
• Ohne das Modell geht ein Name, der nicht im Wörterbuch steht, unverändert hinaus. Auch mit dem Modell können einzelne Namen durchrutschen.
• Was Sie in das Eingabefeld der Website tippen, sieht die Website vor dem Senden. Für sensible Texte schreiben Sie im Feld „Hier schreiben“ des Bereichs.
• Auf einer aktivierten Website geht eine Nachricht, die ohne Klick auf „Schützen“ gesendet wird, unverändert hinaus.

Oberfläche auf Französisch, Englisch, Spanisch, Deutsch, Italienisch und Portugiesisch.

Quellcode (Apache-2.0): https://github.com/paulduchateau-lgtm/datacool
Datenschutz: https://datacool.ijen.fr/privacy.html
```
