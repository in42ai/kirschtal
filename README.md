# Kirschtal · Cherries for Knödel

[**Download the game**](https://github.com/in42ai/kirschtal/releases/latest) · [Website](https://in42ai.github.io/kirschtal/) · [Multiplayer](#mit-freunden) · [Build from source](#aus-dem-quellcode) · [Credits and licenses](#credits-and-licenses)

in42 GmbH · [Impressum / Legal notice](https://in42ai.github.io/kirschtal/impressum.html) · [Datenschutz / Privacy](https://in42ai.github.io/kirschtal/datenschutz.html)

![Knödel guards his bowl of cherries in the mountain village](docs/media/hero.webp)

Dig trenches, build towers and keep nine waves of jam thieves away from a bulldog’s picnic. Play solo, with AI, in co-op or in two teams of up to eight. Switch between first person and the overhead building view with **V**. Friends can join mid-wave over LAN or online using an invitation code.

Download the ZIP for your platform and extract the entire folder before launching. The game supports English and German. Blood effects are enabled by default and can be turned off in **Settings**. If you fall through the map, you return beside Knödel with your health, soil and coins intact.

Open **Settings → Sound** from the main or pause menu to adjust or mute music and sound effects separately. The game remembers both settings. Press **M** to temporarily mute or restore all audio.

## Kirschen für Knödel

Neun Wellen Marmeladendiebe, ein Kirschfest und eine Bulldogge im Liegestuhl. Verteidige mit bis zu 15 Mitspielern Knödels Schüssel. Grabe Umwege in die Wiese, setze Türme an die Kehren und lass Knödels Kirschkern durch die Reihe rollen.

## Direkt starten

Lade das passende ZIP herunter und entpacke es vollständig. Für Solo und **Mit KI spielen** ist alles enthalten. In der KI-Lobby sind bis zu 15 Bots und zwei gleich große Teams möglich. Für 8 gegen 8 wähle **Duell** und 15 KI-Spieler.

Unter **Settings → Language** bzw. **Einstellungen → Sprache** stehen **System**, **English** und **Deutsch** zur Wahl. Mit der Voreinstellung **System** startet das Spiel auf deutschsprachigen Systemen auf Deutsch, sonst auf Englisch. Du kannst die Sprache auch im Pausenmenü wechseln. Das Spiel speichert deine Wahl auf diesem Rechner.

Unter **Einstellungen → Sound** im Haupt- oder Pausenmenü regelst du Musik und Soundeffekte getrennt. **Stumm** schaltet nur die jeweilige Spur aus. **Einschalten** stellt ihre vorige Lautstärke wieder her. Das Spiel speichert beide Einstellungen. Mit **M** schaltest du vorübergehend den gesamten Ton aus und wieder ein.

| Plattform | Archiv | Programm nach vollständigem Entpacken |
|---|---|---|
| macOS auf Apple Silicon | [Kirschtal.zip](https://github.com/in42ai/kirschtal/releases/latest/download/Kirschtal.zip) | `Kirschtal.app` |
| Windows x86-64 | [Kirschtal-windows-x86_64.zip](https://github.com/in42ai/kirschtal/releases/latest/download/Kirschtal-windows-x86_64.zip) | `Kirschtal.exe` |
| Linux x86-64 | [Kirschtal-linux-x86_64.zip](https://github.com/in42ai/kirschtal/releases/latest/download/Kirschtal-linux-x86_64.zip) | `./Kirschtal.x86_64` |

Die ZIP-Dateien enthalten auch die Lizenztexte der Engine und der Erweiterungen. Der Mac-Export ist lokal ad hoc signiert. Apple hat ihn nicht notarisiert. Die Windows-Datei ist unsigniert. Mit [SHA256SUMS.txt](https://github.com/in42ai/kirschtal/releases/latest/download/SHA256SUMS.txt) kannst du die heruntergeladenen Dateien prüfen.

## Die erste Welle

1. **V** öffnet die Bauansicht. Die roten Pfeile zeigen, wo die Diebe langlaufen. Klicke unten auf die Kernmühle oder drücke **4**. Platziere mit Linksklick je eine Mühle auf beiden Seiten des Hohlwegs. Die erste Welle kommt unter der Brücke durch. Der Kreis zeigt die Reichweite.
2. **2** wählen und die linke Taste zum Graben halten. Rechtsklick dreht die Schaufel um. Die Erde reicht für einen Wall neben dem Graben. Lasse am Ende eine Kurve offen. Ein roter Punkt zeigt, wo eingeschlossene Gegner nach dem Löffelklappern eine Bresche schlagen.
3. Klicke in der Draufsicht auf **Starten** oder drücke **Enter**, um die Baupause zu beenden. Mit **Auto** oder **T** überspringst du die aktuelle und alle folgenden Baupausen. Ein zweiter Druck schaltet die Automatik wieder ab. In einer neuen Partie ist sie zunächst ausgeschaltet. Online meldest du damit nur dich bereit. Die Welle beginnt, wenn alle Menschen bereit sind oder der Countdown endet. Du kannst während einer Welle weiterbauen. Ab der vierten Welle schützt der Schneebesen vor fliegenden Deckelseglern. Der Brausekessel kann eigene Fundamente zerstören.
4. Zum See gehst du vom Startplatz mit dem Rücken zu Knödel in Richtung Kirschbäume. Die Wassermühle steht am Zufluss. Ein bis zum Wasserspiegel gegrabener Kanal kann den See mit einer Grube verbinden. Ein durchgehender Damm legt den Teil ohne Verbindung zur Quelle sofort trocken.

| Eingabe | Wirkung |
|---|---|
| WASD, Maus | Laufen und umsehen oder die Karte verschieben |
| V oder Tab, Q / C | Ansicht wechseln und das Werkzeug behalten, Baukamera drehen |
| Mausrad oder vertikales Scrollen auf dem Trackpad | Am Boden das Werkzeug wechseln, in der Draufsicht zoomen |
| Klick auf ein Symbol in der Draufsicht | Werkzeug wählen. Beim Überfahren siehst du Name, Funktion und Baupreis |
| Leertaste oder Klick auf die Kirschschüssel-Anzeige in der Draufsicht | Karte wieder auf Knödel zentrieren |
| Leertaste, Umschalt in der Egoansicht | Springen oder auftauchen, im Wasser abtauchen |
| 1, 2, 3 | Pflücker gegen Diebe und Hindernisse, graben, aufschütten |
| 4, 5, 6, 7 | Kernmühle, Geleekocher, Schneebesen, Brausekessel |
| 8 | Einmal je Welle den Riesenkern auf eine Bahn schicken |
| 9 | Apfelwirbel. Links halten für Dauerfeuer und kleine Löcher. Rechts halten zum Auffüllen mit gesammelter Erde |
| 0 | Bowling-Ei. Linksklick rollt ein Ei, Halten rollt alle 0,65 Sekunden das nächste |
| Linksklick, Rechtsklick bei 1 bis 8 | Werkzeug benutzen, Schaufel umdrehen oder zum Pflücker zurück |
| B | Unter der anvisierten Höhlendecke einen Holzpfosten setzen |
| R, X | Eigenen anvisierten Turm aufwerten oder verkaufen |
| E | Gestürzten aufhelfen oder am Ziel 80 Punkte für 20 Marken reparieren |
| F oder mittlere Maustaste | Team und KI einen Punkt zeigen |
| Enter, T | Welle starten bzw. online Bereitschaft melden, Automatik umschalten |
| M, Esc | Ton umschalten, Menü öffnen. Online läuft die Partie weiter |

## Mitten im Getümmel

Du startest mit dem **Apfelwirbel**. Er wirft 15 Kerne pro Sekunde, ein gelbes Kreuz meldet Treffer. Ein Kern trifft den ersten Dieb oder das erste Hindernis in seiner Bahn. Sechs Vögel ziehen über das Tal. Ein Treffer löst ein Feuerwerk aus, die Federn fallen zu Boden. Nach zwölf Sekunden kehrt der Vogel zurück.

Das **Bowling-Ei** rollt in Blickrichtung über den Boden und prallt von Wänden ab. Es platzt beim ersten Feindkontakt oder nach kurzer Zeit, trifft auch benachbarte Diebe und hinterlässt außerhalb der Schutzzonen eine Delle. Beide Werkzeuge haben unbegrenzt Munition. In der Draufsicht bestimmt der Mauszeiger die Richtung. Der Ausgangspunkt bleibt deine Figur.

Jeder Platz hat einen Festnamen und eine eigene Kombination aus Hut, Schürze und Haarfarbe. Schau nach unten, um deine Stiefel zu sehen. In der Draufsicht blendet die Kamera den Namen der Figur unter dem Mauszeiger ein.

Der **Blutmodus** ist standardmäßig an. Unter **Einstellungen** im Haupt- oder Pausenmenü kannst du ihn für dich ausschalten. Das Spiel merkt sich deine Wahl. Abschalten oder Verlassen der Partie entfernt alle Spuren.

Fällst du unter den Kartenboden, landest du automatisch auf der Wiese neben Knödel. Du behältst deine Gesundheit, Erde und Marken. Im Multiplayer löst der Host die Rückkehr aus.

Blut fließt bergab, schwappt in Mulden hin und her und läuft durch frisch gegrabene Rinnen ab. Ein dünner Film bleibt zurück. Schritte verteilen ihn weiter und lösen wie Treffer kleine Wellen aus. Jeder Rechner berechnet den Effekt lokal. Pro 25 × 25 cm Bodenfläche gibt es eine Flüssigkeitsschicht, auch bei einer Höhle unter der Wiese. Bei vielen gleichzeitigen Quellen verlangsamt sich die Ausbreitung. Die Lachen ändern weder Laufwege noch Schwimmen.

Im Blutmodus bleiben bis zu **4.096 Teile** von Dieben und Vögeln liegen. Beine, Flügel und Ausrüstung prallen aneinander und am Gelände ab. Du kannst sie wegkicken, untergraben oder mit einem Bowling-Ei wieder aufwirbeln. Beim Rollen hinterlassen sie Spuren. Sobald das Limit erreicht ist, schrumpft für jedes neue Teil das älteste über 1,3 Sekunden und verschwindet. Die Teile werden lokal simuliert. Sie können bei anderen Spielern anders liegen und blockieren keine Wege. Abschalten entfernt auch die Teile.

## Was passiert beim Einsturz?

- **Haus öffnen.** Wähle den Pflücker mit **1** und ziele auf die Tür oder eine Wand. Zwei Treffer brechen ein Wandfeld heraus. Ein Treffer löst ein Dachstück. Die Anzeige nennt das Bauteil und seine Resthaltbarkeit. Treffen drei der vier Eckpfosten nicht mehr auf festen Grund oder brechen sie, stürzt der Rest des Hauses ein. Du kannst einen Pfosten auch direkt mit drei Treffern zerstören.
- **Baum fällen.** Ziele auf einzelne Äste oder auf eine von drei Stammhöhen. Ein Schnitt weiter oben lässt einen Stumpf stehen. Auf einer Schräge kippt der Baum bevorzugt bergab.
- **Brücke trennen.** Du kannst die Brüstung oder einzelne Teile der Fahrbahn herausbrechen. Zwischen zwei Lücken fällt auch der Abschnitt ohne Widerlager. Der Schlussstein mit den Kirschen und die beiden Widerlager tragen den ganzen Bogen. Fällt einer dieser drei Punkte aus, bricht die Brücke ein.
- **Tunnel sichern.** Unter einer breiten, dünnen Decke warnen Risse, rieselnde Erde und ein Knirschen vier Sekunden vor dem Einsturz. Ziele auf die betroffene Stelle und drücke **B**. Das geht auch von oben. Ein Pfosten passt in Hohlräume mit 1,6 bis 9 Metern Höhe und kostet keine Marken. Bei mehreren Rissen können weitere Stützen nötig sein. Untergraben oder Abbau mit dem Pflücker macht die Sicherung rückgängig.
- **Schutt nutzen.** Große Teile können Diebe treffen und andere Objekte beschädigen. Liegende Trümmer lenken Gegner um. Sind alle Wege versperrt, räumen die Diebe Hindernisse aus dem Weg. Auch du kannst ein Trümmerstück mit zwei Treffern beseitigen. Abgerutschte Erde lässt sich wieder ausgraben.

Die Statik arbeitet mit vorgeformten Bauteilen und vereinfachten Tragregeln. Das gilt für alle elf Gebäude und Marktstände sowie vier Baumarten. Bei Türmen trennen sich Sockel und Aufsatz, Felsbrocken und Masten lösen sich am Stück. Der Host berechnet die Bewegung der großen Teile mit Jolt und überträgt ihre endgültige Lage zuverlässig. Kleine Splitter und Staub bleiben lokal. Einzelne Ziegel, Grashalme und die Bergkulisse außerhalb der Karte sind keine eigenen Spielobjekte.

## Mit Freunden

Alle starten dieselbe Spielversion und wählen **Multiplayer**. Bis zu 15 Gäste können dem Host in der Lobby, in jeder Baupause und mitten in einer Welle beitreten. Dafür muss der Host die Partie als Netzwerkspiel eröffnen. Bei **Solo** und **Mit KI spielen** laufen keine Netzwerkverbindungen.

### Einer laufenden Partie beitreten

Der Host öffnet mit **Esc** den Bereich **Mitspieler einladen**. Dort stehen dieselben Zugangsdaten wie in der Lobby. Die Partie läuft weiter. Die Gäste verwenden den normalen Beitritt per Nostr-Code, LAN-IP oder eigenem Raumdienst. Es gibt aktuell keine [öffentliche Spielliste](plan.md#vorschlag-für-öffentliche-partien).

Der neue Gast lädt das Spielfeld seines Teams einschließlich geänderter Erde, Gebäude, Trümmer und laufender Welle. Währenddessen spielt die KI weiter. Nach der Bestätigung übernimmt der Gast einen KI-Platz mit dessen Figur, Guthaben, Erde und Türmen. Gibt es im Team keine KI, kommt ein neuer Platz hinzu. Im Duell teilt der Host die Gäste nach der Zahl menschlicher Spieler zu und ergänzt bei Bedarf auf der Gegenseite eine KI. Insgesamt spielen höchstens 16 Menschen mit.

Ein früherer Platz ist nach einem Abbruch nicht persönlich reserviert. Blut und kleine Bruchstücke bleiben lokale Effekte. Am Ergebnisbildschirm ist der Raum bis zur Revanche geschlossen.

### Über das Internet mit Nostr

1. Wähle **Internetspiel eröffnen** und dann rechts **Code kopieren**. Teile den Code privat mit deinen Gästen.
2. Deine Gäste wählen **Mit Code beitreten**, fügen den vollständigen Code ein und klicken auf **Beitreten**. Der Code hat 43 Zeichen. Groß- und Kleinschreibung zählen.
3. Der Code gilt für die aktuelle Lobby und deren Revanchen. Eine neue Lobby bekommt einen eigenen Code. Wer den Code kennt, kann auch der laufenden Partie beitreten.

Ihr braucht kein Benutzerkonto und müsst keine Serveradresse eintragen. Das Spiel erzeugt temporäre Schlüssel und tauscht die verschlüsselten Verbindungsdaten über öffentliche [Nostr-Relays](https://github.com/nostr-protocol/nips/blob/master/01.md) aus. Diese sehen Verbindungsmetadaten wie IP-Adresse und Zeitpunkt. Die eigentliche Partie läuft über WebRTC zwischen Host und Gästen.

WebRTC prüft direkte Wege über STUN und versucht bei Bedarf automatisch einen [öffentlichen TURN-Dienst](https://www.metered.ca/tools/openrelay/). Die öffentlichen Dienste haben keine garantierte Verfügbarkeit. Bei restriktiven Netzwerken kann der Beitritt scheitern, wenn kein Relay erreichbar ist. Prüft bei Problemen den vollständigen Code, die Systemzeit und ob die Partie noch läuft oder die Lobby offen ist.

### Im selben WLAN oder LAN

1. Der Host wählt **LAN-Spiel eröffnen**. Rechts unter **Mitspieler einladen** kopiert er die IPv4-Adresse der gemeinsamen WLAN- oder Kabelverbindung und teilt sie mit den Gästen.
2. Die Gäste tragen diese Adresse unter **IP des Hosts** ein und wählen **Beitreten**.

Es ist kein zusätzlicher Server nötig. Der Host nimmt Verbindungen auf UDP-Port 28763 an. Erlaube dem Spiel bei Bedarf den Zugriff aufs lokale Netzwerk. Nutze diesen Modus nur in einem vertrauten Netz, da jeder erreichbare LAN-Teilnehmer ohne Code beitreten kann und die Übertragung unverschlüsselt ist. Für einen Test auf demselben Mac starte mit `open -n build/Kirschtal.app` ein zweites Fenster und gib dort `127.0.0.1` ein.

**Wenn der Beitritt scheitert**, prüft zuerst, ob der Host eine LAN-Lobby geöffnet hat. Eine Nostr-Lobby nimmt nur Gäste mit Einladungscode auf. Bei einem VPN muss die IP im Netz der Mitspieler erreichbar sein. Wenn eingehende Verbindungen über den Tunnel scheitern, kann ein Mitspieler im Zielnetz die Lobby eröffnen. Der VPN-Nutzer tritt dann über die LAN-IP dieses Mitspielers bei.

**Auf dem Mac** findest du Kirschtal unter [Systemeinstellungen → Datenschutz & Sicherheit → Lokales Netzwerk](https://support.apple.com/de-de/guide/mac-help/mchla4f49138/mac), sobald macOS die App dort erfasst hat. Beim Öffnen der LAN-Lobby stößt das Spiel die Systemabfrage an, ohne ein Datenpaket zu versenden. Ob der Dialog erscheint, entscheidet macOS. [Apple unterscheidet lokale WLAN- und Ethernet-Netze von VPN-Verbindungen](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy).

### Optionaler eigener Raumdienst

Unter **Eigener Raumdienst …** gibt es weiterhin den Modus für Gruppen mit einem [privaten Raumdienst und TURN](server/README.md#private-internetpartie). Nur dort benötigt ihr dessen Adresse und den sechsstelligen Raumcode.

### In der Lobby

Der Host wählt Koop oder Duell und die Zahl der KI-Spieler. Sobald alle Gäste **Bereit** gewählt haben, klickt der Host auf **Partie starten**. Er berechnet die Partie. Ein Gast, der aussteigt, wird durch eine KI ersetzt. Verlässt der Host die Partie, endet sie.

## Credits and licenses

- **Code** is available under the [MIT License](LICENSE), including the scripts that generate the artwork.
- **Original artwork** including the 3D models and graphics is available under [CC BY 4.0](LICENSE.artwork.md).
- **Music** for the village, waves and finale was generated with [Eleven Music by ElevenLabs](https://elevenlabs.io/music). Eight sound effects were generated with ElevenLabs Sound Effects. These recordings are included in the playable builds and excluded from the MIT and CC BY licenses. See the [audio notice](scripts/LICENSE.audio.txt).
- **Third-party software** has its own licenses in the `licenses` folder of each release. The website uses [Nunito](docs/fonts/nunito-OFL.txt) and [Titan One](docs/fonts/titanone-OFL.txt) under the SIL Open Font License.

## Website und Downloads

Die zweisprachige [Projektseite](https://in42ai.github.io/kirschtal/) liegt vollständig in `docs/`. Öffne `docs/index.html` lokal im Browser, um die Exporte aus `build/` zu testen. Auf GitHub Pages führen die Downloadlinks zum [neuesten Release](https://github.com/in42ai/kirschtal/releases/latest).

## Aus dem Quellcode

Die mitgelieferten Buildskripte laufen auf macOS mit Apple Silicon. Du brauchst Xcode Command Line Tools, CMake ab 3.22, Git und Python ab 3.11 mit venv. Nach der Einrichtung liegen Engine, Vorlagen und Übersetzungswerkzeuge unter `.tools/`.

**Audio vor dem ersten Import bereitstellen.** Lege die elf MP3s in `game/audio/` mit den Namen aus [art/audio.py](art/audio.py) ab. `python3 art/audio.py --check` listet fehlende Dateien ohne API-Aufruf auf. Passe bei eigenen Aufnahmen die Credits im Einstellungsmenü und in den Lizenzhinweisen an. Wer die Clips über ElevenLabs neu erzeugen will, kann `python3 art/audio.py` mit einem eigenen `ELEVENLABS_API_KEY` in `~/.env` ausführen. Das Skript erzeugt nur fehlende Clips und kann Guthaben verbrauchen. Das fertige Spiel braucht keinen Schlüssel.

```sh
./scripts/setup-mac
./scripts/godot --editor
./scripts/export-mac
./scripts/cross-build
./scripts/export-cross
```

Der Aufbau nutzt [Godot 4.8 stable](https://godotengine.org/download/archive/4.8-stable/), [godot-cpp 10.0.0](https://github.com/godotengine/godot-cpp/releases/tag/10.0.0-stable), [WebRTC Native 1.2.2](https://github.com/godotengine/webrtc-native/releases/tag/1.2.2-stable) und für die x86-64-Exporte Zig 0.17.1. Nach C++-Änderungen die Mac-Bibliothek mit `./native/build.sh` und die beiden anderen mit `./scripts/cross-build` neu bauen.

Die native Erweiterung verwendet [libsecp256k1 0.8.0](https://github.com/bitcoin-core/secp256k1/releases/tag/v0.8.0) für BIP-340 und ECDH und [Monocypher 4.0.3](https://monocypher.org/download/) für XChaCha20-Poly1305. Die Buildskripte prüfen die Git-Revisionen und die Exporte enthalten die Lizenzen.

Die 30 Grundmodelle und 13 Bruchmodelle liegen fertig in `game/models/`. Zur Neugestaltung der Modelle dient `art/build.py` mit Blender 5.3.1. Beispiel für das Mühlenhaus mit einer lokalen Blender-Installation

```sh
.tools/Blender.app/Contents/MacOS/Blender -b -t 4 --factory-startup --python-exit-code 1 -P art/build.py -- muhlhaus
.tools/Blender.app/Contents/MacOS/Blender -b -t 4 --factory-startup --python-exit-code 1 -P art/build.py -- --teile muhlhaus
./scripts/godot --headless --import
```

Ohne Modellnamen erstellt der erste Blender-Aufruf alle Grundmodelle und der zweite alle Bruchmodelle. Der [Entwicklungsplan](plan.md) beschreibt die Entwürfe und weitergehenden Gestaltungsziele.

## Prüfen

```sh
for test in terrain/terrain terrain/water terrain/collapse terrain/routes models destruction world_state play lake fruit birds blood remains match party
do
    ./scripts/godot --headless --fixed-fps 60 --script "../tests/$test.gd" || exit 1
done
./scripts/godot --resolution 1280x800 --script ../tests/controls.gd
./scripts/godot --resolution 1440x900 --script ../tests/view.gd
./scripts/godot --resolution 1440x900 --script ../tests/destruction_view.gd
./scripts/godot --resolution 1440x900 --script ../tests/meadow.gd
./scripts/godot --resolution 1440x900 --script ../tests/blood.gd
./scripts/godot --resolution 1920x1080 --script ../tests/remains.gd
./scripts/godot --resolution 1440x900 --fixed-fps 30 --script ../tests/fruit_view.gd
./scripts/godot --resolution 1920x1080 --disable-vsync --script ../tests/performance.gd
```

`world_state.gd` rekonstruiert eine laufende Welle mit teilzerstörten Gebäuden, fallenden Trümmern und geöffneten Höhlen. Der Test prüft auch die folgenden Änderungen nach der Übernahme eines KI-Platzes. Die Spieltests prüfen unter anderem Gruben, Überhänge, Brückeneinsturz, Flutung und Abriss. `destruction.gd` vergleicht Öffnungen, fallende Teile und deren Endlage auf zwei versetzten Spielfeldern. `destruction_view.gd` nimmt dieselben Mechaniken in der laufenden 3D-Szene auf. `match.gd` spielt die neun Solowellen mit regulären Käufen, `party.gd` simuliert 16 Plätze einschließlich 15 Bots. `controls.gd` spielt drei Wellen mit Maus-, Trackpad- und Tastaturereignissen und wechselt zwischen automatischem und manuellem Start. `view.gd` prüft Eingaben und nimmt Szenen für die Sichtkontrolle auf. Die beiden Ergebnisbilder werden gezielt angesteuert. Alle [Netztests](server/README.md#automatisierte-tests) laufen separat.

### Lokale Messungen vom 12. und 14. Dezember 2026

| Test | Ergebnis |
|---|---|
| M4 Pro, Metal, 1920 × 1080, 4.096 überwiegend ruhende Teile und anfangs 150 Gegner | 60 Bilder/s über 180 Bilder, Bildzeit p95 18,68 ms |
| Nostr mit zwei Spielinstanzen auf demselben Mac | Beitritt über die öffentlichen Relays und gemeinsamer Partiestart. STUN lieferte eine Adresse, der öffentliche TURN-Dienst antwortete beim Test auf UDP 80 und 443 nicht |
| Zwei lokale Nostr-Relays, 16 Spielinstanzen, direkt und mit erzwungenem lokalem TURN | Verschlüsselte Vermittlung, ungültige Signaturen verworfen, doppelte Zustellung, Einstieg in der Bauphase mit Geländeabgleich, Wellenstart vor und nach Revanche und Host-Abbruch geprüft |
| M4 Pro, Metal, 1920 × 1080, zu Beginn 150 Gegner, neuer Blutfluss mit 60 zusätzlichen Niederlagen von Dieben, Brückeneinsturz und 40 Erdarbeiten, zweimal 600 Bilder | Im Mittel 70,9 und 62,7 Bilder/s. Bildzeit p95 21,01 und 21,62 ms. Erdarbeit mit Wegen p95 6,99 und 7,53 ms |
| LAN ohne Raumdienst, 16 lokale Spielinstanzen | Gleiche Geländeprüfsummen, Übernahme von Turm und Erde nach KI-Vertretung während der Welle, Revanche und Host-Abbruch. Ein weiterer Test prüft einen abgebrochenen Download und zwei gleichzeitige Einstiege während des Wellenstarts |
| Raumcode über WSS und TURN in zwei getrennten Docker-Netzen mit 100 ms zusätzlicher Umlaufzeit und simulierten 2 % Paketverlust je Richtung | Der Gast übertrug 32 KiB und erhielt alle Daten korrekt zurück |
| Ein Host, 15 Gäste, alle mit Apfelwirbel im Dauerfeuer, 150 Gegner ohne Grafik, TURN, 100 ms zusätzliche Umlaufzeit, simulierte 2 % Paketverlust je Richtung | 361 wirksame Erdarbeiten in rund 14 s. Kollision und Wege p95 97,13 ms, p99 99,33 ms. Beim Einsturz der Mühle bewegten sich 27 Teile. Alle Gäste bestätigten die 24 verbliebenen Hindernisse, das Gelände und die Gegnerpositionen. |
| Netzwerkverkehr unter dieser Last | Die regelmäßigen Statusdaten des Hosts summierten sich auf rund 5,15 Mbit/s vor Protokoll und Ereignissen. Das Relay bewegte insgesamt rund 8,4 Mbit/s je Richtung |

Die Bildrate gibt einen Durchschnitt an. Einzelne Bilder dauern länger als 16,7 ms. Der Netztest lief auf einem einzigen Rechner. Eine Partie über unabhängige Internetanschlüsse, ein nativer Windows-Test sowie ein grafischer Test auf Linux stehen aus.
