# Raumdienst für Kirschen für Knödel

Für ein [Spiel im selben WLAN oder LAN](../README.md#im-selben-wlan-oder-lan) genügt die IP des Hosts. Im [Internetmodus über Nostr](../README.md#über-das-internet-mit-nostr) genügt der 43-stellige Einladungscode. Die folgenden Einrichtungsschritte betreffen nur **Multiplayer → Eigener Raumdienst …**.

## Nostr ohne eigenen Raumdienst

Das Spiel verbindet sich mit `nos.lol`, `relay.primal.net` und `relay.nostr.net` per WSS. Es abonniert [kurzlebige NIP-01-Ereignisse](https://github.com/nostr-protocol/nips/blob/master/01.md) vom Typ 24883. Die Tags adressieren den Hash der Einladung oder den temporären öffentlichen Schlüssel eines Gasts. Relays sehen unter anderem die Netzwerkadresse, Zeitpunkte, Tags und die Größe der Nachrichten. Die Spielsimulation läuft beim Host.

Der Code enthält 16 zufällige Bytes und 16 Bytes des Fingerabdrucks des Hostschlüssels. Jeder Gast erzeugt ein eigenes temporäres Schlüsselpaar. Die Beitrittsanfrage verwendet einen aus dem Code abgeleiteten Schlüssel. Für die Verbindungsdaten kommt das ECDH-Geheimnis des jeweiligen Gast-Host-Paars hinzu. Das Spiel prüft die BIP-340-Signatur, entschlüsselt mit XChaCha20-Poly1305 und verwirft Duplikate sowie Nachrichten mit mehr als 90 Sekunden Zeitabweichung. Die Uhren der Teilnehmer sollten synchron laufen.

WebRTC erhält automatisch `stun:stun.cloudflare.com:3478` und die UDP-Zugänge des [Open Relay Project](https://www.metered.ca/tools/openrelay/) auf Port 443 und 80. Das Spiel nutzt dessen öffentlich dokumentiertes Static-Auth-Verfahren mit einer Stunde Gültigkeit. Ein privates Kontopasswort wird nicht mitgeliefert. Im lokalen Test funktionierte STUN. Der öffentliche TURN-Dienst antwortete bei der Prüfung nicht. Für Gruppen, die ein selbst kontrolliertes Relay brauchen, gibt es den folgenden Modus.

## Eigener Raumdienst

Der Host berechnet die Partie. Der Raumdienst vermittelt für jeden Gast genau eine WebRTC-Verbindung zum Host. Er vergibt einen Code aus sechs Zeichen, der nur auf diesem Dienst und bis zum Verlassen des Hosts gilt. Der Dienst muss während des Spiels verbunden bleiben. Ein Neustart trennt die Räume.

## Lokal auf einem Rechner

Im Projektverzeichnis einmal `./server/setup.sh` ausführen. Das Skript prüft die SHA-256-Summe der [offiziellen WebRTC-Erweiterung](https://github.com/godotengine/webrtc-native/releases/tag/1.2.2-stable), entpackt sie nach `game/addons/webrtc_native/` und installiert [websockets](https://pypi.org/project/websockets/17.4/) in einer lokalen Python-Umgebung. Godot nach der Installation neu importieren.

1. `./server/start.sh` starten und das Terminal offen lassen. Die lokale Adresse ist `ws://127.0.0.1:8765`.
2. Das Spiel zweimal starten und in beiden Fenstern **Multiplayer → Eigener Raumdienst …** wählen. Im ersten Fenster **Raum eröffnen** wählen, die lokale Adresse eintragen und auf **Öffnen** klicken. Im zweiten Fenster **Mit Code beitreten** wählen, den angezeigten Code und die lokale Adresse eingeben und auf **Beitreten** klicken.
3. Der Host wählt Koop oder Duell und die Anzahl der KI-Spieler. Nach **Bereit** aller Gäste kann der Host die Partie starten.

Der lokale Standardbetrieb braucht weder Konto noch Docker noch TURN. Die Loopback-Adresse funktioniert nur auf demselben Rechner.

## Private Internetpartie

Ein öffentlich erreichbarer Linux-Rechner kann Raumdienst und [coturn](https://github.com/coturn/coturn) gemeinsam betreiben. Ein DNS-Name, ein dafür gültiges TLS-Zertifikat, eine öffentliche IPv4-Adresse und ausreichend Upload sind nötig. Die folgenden Beispiele gehen von einer direkt zugewiesenen öffentlichen IP aus.

- Für den Raumdienst TCP 8765, für STUN/TURN UDP 3478 und für die hier gewählte Relais-Portspanne UDP 49160–49279 freigeben. Die Spieler brauchen keine eingehenden Portfreigaben. Der konfigurierte Datenweg setzt ausgehendes UDP voraus.
- In der geschützten coturn-Konfiguration `use-auth-secret`, `static-auth-secret` und `realm` setzen. Das gemeinsame Geheimnis einmalig mit `openssl rand -hex 32` erstellen. Den Wert nur im Dienst und bei coturn hinterlegen. Ein Beispiel für eine private Testgruppe folgt.

```ini
realm=spiel.example.org
use-auth-secret
static-auth-secret=<gemeinsames Geheimnis>
listening-port=3478
min-port=49160
max-port=49279
total-quota=60
no-tcp-relay
```

- Auf dem Server genügt das Verzeichnis `server/` mit Python und coturn. Die folgenden Befehle im übergeordneten Verzeichnis ausführen. Die Umgebungsvariable `TURN_SECRET` über die geschützte Dienstkonfiguration mit demselben Wert belegen. Beispielnamen und Zertifikatspfade anpassen.

```sh
python3 -m venv .tools/net/venv
.tools/net/venv/bin/python -m pip install -r server/requirements.txt
export TLS_CERT=/etc/kirschtal/fullchain.pem
export TLS_KEY=/etc/kirschtal/privkey.pem
export TURN_ADDRESS=spiel.example.org:3478
./server/start.sh
```

Mit beiden TLS-Dateien bindet der Dienst an alle IPv4-Schnittstellen. Der Raumdienst stellt pro Verbindung eine Stunde gültige TURN-Zugangsdaten aus. ICE wählt zwischen direkter Verbindung und Relay. `RELAY_ONLY=1` ist für den lokalen Test reserviert.

Alle wählen **Multiplayer → Eigener Raumdienst …**. Der Host gibt unter **Raum eröffnen** die eigene Dienstadresse im Format `wss://spiel.example.org:8765` ein und klickt auf **Öffnen**. Die Domain ist ein Beispiel. Der Host teilt Adresse und Raumcode aus **Mitspieler einladen**. Die Gäste geben beides unter **Mit Code beitreten** ein. Solange ein Platz frei oder von der KI besetzt ist, können Gäste auch in einer Baupause oder während einer Welle einsteigen.

**Betriebsgrenze.** Der Dienst hat keine Benutzerkonten. Wer ihn erreichen kann, kann Räume anlegen und temporäre TURN-Zugangsdaten erhalten. Für private Tests den Zugang auf den Teilnehmerkreis beschränken, bei coturn interne Zielnetze sperren und den Datenverbrauch überwachen. Den Dauerbetrieb erst nach Zugangs- und Kostenkontrolle öffnen. Bei 64 KiB/s pro Gast benötigen 15 Gäste rund 7,9 Mbit/s Host-Upload zuzüglich Protokollaufwand. Über das Relay entsteht zusätzlicher Serververkehr.

## Automatisierte Tests

Vom Projektstamm aus nach dem Setup starten. Die Tests verwenden Godot 4.8 und die Exportvorlagen in `.tools/`. Die Tests der Hauptszene und der Synchronisierung benötigen zusätzlich die kompilierte Gelände-Erweiterung und den Projektimport. Die Relay-Tests starten eigene kurzlebige Docker-Container und verwenden jeweils ein neues Testgeheimnis.

| Befehl | Prüfung |
|---|---|
| `scripts/godot --headless --script ../tests/net/nostr_crypto.gd` | BIP-340, ECDH und XChaCha20-Poly1305 mit bekannten Testvektoren |
| `.tools/net/venv/bin/python tests/net/nostr.py 16` | Zwei lokale Nostr-Relays, verschlüsselte Verbindungsdaten, gefälschte und doppelte Events, Beitritt des 16. Spielers in der Bauphase, Geländeabgleich, Revanche und Host-Abbruch |
| `.tools/net/venv/bin/python tests/net/nostr.py 16 --relay` | Derselbe Test ausschließlich über temporäres lokales TURN, mit Übertragungsnachweis |
| `python3 tests/net/lan.py 16` | ENet ohne Raumdienst, 16 Plätze, KI-Übernahme nach Gastabbruch, Einstieg während der Welle mit Übernahme von Turm und Erde, Revanche und Host-Abbruch. Im zweiten Durchlauf Ladeabbruch, zwei gleichzeitige Beitritte ins Duell und Geländebearbeitung während des Ladens |
| `tests/net/prepare.sh --export` | Separate macOS-Testanwendung mit dem echten Raumskript erstellen |
| `.tools/net/venv/bin/python tests/net/run.py --export --guests 15` | 16 Instanzen, Daten in beide Richtungen, voller und gesperrter Raum, Host-Abbruch |
| `.tools/net/venv/bin/python tests/net/run.py --export --guests 15 --relay` | Dasselbe mit erzwungenem Relay und Zählern der Netzwerkschnittstelle |
| `.tools/net/venv/bin/python tests/net/sync_test.py --relay` | Vier Instanzen, zwei Spielfelder, Bewegungskorrektur, privater Hinweis, Ressourcen, Gegner, Kern und absichtlich verfälschter Geländeabschnitt |
| `.tools/net/venv/bin/python tests/net/match.py --relay` | Eigener Raumdienst, 8 gegen 8, Gastabbruch mit KI-Übernahme, Rückkehr eines Menschen auf denselben Platz während der Welle, reguläres Spielende und erneute Lobby |
| `.tools/net/venv/bin/python tests/net/load.py` | Kombinierter Lasttest mit 16 Prozessen, 150 aktiven Dieben, Erdarbeiten, automatischer Reparatur, 100 ms zusätzlicher Umlaufzeit und erwarteten 2 % Paketverlust je Richtung |
| `tests/net/prepare.sh --linux` | Getrennten Linux-ARM64-Testexport und ein einen Tag gültiges lokales Zertifikat erstellen |
| `.tools/net/venv/bin/python tests/net/isolated.py` | Zwei Linux-Exporte in getrennten internen Docker-Netzen mit WSS und automatischer ICE-Auswahl über TURN |
| `.tools/net/venv/bin/python tests/net/isolated.py --wan` | Zusätzlich 100 ms simulierte Umlaufzeit und erwartete 2 % Paketverlust je Richtung |

Die beiden isolierten Netze veröffentlichen keine Ports. Im WAN-Test verzögern zwei unprivilegierte Container jeden Durchgang um 25 ms. Die Verlustwahrscheinlichkeit pro Durchgang ist `1 − √0,98`. Ein Paket durchläuft beide Container und sein Echo durchläuft beide erneut. Der Test misst die Zeit bis zum ersten vollständigen RPC-Echo, einschließlich der Spiel- und Protokollverarbeitung. Der Test über zwei echte Internetanschlüsse bleibt separat erforderlich.


Der kombinierte Lasttest läuft ohne Grafikausgabe mit einem Host und 15 Gästen. Er setzt die 150 Diebe gleichzeitig an den drei Zugängen ein. Anschließend simuliert das Spiel ihre Bewegung regulär. Die 16 Teilnehmer senden je 24 Befehle zum Graben oder Aufschütten. Baugrenzen und Wartezeiten gelten weiterhin. Die Messung verlangt erfolgreiche Änderungen von allen Teilnehmern und mindestens 80 % ausgeführte Befehle, damit genug Last entsteht.

Der Test misst vom Aufruf der Aktion beim Host bis zum Abschluss der Gelände- und Wegaktualisierung. Das 95. Perzentil darf 250 ms nicht überschreiten. Die Umlaufzeit bis zur Anwendungsantwort enthält die Verarbeitung auf beiden Rechnern. Die gemeldete Nutzlast umfasst nur die regelmäßigen Zustandsmeldungen des Hosts. Die separaten TURN-Zähler enthalten den Verkehr aller Teilnehmer inklusive Protokollaufwand. Ein unprivilegierter Container fügt die Netzprobleme auf beiden Seiten des Relays ein. Zum Abschluss müssen alle Gäste nach automatischer Reparatur eines absichtlich veränderten Abschnitts dieselben Geländeprüfsummen und bis auf einen Zentimeter dieselben Gegnerpositionen sehen.
