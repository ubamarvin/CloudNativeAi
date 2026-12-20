
# Übung 4 – Der Campus-Assistent im Cluster


## Fortschritt und Abnahmecheckliste

### Einrichtung

- [x] Übung 3 nach uebung_4 kopieren
- [x] Starter-Projekt integrieren
- [ ] Redis-Abhängigkeiten und .gitignore abschließend prüfen
- [x] kind und kubectl einrichten
- [x] Cluster cnai und Namespace campus erstellen
- [x] Modell herunterladen

### Teil 1 – Das System im Cluster

- [x] TODO 1a: Model Server konfigurieren
- [x] Kubernetes-Secret erstellen
- [x] Model Server starten
- [x] Health-Check und API-Key testen
- [X] TODO 1d: ConfigMap konfigurieren
- [x] TODO 1b: MCP-Server bereitstellen
- [x] TODO 1c: Orchestrator als Web-Service bereitstellen
- [x] Campus-Assistent vollständig testen
- [x] Docker Compose und Kubernetes gegenüberstellen
- [x] KV-Cache berechnen
- [x] Requests und Limits anhand des Speicherverbrauchs begründen
- [ ] Reflexionsfrage zur Readiness-Probe beantworten

### Teil 2 – Zustand für mehrere Replikas

- [ ] Replika-Test vor Änderungen durchführen und dokumentieren
- [ ] MCP-Server mit zwei Replikas testen
- [ ] Valkey bereitstellen
- [ ] TODO 2a: Sitzungen in Valkey speichern
- [ ] TODO 2b: Memory in Valkey speichern
- [ ] TODO 2c: Buchungen, Idempotenz und zustandslosen MCP-Server implementieren
- [ ] API und MCP-Server auf zwei Replikas skalieren
- [ ] Replika-Test nach Änderungen bestehen (8/8)
- [ ] Alle Ergebnisse und Reflexionsfragen dokumentieren

### Teil 3 – Ausfälle provozieren

- [ ] 3.1: API-Pods löschen
- [ ] 3.1: Valkey-Pod löschen
- [ ] 3.1: Pod während einer laufenden Anfrage hart löschen
- [ ] 3.2: OOMKilled mit 1 GiB provozieren
- [ ] 3.2: Speicherlimit von 2304 MiB unter Last testen
- [ ] 3.2: Ursprüngliches Speicherlimit wiederherstellen
- [ ] 3.3: Rollout einer neuen App-Version durchführen
- [ ] Alle Experimente und Auswirkungen dokumentieren

### Teil 4 – Performancemessungen

- [ ] Kurze Anfrage mit einer Anfrage messen
- [ ] Kurze Anfrage mit vier parallelen Anfragen messen
- [ ] Echte Agentenanfrage messen
- [ ] Echte Agentenanfrage ohne Prompt-Cache messen
- [ ] Echte Agentenanfrage mit vier parallelen Anfragen messen
- [ ] Messtabelle erstellen
- [ ] TTFT, TPOT und Gesamtdurchsatz auswerten
- [ ] Prefill-Geschwindigkeit und Prompt-Cache analysieren

### Teil 5 – README und Reflexion

- [ ] Vollständige Startanleitung erstellen
- [ ] Ergebnisse aus Teil 1–4 dokumentieren
- [ ] Alle vier Reflexionsfragen beantworten

### Zusatz – Autoscaling (verpflichtend)

- [ ] messen/signal.py implementieren
- [ ] Messungen mit 1, 4 und 8 parallelen Anfragen durchführen
- [ ] Messverlauf als Tabelle oder Diagramm darstellen
- [ ] CPU-Auslastung, Warteschlange und TTFT auswerten
- [ ] Schwellwert für Autoscaling begründen
- [ ] HorizontalPodAutoscaler skizzieren
- [ ] Fehlende Cluster-Komponenten erklären
- [ ] Ergebnisse im README dokumentieren

### Harte Abgabekriterien

