# Automatisierte Tests

Führe die Tests nach der [Einrichtung auf dem Mac](../../README.md#aus-dem-quellcode) einzeln im Projektstamm aus. Für Nostr starten die Tests lokale WebSocket-Relays auf freien Ports an `127.0.0.1`. Das Setup installiert dafür [websockets](https://pypi.org/project/websockets/) in `.tools/net/venv`. Die Spieldaten laufen über direkte WebRTC-Verbindungen. Die LAN-Tests verwenden ENet und UDP. Schließe vor den LAN-Tests laufende LAN-Partien auf demselben Rechner.

| Befehl | Was der Test prüft |
|---|---|
| `scripts/godot --headless --script ../tests/net/nostr_crypto.gd` | Signaturen, Schlüsselaustausch und Verschlüsselung mit bekannten Testvektoren |
| `scripts/godot --headless --script ../tests/net/nostr_envelope.gd` | Signierte Anzeigen, Ablauf, Abmeldung und Schutz vor doppelten oder gefälschten Nachrichten |
| `scripts/godot --headless --script ../tests/net/pake.gd` | Passwörter, unabhängige Sitzungsschlüssel und veränderte Nachrichten beim Schlüsselaustausch |
| `scripts/godot --headless --script ../tests/net/lan_discovery.gd` | Zwei gleichzeitige Suchanfragen, geschützte laufende Partie, Absenderadresse und doppelte Anfragen |
| `python3 tests/net/lan_access.py` | Automatische Suche, fehlendes und falsches Passwort, Direktverbindung und späterer Beitritt im LAN |
| `python3 tests/net/lan_broadcast.py` | LAN-Suche per Broadcast in der Lobby und während der Welle zwischen zwei Linux-Containern mit eigenen IP-Adressen |
| `python3 tests/net/lan.py 16` | 16 Plätze, KI-Übernahme, Beitritt während einer Welle, Revanche, abgebrochener Download und zwei gleichzeitige Einstiege ins Duell |
| `.tools/net/venv/bin/python tests/net/nostr.py 3` | Offene und geschützte Partie auf zwei Relays, falsches und richtiges Passwort, gefälschte und doppelte Nachrichten, Beitritt über die Liste während einer Baupause, Geländeabgleich, Revanche und Entfernen der Anzeige |
| `.tools/net/venv/bin/python tests/net/run.py --guests 15` | Je Gast 32 KiB in beide Richtungen, Ablehnung in einer vollen und einer gesperrten Partie, Host-Abbruch |
| `.tools/net/venv/bin/python tests/net/sync_test.py` | Vier Spieler in zwei Teams, Bewegungskorrektur, Rückkehr nach einem Sturz, private Hinweise, Ressourcen und Reparatur eines Geländeabschnitts |
| `.tools/net/venv/bin/python tests/net/match.py` | Spielliste, 8 gegen 8, Gastabbruch, KI-Ersatz, Übernahme desselben Platzes während der Welle, Spielende und erneute Lobby |
| `.tools/net/venv/bin/python tests/terrain/stress.py` | 384 Erdarbeiten, absichtliche Abweichung eines Geländeabschnitts und Abgleich aller 196 Prüfsummen bei 15 Gästen |
| `.tools/net/venv/bin/python tests/net/load.py` | 16 Spieler, 150 gleichzeitig aktive Gegner, Erdarbeiten, Gebäudeeinsturz und Reparatur einer Abweichung |

Die Lastmessung läuft ohne Grafikausgabe. Jeder Spieler sendet 24 Befehle zum Graben oder Aufschütten. Von jedem muss mindestens eine wirksame Änderung ankommen, insgesamt mindestens 80 Prozent. Das 95. Perzentil der Zeit vom Aktionsaufruf beim Host bis zum Abschluss der Gelände- und Wegaktualisierung darf 250 ms nicht überschreiten. Am Ende müssen alle Gäste die gleichen Hindernisse, Geländeprüfsummen und bis auf einen Zentimeter die gleichen Gegnerpositionen sehen.

Für den Broadcast-Test brauchst du den aktuellen Linux-Export aus `scripts/export-cross` und das lokal vorhandene Docker-Image `debian:13-slim` für `linux/amd64`. Der Test verwendet eine Kopie des Spiels in einem isolierten Docker-Netz ohne Internetzugang oder freigegebene Ports. Anschließend entfernt er Kopie, Container und Netz.

Die Protokolle stehen unter `.tools/net/`. Die Tests auf einem einzigen Rechner messen lokale Verbindungen. Für Aussagen über WLAN-Erkennung und Internetverbindungen sind getrennte Geräte und Anschlüsse nötig.
