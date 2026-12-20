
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
- [ ] TODO 1b: MCP-Server bereitstellen
- [ ] TODO 1c: Orchestrator als Web-Service bereitstellen
- [ ] Campus-Assistent vollständig testen
- [ ] Docker Compose und Kubernetes gegenüberstellen
- [ ] KV-Cache berechnen
- [ ] Requests und Limits anhand des Speicherverbrauchs begründen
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