- [ ] System startet mit den Befehlen aus dem README
- [ ] Keine Secrets im Repository oder in dokumentierten Logs
- [ ] Alle Abhängigkeiten und Image-Versionen gepinnt
- [ ] Modellrevision und Prüfsumme festgelegt
- [ ] Alle Deployments mit Requests, Limits und Readiness-Probe
- [ ] Alle sieben TODOs umgesetzt
- [ ] API und MCP-Server mit jeweils zwei Replikas
- [ ] Replika-Test 8/8, beide Testausgaben dokumentiert
- [ ] Ausfalltests und Messungen mit echten Ergebnissen dokumentiert
- [ ] Keine Sitzungsdaten, memory.json oder anfrage.json committet
- [ ] README vollständig
- [ ] Zusatzaufgabe vollständig
- [ ] Repository für den Professor zugänglich
- [ ] Repository-Link und Commit-Hash in Moodle abgegeben


## Teil 1 – Das System im Cluster

### 1.1 Model Server

Ollama wurde durch llama-server ersetzt. Als Modell wird
Qwen2.5-3B-Instruct in der Quantisierung Q4_K_M verwendet.

Der Model Server läuft als Deployment mit einer Replika
im Namespace campus. Der Zugriff erfolgt über einen
ClusterIP-Service auf Port 8080.

#### Konfiguration

| Eigenschaft | Wert |
|---|---|
| Modell | Qwen2.5-3B-Instruct |
| Dateigröße | ca. 2,1 GB |
| Parallele Slots | 4 |
| Gesamtkontext | 16384 Token |
| Kontext pro Slot | 4096 Token |
| CPU-Request | 2 |
| CPU-Limit | 4 |
| RAM-Request | 3 GiB |
| RAM-Limit | 4 GiB |

Der API-Key wird über das Kubernetes-Secret `llm-key`
bereitgestellt und nicht im Repository gespeichert.

#### Testergebnisse

| Test | Ergebnis |
|---|---|
| GET /health | 200 OK, {"status":"ok"} |
| GET /v1/models ohne API-Key | 401 Unauthorized |
| GET /v1/models mit API-Key | 200 OK |

Das Deployment ist verfügbar (1/1 Ready). Alle drei
Tests wurden erfolgreich durchgeführt.

### 1.2 MCP-Server und Konfiguration

#### TODO 1d – ConfigMap

Die bisherige .env-Konfiguration wurde für Kubernetes durch
die ConfigMap campus-config ersetzt.

Die Kommunikation zwischen den Komponenten erfolgt über
Kubernetes-Service-Namen statt über feste IP-Adressen.
Der API-Key wird separat als Kubernetes-Secret verwaltet.

Die ConfigMap wurde mit kubectl describe configmap
campus-config erfolgreich überprüft.

#### TODO 1b – MCP-Server

Der MCP-Server aus Übung 3 wurde als Docker-Image
cnai-campus-mcp:4.0 gebaut und in den kind-Cluster geladen.

Die Konfiguration wird über envFrom aus der ConfigMap
campus-config übernommen.

Readiness- und Liveness-Probes überprüfen über TCP,
ob der Server auf Port 8000 erreichbar ist.

| Ressource | Request | Limit |
|---|---|---|
| CPU | 100m | 500m |
| RAM | 128Mi | 512Mi |

Das Deployment wurde erfolgreich gestartet.
Der MCP-Server-Pod hat den Status Running (1/1 Ready).


### 1.3 Orchestrator als Web-Service (TODO 1c)

Der Orchestrator wurde als Web-Service über app/api.py
im Kubernetes-Cluster bereitgestellt.

Das Docker-Image cnai-app:4.0 wurde gebaut und in den
kind-Cluster geladen. Die API läuft auf Port 8001.

Die Konfiguration wird aus der ConfigMap übernommen.
Der API-Key wird separat aus dem Secret geladen.

Für Rolling Updates wurden folgende Werte gesetzt:

- maxSurge: 1
- maxUnavailable: 0
- terminationGracePeriodSeconds: 180

Die Readiness-Probe verwendet /bereit und die
Liveness-Probe verwendet /health.

#### Funktionstests

| Test | Ergebnis |
|---|---|
| API-Deployment | 1/1 Ready |
| Raumabfrage O-108 | Erfolgreich (37,64 s) |
| Buchungsanfrage | Erfolgreich (5,58 s) |
| Warten auf Bestätigung | Erfolgreich |
| Buchung bestätigen | Erfolgreich |
| Sitzungsverlauf abrufen | Erfolgreich |

Der Orchestrator hat vor der Raumbuchung angehalten
und erst nach der Bestätigung das Werkzeug raum_buchen
ausgeführt.

Das Modell verwendete fälschlicherweise das Datum
19.05.2023. Der Bestätigungsmechanismus und die
Kommunikation zwischen den Komponenten funktionierten
trotz dieses bekannten Modellfehlers korrekt.


### Aufgaben zu Teil 1

#### 1. Gegenüberstellung von Docker Compose und Kubernetes

| Docker Compose (Übung 3) | Kubernetes (Übung 4) |
|---|---|
| ollama | Deployment und Service `modell` mit llama-server |
| modell-laden | Job `modell-download` |
| campus-mcp | Deployment und Service `campus-mcp` |
| app (einzelner Prozess pro Aufruf) | Deployment und Service `campus-api` als dauerhafter Web-Service |
| Docker-Volume ollama-modelle | PersistentVolumeClaim `modelle` |
| .env und environment | ConfigMap `campus-config` |
| LLM_API_KEY aus .env | Secret `llm-key` |
| depends_on | Keine direkte Entsprechung; Probes und Fehlerbehandlung |
| Bind Mounts für den Quellcode | Fest versionierte Docker-Images |
| Port-Mapping | Kubernetes-Service und bei lokalem Zugriff port-forward |

Ollama ist vollständig weggefallen und wurde durch
llama-server ersetzt. Das Modell llama3.2:3b wird nicht
mehr heruntergeladen.

Der Orchestrator wird nicht mehr für jede Anfrage als
neuer Prozess gestartet, sondern läuft dauerhaft als
Web-Service.

Quellcodeänderungen erfordern nun den Bau eines neuen
Docker-Images und einen Rollout.


#### 2. Speicherbedarf und KV-Cache

Das Modell Qwen2.5-3B-Instruct in Q4_K_M besitzt
eine Dateigröße von 2.098.976.768 Byte (ca. 1,95 GiB).

Modellarchitektur:

- Schichten: 36
- Attention Heads: 16
- KV-Heads: 2
- Kopfdimension: 2048 / 16 = 128
- Gesamt-Kontext: 16384 Token
- FP16: 2 Byte pro Wert

Berechnung des KV-Caches:

2 * 36 * 2 * 128 * 16384 * 2
= 603.979.776 Byte
= 576 MiB

Pro Slot werden 144 MiB benötigt.

Quelle der Modellarchitektur:
https://huggingface.co/Qwen/Qwen2.5-3B-Instruct/blob/main/config.json

Gemessener Speicherverbrauch nach den ersten Funktionstests:

| Speicherart | Bytes | GiB |
|---|---:|---:|
| anon | 2106048512 | 1,96 |
| file | 1955495936 | 1,82 |
| Summe | 4061544448 | 3,78 |

Zusätzlich zu den Modellgewichten und dem KV-Cache
benötigt der Server Speicher für Berechnungspuffer,
Prompt-Cache und die Laufzeitumgebung.

Der konfigurierte Request beträgt 3 GiB und das Limit
4 GiB. Der aktuell gemessene Verbrauch liegt oberhalb
des Requests und nahe am Limit.

Die endgültige Begründung der Ressourcenwerte erfolgt
nach weiteren Messungen nach dem Start und unter Last
in Teil 3 und Teil 4.


#### 3. Readiness-Probe der API

Würde die Readiness-Probe zusätzlich den Model Server
prüfen, könnten bei dessen Neustart sämtliche API-Pods
gleichzeitig den Status Not Ready erhalten.

Kubernetes würde diese Pods nicht mehr für reguläre
Anfragen über den Service verwenden. Dadurch wäre auch
der Zugriff auf Funktionen nicht mehr möglich, die
das Modell gar nicht benötigen, beispielsweise das
Abrufen eines Sitzungsverlaufs.

Durch die getrennte Prüfung bleibt die API erreichbar
und kann bei modellabhängigen Anfragen eine kontrollierte
Fehlermeldung zurückgeben.

Valkey wird dagegen ab Teil 2 geprüft, da der gemeinsame
Zustand für die Sitzungsverwaltung erforderlich ist.
