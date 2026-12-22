
# Übung 4 – Der Campus-Assistent im Cluster

## Start · Vom leeren Namespace zum laufenden System

Voraussetzungen: Docker mit Compose, `kind`, `kubectl`, Python 3, ein laufender kind-Cluster `cnai`, mindestens etwa 5 GB freier Speicher und ausreichend RAM (Aufgabenblatt: mindestens 8 GB). Der folgende Ablauf verwendet den Namespace `campus`; er setzt voraus, dass dieser Namespace noch nicht existiert. Das Modell und Container-Images werden beim ersten Start heruntergeladen. Die Befehle laufen unter Linux aus dem Repository-Hauptverzeichnis:

```bash
cd uebung_4
# Nur wenn der Cluster noch nicht existiert:
kind create cluster --name cnai
kubectl config use-context kind-cnai
kubectl apply -f k8s/00-namespace.yaml
kubectl config set-context --current --namespace=campus

# Zufälligen Schlüssel lokal erzeugen und nur im Kubernetes-Secret speichern.
CNAI_LLM_KEY="$(python3 -c 'import secrets; print(secrets.token_hex(16))')"
kubectl create secret generic llm-key --from-literal="LLM_API_KEY=$CNAI_LLM_KEY"
unset CNAI_LLM_KEY

# Modell herunterladen und Prüfsumme durch den Job prüfen lassen.
kubectl apply -f k8s/10-modelle.yaml
kubectl wait --for=condition=complete job/modell-download --timeout=30m
kubectl logs job/modell-download

# Gemeinsamen Speicher und Modellserver starten.
kubectl apply -f k8s/30-zustand.yaml -f k8s/20-modell.yaml
kubectl rollout status deployment/zustand --timeout=15m
kubectl exec deployment/zustand -- valkey-cli ping
kubectl rollout status deployment/modell --timeout=15m

# Die versionierten Images bauen und in den kind-Node laden.
docker build -t cnai-campus-mcp:4.1 campus_mcp
docker build -t cnai-app:4.2 app
kind load docker-image cnai-campus-mcp:4.1 cnai-app:4.2 --name cnai

# Konfiguration, MCP-Server und API ausrollen.
kubectl apply -f k8s/40-campus-config.yaml -f k8s/50-campus-mcp.yaml -f k8s/60-campus-api.yaml
kubectl rollout status deployment/campus-mcp --timeout=5m
kubectl rollout status deployment/campus-api --timeout=5m
kubectl get pods
```

Falls der Cluster `cnai` bereits existiert, den Befehl `kind create cluster` auslassen. Falls `campus` und `llm-key` bereits existieren, das vorhandene Secret weiterverwenden; die obige `create secret`-Zeile ist für den ersten Start gedacht. Die 3-GiB-Anforderung des Modellservers und weitere Pods müssen auf dem Node Platz finden. Sind während eines Rollouts die Ressourcen für alte und neue Pods zusammen nicht verfügbar, kann der neue Pod auf `Pending` bleiben; `kubectl describe pod <name>` zeigt den Grund.

**Funktionstest:** In einem Terminal `kubectl port-forward service/campus-api 8001:8001` starten und offen lassen; in einem zweiten Terminal aus `uebung_4` ausführen:

```bash
python3 app/frag.py --health
python3 app/frag.py --sitzung demo "Ist O-108 am 2026-12-25 um 14:00 frei?"
```

Optional den Replika-Test mit dem aktuellen App-Image ausführen:

```bash
kubectl apply -f k8s/70-replika-test.yaml
kubectl wait --for=condition=complete job/replika-test --timeout=15m
kubectl logs job/replika-test
```

Für einen erneuten Test zuerst `kubectl delete job replika-test` ausführen. Der Test verwendet das Modell; ruft es das Buchungswerkzeug nicht auf, kann der Lauf wiederholt werden. Die dokumentierten historischen Vorher- und Nachher-Läufe stehen in Teil 2.



### Start- und Replika-Test mit aktuellem Stand

Am 22.12.2026 wurde der Start in einem frischen, isolierten kind-Cluster `cnai-pruefung` mit neuem Namespace und Secret überprüft. Im ersten Versuch lud der vorgesehene Job das Modell vollständig herunter (2.104.932.768 Byte in 418,6 s) und bestätigte die Prüfsumme. Anschließend überschritt das erstmalige Herunterladen der Container-Images das damalige Fünf-Minuten-Zeitlimit für Valkey; deshalb wurden die Zeitlimits in der Startanleitung auf 15 Minuten erhöht.

Beim zweiten Versuch stockte die Internetverbindung erneut. Für die Fortsetzung wurde die bereits im bestehenden Cluster vorhandene Modelldatei in das isolierte Testvolume kopiert und anhand der vorgegebenen SHA-256-Prüfsumme verifiziert; sie wurde in diesem zweiten Versuch nicht vollständig erneut heruntergeladen. Der Download und die übrigen Startschritte sind damit durch zwei Versuche belegt, nicht durch einen einzigen ununterbrochenen Kaltstart. Im zweiten Versuch wurden Valkey und Modellserver bereit, die Images gebaut und geladen und beide API- sowie MCP-Replikas gestartet. Die Health-Checks meldeten `API: {"status":"ok", ...}` und `MCP: ok`. Der Modell-Pod war nach drei Neustarts schließlich `1/1 Running`; beim Start waren zeitweise Startup-Probes fehlgeschlagen.

Der Replika-Test mit API-Image `4.2` bestand im ursprünglichen und im isolierten Cluster jeweils **8 von 8 Prüfungen**. Der erste Lauf im ursprünglichen Cluster nach dem Neustart scheiterte zunächst an vorübergehend nicht verfügbarer DNS-Auflösung; nach Bereitstellung von CoreDNS und MCP bestand die Wiederholung. Der Testcluster wurde anschließend entfernt und der ursprüngliche Cluster wieder gestartet.

**Replika-Test im bestehenden Cluster, Image 4.2:**

```text
✓ Pods hinter campus-api: {'campus-api-54cdc69b6c-7c46r': 15, 'campus-api-54cdc69b6c-fkblf': 15}
✓ Frage von Pod campus-api-54cdc69b6c-7c46r: Status wartet_auf_bestaetigung {'werkzeug': 'raum_buchen', 'argumente': '{"raum": "O-108", "datum": "2026-11-06", "uhrzeit": "09:45", "name": "Testgruppe 4008"}'}
✓ Sitzung lesen 10-mal: gefunden auf campus-api-54cdc69b6c-7c46r: 4, gefunden auf campus-api-54cdc69b6c-fkblf: 6
    Bestätigung [409] von Pod campus-api-54cdc69b6c-7c46r: Die Sitzung wird gerade bearbeitet (Sperre). Später noch einmal versuchen.
    Bestätigung [200] von Pod campus-api-54cdc69b6c-7c46r: Die Buchung für den Raum O-108 am 2026-11-06 um 09:45 Uhr für die Testgruppe 4008 wurde erfolgreich 
✓ Zwei gleichzeitige Bestätigungen: Statuscodes [200, 409] (erwartet [200, 409])
✓ Werkzeugergebnisse im Checkpoint, 6-mal gelesen: [1, 1, 1, 1, 1, 1] (erwartet jedes Mal 1, None = nicht gefunden)
✓ Buchung in raum_frei sichtbar: 6 von 6 Abfragen
✓ raum_buchen zweimal mit denselben Argumenten: Buchung erfolgreich: O-108 am 2026-11-06 um 09:45 für Testgruppe 4008.
✓ raum_buchen mit anderem Namen: Fehler: O-108 ist am 2026-11-06 um 09:45 bereits belegt (gebucht von Testgruppe 4008). Fre

8 von 8 Prüfungen bestanden.
```

**Replika-Test im isolierten Cluster, Image 4.2:**

```text
✓ Pods hinter campus-api: {'campus-api-54cdc69b6c-nxwmz': 10, 'campus-api-54cdc69b6c-mn854': 20}
✓ Frage von Pod campus-api-54cdc69b6c-mn854: Status wartet_auf_bestaetigung {'werkzeug': 'raum_buchen', 'argumente': '{"raum": "O-108", "datum": "2026-11-06", "uhrzeit": "08:00", "name": "Testgruppe 5007"}'}
✓ Sitzung lesen 10-mal: gefunden auf campus-api-54cdc69b6c-mn854: 8, gefunden auf campus-api-54cdc69b6c-nxwmz: 2
    Bestätigung [409] von Pod campus-api-54cdc69b6c-mn854: Die Sitzung wird gerade bearbeitet (Sperre). Später noch einmal versuchen.
    Bestätigung [200] von Pod campus-api-54cdc69b6c-nxwmz: Die Buchung für den Raum O-108 am 2026-11-06 um 08:00 Uhr für die Testgruppe 5007 wurde erfolgreich 
✓ Zwei gleichzeitige Bestätigungen: Statuscodes [200, 409] (erwartet [200, 409])
✓ Werkzeugergebnisse im Checkpoint, 6-mal gelesen: [1, 1, 1, 1, 1, 1] (erwartet jedes Mal 1, None = nicht gefunden)
✓ Buchung in raum_frei sichtbar: 6 von 6 Abfragen
✓ raum_buchen zweimal mit denselben Argumenten: Buchung erfolgreich: O-108 am 2026-11-06 um 08:00 für Testgruppe 5007.
✓ raum_buchen mit anderem Namen: Fehler: O-108 ist am 2026-11-06 um 08:00 bereits belegt (gebucht von Testgruppe 5007). Fre

8 von 8 Prüfungen bestanden.
```


## Fortschritt und Abnahmecheckliste

### Einrichtung

- [x] Übung 3 nach uebung_4 kopieren
- [x] Starter-Projekt integrieren
- [x] Redis-Abhängigkeiten und .gitignore abschließend prüfen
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
- [ ] Requests und Limits anhand des Speicherverbrauchs begründen
- [x] Reflexionsfrage zur Readiness-Probe beantworten

### Teil 2 – Zustand für mehrere Replikas

- [x] Replika-Test vor Änderungen durchführen und dokumentieren
- [x] MCP-Server mit zwei Replikas testen
- [x] Valkey bereitstellen
- [x] TODO 2a: Sitzungen in Valkey speichern
- [x] TODO 2b: Memory in Valkey speichern
- [x] TODO 2c: Buchungen, Idempotenz und zustandslosen MCP-Server implementieren
- [x] API und MCP-Server auf zwei Replikas skalieren
- [x] Replika-Test nach Änderungen bestehen (8/8)
- [x] Alle Ergebnisse und Reflexionsfragen dokumentieren

### Teil 3 – Ausfälle provozieren

- [x] 3.1: API-Pods löschen
- [x] 3.1: Valkey-Pod löschen
- [x] 3.1: Pod während einer laufenden Anfrage hart löschen
- [x] 3.2: OOMKilled mit 1 GiB provozieren
- [ ] 3.2: Speicherlimit von 2304 MiB unter Last testen
- [x] 3.2: Ursprüngliches Speicherlimit wiederherstellen
- [x] 3.3: Rollout einer neuen App-Version durchführen
- [ ] Alle Experimente und Auswirkungen dokumentieren

### Teil 4 – Performancemessungen

- [x] Kurze Anfrage mit einer Anfrage messen
- [x] Kurze Anfrage mit vier parallelen Anfragen messen
- [x] Echte Agentenanfrage messen
- [x] Echte Agentenanfrage ohne Prompt-Cache messen
- [x] Echte Agentenanfrage mit vier parallelen Anfragen messen
- [x] Messtabelle erstellen
- [x] TTFT, TPOT und Gesamtdurchsatz auswerten
- [x] Prefill-Geschwindigkeit und Prompt-Cache analysieren

### Teil 5 – README und Reflexion

- [x] Vollständige Startanleitung erstellen
- [ ] Ergebnisse aus Teil 1–4 dokumentieren
- [x] Alle vier Reflexionsfragen beantworten

### Zusatz – Autoscaling (abhängig von der Anwesenheit)

- [x] messen/signal.py implementieren
- [x] Messungen mit 1, 4 und 8 parallelen Anfragen durchführen
- [x] Messverlauf als Tabelle oder Diagramm darstellen
- [x] CPU-Auslastung, Warteschlange und TTFT auswerten
- [x] Schwellwert für Autoscaling begründen
- [x] HorizontalPodAutoscaler skizzieren
- [x] Fehlende Cluster-Komponenten erklären
- [x] Ergebnisse im README dokumentieren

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

In Teil 1 prüften Readiness- und Liveness-Probes zunächst den TCP-Port 8000. Im aktuellen Stand rufen beide `GET /health` auf; der Endpunkt prüft bei konfiguriertem `REDIS_URL` auch die Verbindung zu Valkey. Bei einem Valkey-Ausfall können deshalb auch MCP-Container neu gestartet werden.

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


### Aufgaben zu Teil 2

#### 2.1

kubectl scale deployment campus-api --replicas=2
kubectl apply -f k8s/70-replika-test.yaml
kubectl logs -f job/replika-test
deployment.apps/campus-api scaled
job.batch/replika-test created
container "test" in pod "replika-test-2v2sb" is waiting to start: ContainerCreating
✗ Pods hinter campus-api: {'campus-api-7bffb4485-2jcxw': 30}
✓ Frage von Pod campus-api-7bffb4485-2jcxw: Status wartet_auf_bestaetigung {'werkzeug': 'raum_buchen', 'argumente': '{"raum": "O-108", "datum": "2026-11-06", "uhrzeit": "08:00", "name": "Testgruppe 7075"}'}
✗ Sitzung lesen 10-mal: NICHT gefunden auf campus-api-7bffb4485-fchvv: 6, gefunden auf campus-api-7bffb4485-2jcxw: 4
    Bestätigung [409] von Pod campus-api-7bffb4485-fchvv: Die Sitzung wartet auf keine Bestätigung (Status fertig).
    Bestätigung [200] von Pod campus-api-7bffb4485-2jcxw: Der Raum O-108 wurde erfolgreich für die Testgruppe 7075 am 2026-11-06 um 08:00 Uhr gebucht.
✗ Zwei gleichzeitige Bestätigungen: Statuscodes [200, 409] (erwartet [200, 409]), aber Pod campus-api-7bffb4485-fchvv kannte die Sitzung gar nicht
✗ Werkzeugergebnisse im Checkpoint, 6-mal gelesen: [1, None, 1, None, None, None] (erwartet jedes Mal 1, None = nicht gefunden)
✓ Buchung in raum_frei sichtbar: 6 von 6 Abfragen
✗ raum_buchen zweimal mit denselben Argumenten: Fehler: O-108 ist am 2026-11-06 um 08:00 bereits belegt (gebucht von Testgruppe 7075). Fre
✓ raum_buchen mit anderem Namen: Fehler: O-108 ist am 2026-11-06 um 08:00 bereits belegt (gebucht von Testgruppe 7075). Fre

3 von 8 Prüfungen bestanden.


#### Replicas

 kubectl exec deployment/campus-api -- python mcp_werkzeuge.py
Session termination failed: 404
  + Exception Group Traceback (most recent call last):
  |   File "/app/mcp_werkzeuge.py", line 64, in <module>
  |     for w in mcp_werkzeuge():
  |              ^^^^^^^^^^^^^^^
  |   File "/app/mcp_werkzeuge.py", line 46, in mcp_werkzeuge
  |     for tool in asyncio.run(_liste(url)):
  |                 ^^^^^^^^^^^^^^^^^^^^^^^^
  |   File "/usr/local/lib/python3.12/asyncio/runners.py", line 195, in run
  |     return runner.run(main)
  |            ^^^^^^^^^^^^^^^^
  |   File "/usr/local/lib/python3.12/asyncio/runners.py", line 118, in run
  |     return self._loop.run_until_complete(task)
  |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  |   File "/usr/local/lib/python3.12/asyncio/base_events.py", line 691, in run_until_complete
  |     return future.result()
  |            ^^^^^^^^^^^^^^^
  |   File "/app/mcp_werkzeuge.py", line 28, in _liste
  |     async with streamablehttp_client(url) as (lesen, schreiben, _):
  |                ^^^^^^^^^^^^^^^^^^^^^^^^^^
  |   File "/usr/local/lib/python3.12/contextlib.py", line 231, in __aexit__
  |     await self.gen.athrow(value)
  |   File "/usr/local/lib/python3.12/site-packages/mcp/client/streamable_http.py", line 717, in streamablehttp_client
  |     async with streamable_http_client(
  |                ^^^^^^^^^^^^^^^^^^^^^^^
  |   File "/usr/local/lib/python3.12/contextlib.py", line 231, in __aexit__
  |     await self.gen.athrow(value)
  |   File "/usr/local/lib/python3.12/site-packages/mcp/client/streamable_http.py", line 647, in streamable_http_client
  |     async with anyio.create_task_group() as tg:
  |                ^^^^^^^^^^^^^^^^^^^^^^^^^
  |   File "/usr/local/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 871, in __aexit__
  |     raise BaseExceptionGroup(
  | ExceptionGroup: unhandled errors in a TaskGroup (1 sub-exception)
  +-+---------------- 1 ----------------
    | Exception Group Traceback (most recent call last):
    |   File "/usr/local/lib/python3.12/site-packages/mcp/client/streamable_http.py", line 670, in streamable_http_client
    |     yield (
    |   File "/usr/local/lib/python3.12/site-packages/mcp/client/streamable_http.py", line 722, in streamablehttp_client
    |     yield streams
    |   File "/app/mcp_werkzeuge.py", line 29, in _liste
    |     async with ClientSession(lesen, schreiben) as sitzung:
    |                ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    |   File "/usr/local/lib/python3.12/site-packages/mcp/shared/session.py", line 238, in __aexit__
    |     return await self._task_group.__aexit__(exc_type, exc_val, exc_tb)
    |            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    |   File "/usr/local/lib/python3.12/site-packages/anyio/_backends/_asyncio.py", line 871, in __aexit__
    |     raise BaseExceptionGroup(
    | ExceptionGroup: unhandled errors in a TaskGroup (1 sub-exception)
    +-+---------------- 1 ----------------
      | Traceback (most recent call last):
      |   File "/app/mcp_werkzeuge.py", line 31, in _liste
      |     return (await sitzung.list_tools()).tools
      |             ^^^^^^^^^^^^^^^^^^^^^^^^^^
      |   File "/usr/local/lib/python3.12/site-packages/mcp/client/session.py", line 529, in list_tools
      |     result = await self.send_request(
      |              ^^^^^^^^^^^^^^^^^^^^^^^^
      |   File "/usr/local/lib/python3.12/site-packages/mcp/shared/session.py", line 306, in send_request
      |     raise McpError(response_or_error.error)
      | mcp.shared.exceptions.McpError: Session terminated
      +------------------------------------


#### logs
kubectl logs -l app=campus-mcp --tail=20
/usr/local/lib/python3.12/site-packages/pydantic_settings/sources/utils.py:51: IncompleteFieldDefinitionWarning: Field 'lifespan' has an incomplete definition: its annotation contains an unresolved forward reference, so settings sources may fail to correctly resolve its value. Call `model_rebuild()` on the model where the field is defined, once all the referenced types are defined.
  warnings.warn(  # noqa: B028  (called from many sources at differing depths, so no stacklevel is correct)
INFO:     Started server process [1]
INFO:     Waiting for application startup.
StreamableHTTP session manager started
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
Created new transport with session ID: c26e9c318efc45c09d978d530940b3af
INFO:     10.244.0.9:36818 - "POST /mcp HTTP/1.1" 200 OK
INFO:     10.244.0.9:36832 - "POST /mcp HTTP/1.1" 202 Accepted
INFO:     10.244.0.9:53558 - "POST /mcp HTTP/1.1" 200 OK
INFO:     10.244.0.9:53568 - "POST /mcp HTTP/1.1" 202 Accepted
INFO:     10.244.0.9:53582 - "GET /mcp HTTP/1.1" 200 OK
INFO:     10.244.0.9:53598 - "POST /mcp HTTP/1.1" 200 OK
Processing request of type ListToolsRequest
Terminating session: ec52337d1ede47929a96f65043853e52
INFO:     10.244.0.9:53608 - "DELETE /mcp HTTP/1.1" 200 OK
Error in standalone SSE writer
Traceback (most recent call last):
  File "/usr/local/lib/python3.12/site-packages/mcp/server/streamable_http.py", line 720, in standalone_sse_writer
    async for event_message in standalone_stream_reader:
  File "/usr/local/lib/python3.12/site-packages/anyio/abc/_streams.py", line 37, in __anext__
    return await self.receive()
           ^^^^^^^^^^^^^^^^^^^^
  File "/usr/local/lib/python3.12/site-packages/anyio/streams/memory.py", line 141, in receive
    raise ClosedResourceError from None
anyio.ClosedResourceError
INFO:     10.244.0.9:36842 - "GET /mcp HTTP/1.1" 404 Not Found
INFO:     10.244.0.9:36848 - "POST /mcp HTTP/1.1" 404 Not Found
INFO:     10.244.0.9:36864 - "DELETE /mcp HTTP/1.1" 404 Not Found

#### 2.1

1. Welche Prüfungen des Replika-Tests scheitern, und warum? Erklärt jede mit dem Ort, an dem der Zustand gerade liegt.

**antwort**

Nur 3 von 8 Prüfungen wurden bestanden.
- Pods hinter campus-api: Alle 30 Anfragen erreichten denselben Pod. Vermutlich war der zweite Pod noch nicht bereit.
- Sitzung lesen: Die Sitzungen werden als JSON-Dateien im lokalen Dateisystem des jeweiligen API-Pods gespeichert. Der andere Pod kennt die Sitzung nicht.
- Zwei gleichzeitige Bestätigungen: Der zweite Pod liefert zwar den erwarteten Statuscode 409, allerdings nicht aufgrund einer kontrollierten Synchronisation, sondern weil er die Sitzung nicht kennt.
- Werkzeugergebnisse im Checkpoint: Die Checkpoints liegen ebenfalls im lokalen Dateisystem des jeweiligen API-Pods und sind deshalb nicht für beide Replikas verfügbar.
- Wiederholte Buchung mit identischen Argumenten: Die Buchungen liegen in einem Dictionary im Arbeitsspeicher des MCP-Servers. Eine bereits ausgeführte Buchung wird als Konflikt behandelt, statt das vorherige erfolgreiche Ergebnis zurückzugeben. Die Operation ist nicht idempotent.



2. Was meldet der MCP-Server mit zwei Replikas, und warum? Tipp: Das Protokoll Streamable HTTP vergibt eine Sitzungskennung ( Mcp-Session-Id ). Wo liegt diese Sitzung?

**antwort**

Der MCP-Server beziehungsweise Client meldet 404 Not Found und McpError: Session terminated.

Bei Streamable HTTP wird eine MCP-Sitzung erstellt und über die Mcp-Session-Id identifiziert. Der Sitzungszustand liegt jedoch im lokalen Arbeitsspeicher des jeweiligen MCP-Server-Pods.

Leitet der Kubernetes-Service eine Folgeanfrage an den anderen Pod weiter, kennt dieser die Sitzungskennung nicht und antwortet mit HTTP 404.





#### 2.2

Todos wurden umgesetzt


#### 2.3

 kubectl delete job replika-test
kubectl apply -f k8s/70-replika-test.yaml
kubectl logs -f job/replika-test
job.batch "replika-test" deleted from campus namespace
job.batch/replika-test created
container "test" in pod "replika-test-vzjhx" is waiting to start: ContainerCreating
✓ Pods hinter campus-api: {'campus-api-544546588d-bg89w': 15, 'campus-api-544546588d-v5vcp': 15}
✓ Frage von Pod campus-api-544546588d-v5vcp: Status wartet_auf_bestaetigung {'werkzeug': 'raum_buchen', 'argumente': '{"raum": "O-108", "datum": "2026-11-06", "uhrzeit": "08:00", "name": "Testgruppe 1143"}'}
✓ Sitzung lesen 10-mal: gefunden auf campus-api-544546588d-bg89w: 3, gefunden auf campus-api-544546588d-v5vcp: 7
    Bestätigung [409] von Pod campus-api-544546588d-bg89w: Die Sitzung wird gerade bearbeitet (Sperre). Später noch einmal versuchen.
    Bestätigung [200] von Pod campus-api-544546588d-bg89w: Die Buchung für den Raum O-108 am 2026-11-06 um 08:00 Uhr für die Testgruppe 1143 wurde erfolgreich 
✓ Zwei gleichzeitige Bestätigungen: Statuscodes [200, 409] (erwartet [200, 409])
✓ Werkzeugergebnisse im Checkpoint, 6-mal gelesen: [1, 1, 1, 1, 1, 1] (erwartet jedes Mal 1, None = nicht gefunden)
✓ Buchung in raum_frei sichtbar: 6 von 6 Abfragen
✓ raum_buchen zweimal mit denselben Argumenten: Buchung erfolgreich: O-108 am 2026-11-06 um 08:00 für Testgruppe 1143.
✓ raum_buchen mit anderem Namen: Fehler: O-108 ist am 2026-11-06 um 08:00 bereits belegt (gebucht von Testgruppe 1143). Fre

8 von 8 Prüfungen bestanden.



kubectl exec deployment/zustand -- valkey-cli keys '*'
sitzung:replika-1143
buchung:O-108:2026-11-06:08:00


1. Übernehmt die Ausgabe des Replika-Tests vor (2.1) und nach (2.3) ins README und erklärt für jede
Prüfung, welche Änderung sie grün gemacht hat.

**antwort**
Der Test vor den Änderungen steht unter 2.1 (3/8), der Test danach oben (8/8).

| Prüfung | Erklärung |
|---|---|
| Pods hinter `campus-api` | Beide Replikas waren bereit und beantworteten Anfragen; zuvor erreichte die Stichprobe nur einen Pod. |
| Frage wartet auf Bestätigung | Schon vorher erfolgreich: Der Orchestrator hält vor `raum_buchen` an. |
| Sitzung lesen | Der gemeinsame Valkey-Checkpoint ist für beide API-Pods verfügbar. |
| Gleichzeitige Bestätigungen | Die gemeinsame Sperre lässt nur eine Bearbeitung zu; die andere Anfrage erhält 409. |
| Werkzeugergebnis im Checkpoint | Der aktualisierte Verlauf wird in Valkey gespeichert und ist auf beiden Pods lesbar. |
| Buchung sichtbar | Schon vorher bei einem MCP-Pod erfolgreich; nun lesen beide Replikas aus Valkey. |
| Dieselbe Buchung wiederholen | Derselbe Name für denselben Slot wird als Erfolg bestätigt. |
| Anderer Name | Ein belegter Slot bleibt für andere Namen gesperrt; `SET ... NX` verhindert parallele Doppelvergabe. |

2. api.py nimmt vor jeder Aktion eine Sperre aus speicher.py ( SET sperre:<id> … NX EX 180 ). Wozu?
Beschreibt, was ohne Sperre passiert, wenn dieselbe Bestätigung gleichzeitig bei beiden Replikas
ankommt (Doppelklick, Retry). Warum verfällt die Sperre nach 180 Sekunden von selbst?

**antwort**

Die Sperre verhindert, dass zwei API-Pods dieselbe Sitzung gleichzeitig bearbeiten. Ohne sie könnten beide dieselbe wartende Bestätigung laden, das Werkzeug ausführen und konkurrierende Checkpoints schreiben. `NX` vergibt die Sperre nur, wenn sie noch nicht existiert. Nach 180 Sekunden verfällt sie, damit ein abgestürzter Pod die Sitzung nicht dauerhaft blockiert. Dauert eine Aktion länger, kann die Sperre allerdings während der Bearbeitung ablaufen.

3. Warum ist „derselbe Name, derselbe Slot“ als Erfolg eine brauchbare Idempotenz, und wo stößt sie an
Grenzen? Wie würde ein Idempotenzschlüssel aus der tool_call_id das lösen?

**antwort**

Bei einem Retry bestätigt „derselbe Name, derselbe Slot“ die vorhandene Buchung, ohne eine zweite anzulegen. Das unterscheidet aber keinen Retry von einem unabhängigen Auftrag mit denselben Angaben; gleiche Namen müssen nicht dieselbe Person bezeichnen. Ein stabiler Idempotenzschlüssel aus der `tool_call_id` würde denselben Werkzeugaufruf über Wiederholungen hinweg identifizieren. Der Server müsste Schlüssel, Anfrage und Ergebnis dauerhaft und atomar speichern und bei Wiederholung dasselbe Ergebnis zurückgeben. Unabhängige Aufrufe benötigen unterschiedliche IDs; dieselbe ID mit anderen Parametern muss zurückgewiesen werden.

4. Statt Valkey hätte man sitzungen/ auch auf ein gemeinsames PVC legen können. Warum funktioniert
das in kind mit ReadWriteOnce , aber nicht in einem Cluster mit mehreren Nodes?


**antwort**

`ReadWriteOnce` erlaubt den schreibenden Zugriff von einem einzelnen Node, nicht nur von einem einzelnen Pod. In kind liegen beide Pods auf demselben Node und können daher dasselbe Volume einbinden. Auf mehreren Nodes lässt sich ein solches Volume normalerweise nicht gleichzeitig auf mehreren Nodes schreibbar mounten; dafür wäre ein Storage-Treiber mit `ReadWriteMany` nötig. Ein gemeinsames Dateisystem allein löst außerdem keine konkurrierenden Schreibzugriffe oder Sitzungssperren.


## Teil 3

### Aufgaben zu Teil 3

#### 3.1

#### 3.1.1

**Aufgabe:** Bringt eine Sitzung in den Zustand `wartet_auf_bestaetigung`. Löscht beide API-Pods und bestätigt erst danach. Wiederholt das mit dem Valkey-Pod. Was ist danach noch da, und warum?

**API-Pods löschen:** Eine Sitzung wurde angelegt und wartete auf Bestätigung. Anschließend wurden beide API-Pods gelöscht und nach dem Neustart wurde die Buchung bestätigt.

```text
$ python3 app/frag.py --sitzung test4 "Buche O-108 am 2026-12-25 um 14:00 für Lerngruppe Test4."
[200] Pod campus-api-544546588d-7mlf9 · Version 1.0 · 20.56 s · 1 Modellaufrufe gesamt
  ⏸ wartet auf Bestätigung: raum_buchen({"raum": "O-108", "datum": "2026-12-25", "uhrzeit": "14:00", "name": "Test4"})
    weiter mit --bestaetigen oder --ablehnen
  Sitzung test4 · wartet_auf_bestaetigung

$ kubectl delete pod -l app=campus-api
pod "campus-api-544546588d-7mlf9" deleted from campus namespace
pod "campus-api-544546588d-rfzsl" deleted from campus namespace
$ kubectl rollout status deployment/campus-api
Waiting for deployment "campus-api" rollout to finish: 0 of 2 updated replicas are available...
Waiting for deployment "campus-api" rollout to finish: 1 of 2 updated replicas are available...
deployment "campus-api" successfully rolled out

$ python3 app/frag.py --sitzung test4 --bestaetigen
Verbindung abgebrochen (RemoteDisconnected: Remote end closed connection without response). Ist der Pod neu gestartet?
$ python3 app/frag.py --sitzung test4 --bestaetigen
[200] Pod campus-api-544546588d-vbw6b · Version 1.0 · 16.58 s · 2 Modellaufrufe gesamt
  → raum_buchen({'raum': 'O-108', 'datum': '2026-12-25', 'uhrzeit': '14:00', 'name': 'Test4'})
  ← Buchung erfolgreich: O-108 am 2026-12-25 um 14:00 für Test4.

Die Buchung für O-108 am 2026-12-25 um 14:00 für die Lerngruppe Test4 wurde erfolgreich gemacht.
  Sitzung test4 · fertig
```

Die wartende Sitzung überstand den Neustart, weil ihr Checkpoint in Valkey lag. Der erste Bestätigungsversuch brach an der Verbindung ab; der nächste war erfolgreich. Für diesen ursprünglichen Lauf liegt keine Beobachterausgabe vor; der Wiederholungsversuch mit Beobachter steht unten.

**Valkey-Pod löschen:**

```text
$ python3 app/frag.py --sitzung test5 "Buche O-108 am 2026-12-25 um 15:45 für Lerngruppe Test5."
[200] Pod campus-api-544546588d-vbw6b · Version 1.0 · 37.41 s · 1 Modellaufrufe gesamt
  ⏸ wartet auf Bestätigung: raum_buchen({"raum": "O-108", "datum": "2026-12-25", "uhrzeit": "15:45", "name": "Test5"})
    weiter mit --bestaetigen oder --ablehnen
  Sitzung test5 · wartet_auf_bestaetigung

$ kubectl delete pod -l app=zustand
pod "zustand-88578c5f5-b8g8j" deleted from campus namespace
$ kubectl rollout status deployment/zustand
deployment "zustand" successfully rolled out
$ kubectl rollout status deployment/campus-api
deployment "campus-api" successfully rolled out

$ python3 app/frag.py --sitzung test5 --bestaetigen
[200] Pod campus-api-544546588d-vbw6b · Version 1.0 · 17.79 s · 2 Modellaufrufe gesamt
  → raum_buchen({'raum': 'O-108', 'datum': '2026-12-25', 'uhrzeit': '15:45', 'name': 'Test5'})
  ← Buchung erfolgreich: O-108 am 2026-12-25 um 15:45 für Test5.

Die Buchung für O-108 am 25. Dezember 2026 um 15:45 für die Lerngruppe Test5 wurde erfolgreich erstellt.
  Sitzung test5 · fertig
```

Die wartende Sitzung war auch nach dem Neustart von Valkey vorhanden und konnte bestätigt werden. Valkey schreibt seine Änderungen per Append-only-Datei auf das PVC und lädt sie beim Neustart wieder. Der API-Pod blieb bestehen, daher musste die Portweiterleitung nicht neu gestartet werden. Für diesen ursprünglichen Lauf liegt keine Beobachterausgabe vor; der Wiederholungsversuch mit Beobachter steht unten.


**Wiederholung mit Beobachter am 22.12.2026:** Beide Sitzungen warteten vor dem jeweiligen Neustart auf `raum_buchen`. Der Beobachter fragte 180 Sekunden lang den API-Endpunkt `/health` über den Service ab; dieser Endpunkt prüft nicht selbst die Valkey-Verbindung.

API-Pods: Die Sitzung `beob-api-311` wartete auf die Buchung von O-108 am 08.01.2027 um 11:30 für `BeobApi`. Beide API-Pods wurden mit `kubectl delete pod -l app=campus-api` gelöscht und das Deployment wurde wieder bereit. Der Beobachter meldete:

```text
   0.0 s  neuer Pod antwortet: campus-api-54cdc69b6c-7c46r (Version 1.1)
   0.0 s  [200] Version 1.1
   0.5 s  neuer Pod antwortet: campus-api-54cdc69b6c-fkblf (Version 1.1)
   7.7 s  FEHLER URLError: <urlopen error [Errno 111] Connection refused>
  11.7 s  FEHLER URLError: <urlopen error timed out>
  12.2 s  FEHLER URLError: <urlopen error [Errno 111] Connection refused>
  15.3 s  neuer Pod antwortet: campus-api-54cdc69b6c-rx52q (Version 1.1)
  15.3 s  [200] Version 1.1
  16.8 s  neuer Pod antwortet: campus-api-54cdc69b6c-7dpf5 (Version 1.1)

Abfragen: {'ok': 324, 'Fehler': 9} · Pods gesehen: 4
pod "beobachten-api311" deleted from campus namespace
```

Nach dem Neustart wurde die Sitzung bestätigt:

```text
$ python3 app/frag.py --url http://127.0.0.1:18004 --sitzung beob-api-311 --bestaetigen
[200] Pod campus-api-54cdc69b6c-7dpf5 · Version 1.1 · 19.99 s · 2 Modellaufrufe gesamt
  → raum_buchen({'raum': 'O-108', 'datum': '2027-01-08', 'uhrzeit': '11:30', 'name': 'BeobApi'})
  ← Buchung erfolgreich: O-108 am 2027-01-08 um 11:30 für BeobApi.

Die Buchung für O-108 am 2027-01-08 um 11:30 für die Lerngruppe BeobApi wurde erfolgreich gestellt.

  Sitzung beob-api-311 · fertig
```

Valkey-Pod: Die Sitzung `beob-valkey-311` wartete auf die Buchung von O-108 am 08.01.2027 um 15:45 für `BeobValkey`. Der Valkey-Pod wurde mit `kubectl delete pod -l app=zustand` gelöscht; danach meldeten Valkey-, API- und MCP-Deployment einen erfolgreichen Rollout. Der Beobachter meldete:

```text
   0.1 s  neuer Pod antwortet: campus-api-54cdc69b6c-rx52q (Version 1.1)
   0.1 s  [200] Version 1.1
   0.6 s  neuer Pod antwortet: campus-api-54cdc69b6c-7dpf5 (Version 1.1)

Abfragen: {'ok': 345} · Pods gesehen: 2
pod "beobachten-valkey311" deleted from campus namespace
```

Nach dem Neustart wurde die Sitzung bestätigt:

```text
$ python3 app/frag.py --url http://127.0.0.1:18004 --sitzung beob-valkey-311 --bestaetigen
[200] Pod campus-api-54cdc69b6c-7dpf5 · Version 1.1 · 19.48 s · 2 Modellaufrufe gesamt
  → raum_buchen({'raum': 'O-108', 'datum': '2027-01-08', 'uhrzeit': '15:45', 'name': 'BeobValkey'})
  ← Buchung erfolgreich: O-108 am 2027-01-08 um 15:45 für BeobValkey.

Die Buchung für O-108 am 2027-01-08 um 15:45 für die Lerngruppe BeobValkey wurde erfolgreich gestellt.

  Sitzung beob-valkey-311 · fertig
```

Beim Löschen beider API-Pods beobachtete der Client des Health-Checks neun Fehler und anschließend Antworten der neuen Pods; die wartende Sitzung blieb in Valkey erhalten. Beim Valkey-Neustart beobachtete `/health` keine Fehler, und die Sitzung konnte nach Wiederherstellung des Speichers bestätigt werden. Da `/health` Valkey nicht prüft und nur zweimal pro Sekunde abfragt, belegt dies keine ununterbrochene Verfügbarkeit modell- oder speicherabhängiger Anfragen während des Neustarts.

#### 3.1.2

**Aufgabe:** Stellt eine neue Frage und löscht den bearbeitenden Pod während der Anfrage hart. Was bekommt der Client zurück? Was steht danach im Checkpoint, was passiert bei sofortiger weiterer Nutzung und was nach drei Minuten mit `--fortsetzen`? Erklärt das anhand von Sperre und Checkpoint.

Für die neue Sitzung `codex31` wurde eine Mensa-Anfrage direkt an den API-Pod `campus-api-544546588d-mxk4n` geschickt. Sobald die Sitzungssperre gesetzt war, wurde dieser Pod mit `--grace-period=0 --force` gelöscht.

```text
Sperre vor Löschung: 179 Sekunden
$ kubectl delete pod campus-api-544546588d-mxk4n --grace-period=0 --force
pod "campus-api-544546588d-mxk4n" force deleted from campus namespace

Verbindung abgebrochen (RemoteDisconnected: Remote end closed connection without response). Ist der Pod neu gestartet?
$ kubectl exec deployment/zustand -- valkey-cli ttl sperre:codex31
175

$ python3 app/frag.py --url http://localhost:18002 --sitzung codex31 --verlauf
{"fehler": "Diese Sitzung gibt es nicht.", "pod": "campus-api-544546588d-vbw6b", "version": "1.0"}
$ python3 app/frag.py --url http://localhost:18002 --sitzung codex31 "Und morgen?"
[409] Pod campus-api-544546588d-vbw6b · Version 1.0
  Fehler: Die Sitzung wird gerade bearbeitet (Sperre). Später noch einmal versuchen.
$ kubectl exec deployment/zustand -- valkey-cli ttl sperre:codex31
155

Nach Ablauf der Sperre:
Sperre nach Ablauf: -2
$ python3 app/frag.py --url http://localhost:18002 --sitzung codex31 --fortsetzen
[409] Pod campus-api-544546588d-vbw6b · Version 1.0
  Fehler: Nichts fortzusetzen (Status fertig).
  Sitzung codex31 · fertig
$ python3 app/frag.py --url http://localhost:18002 --sitzung codex31 --verlauf
{"fehler": "Diese Sitzung gibt es nicht.", "pod": "campus-api-544546588d-vbw6b", "version": "1.0"}
```

**Beobachter während des Ausfalls:**

```text
   0.0 s  neuer Pod antwortet: campus-api-544546588d-mxk4n (Version 1.0)
   0.0 s  [200] Version 1.0
   0.5 s  neuer Pod antwortet: campus-api-544546588d-vbw6b (Version 1.0)
  10.2 s  FEHLER URLError: <urlopen error [Errno 111] Connection refused>
  10.7 s  [200] Version 1.0
  16.9 s  neuer Pod antwortet: campus-api-544546588d-6jkx8 (Version 1.0)

Abfragen: {'ok': 353, 'Fehler': 1} · Pods gesehen: 3
```

Der Client verlor seine laufende Anfrage; der Beobachter sah einen kurzen Verbindungsfehler. Für diese neue Sitzung war zum Löschzeitpunkt offenbar noch kein Checkpoint gespeichert, weshalb kein Verlauf gefunden wurde. Die Sperre blieb nach dem harten Abbruch bis zum Ablauf bestehen und verhinderte zunächst einen weiteren Zugriff. Danach war sie verschwunden (`TTL -2`); da kein fortsetzbarer Checkpoint existierte, meldete `--fortsetzen` Status 409. Dieses Ergebnis gilt für den beobachteten Abbruchzeitpunkt.



#### **3.2 – OOMKilled**

**1. Speicherlimit 1 GiB**

Beim Rolling Update blieb der neue Pod zunächst `Pending`:
`FailedScheduling: 0/1 nodes are available: 1 Insufficient cpu`.
Der alte Pod lief weiter. Nach kurzzeitigem Herunterskalieren
und erneutem Start wurde der neue Pod wegen Speichermangels
beendet:

```text
modell-f8d56d595-srqmm    0/1    Running            0
modell-f8d56d595-srqmm    0/1    OOMKilled          0
modell-f8d56d595-srqmm    0/1    Running            1
modell-f8d56d595-srqmm    0/1    OOMKilled          1
modell-f8d56d595-srqmm    0/1    CrashLoopBackOff   1
```

**2. Speicherlimit 2304 MiB**

Auf dem ersten Rechner (ThinkPad T570, Intel i5-7300U,
7,6 GiB RAM mit Swap) dauerte der erste Warmlauf bereits
178,25 Sekunden. Der Warmlauf des zweiten Lasttests war
auch nach 180 Sekunden nicht abgeschlossen. Deshalb
wurden die Lasttests auf einem zweiten Rechner fortgesetzt.

Mit Request und Limit `2304Mi` konnte der Model Server
erfolgreich gestartet werden. Da die Lasttests auf dem
ersten Rechner wegen langer Laufzeiten abgebrochen werden
mussten, wurden sie auf dem zweiten Rechner durchgeführt.

| Zeitpunkt | anon (Byte) | file (Byte) |
|---|---:|---:|
| Vor dem Lasttest | 1990307840 | 409165824 |
| Während des Lasttests | 2296348672 | 106745856 |

Der anonyme Speicher stieg um rund 292 MiB, während
dateibasierter Cache freigegeben wurde.

Der erste Lasttest wurde mit folgenden Parametern durchgeführt:

```text
--anfrage anfrage.json -n 4 --ohne-cache -r 2
```

Der Warmlauf wurde nach 55,85 Sekunden abgeschlossen.
Die TTFT betrug 39,413 Sekunden.

Ergebnisse der vollständigen Messung:

| Kennzahl | p50 | p90 |
|---|---:|---:|
| TTFT [s] | 125,965 | 134,640 |
| TPOT [ms/Token] | 636,8 | 668,1 |
| Gesamtzeit [s] | 148,45 | 158,30 |

- Erfolgreiche Anfragen: 8
- Generierte Token: 264
- Messzeit: 300,24 s
- Gesamtdurchsatz: 0,9 Token/s
- Prompt-Token pro Anfrage: 1591
- Token aus dem Prompt-Cache: 0

Beim anschließenden Lasttest mit

```text
-n 8 -r 1 --max-tokens 256
```

wurde der Model Server bereits während des Warmlaufs
wegen Speichermangels beendet.

Ausgabe des Clients:

```text
http.client.RemoteDisconnected:
Remote end closed connection without response
```

Beobachtung des Pods:

```text
modell-cf4fdbc7c-fgjvh    0/1    OOMKilled    0
modell-cf4fdbc7c-fgjvh    0/1    Running      1
modell-cf4fdbc7c-fgjvh    1/1    Running      1
```

Ausgabe von `kubectl describe pod`:

```text
Last State:     Terminated
Reason:         OOMKilled
Exit Code:      137
Restart Count:  1
Limits:
  memory: 2304Mi
Requests:
  memory: 2304Mi
```

Der Container lief vor dem OOMKilled 13 Minuten und
48 Sekunden. Kubernetes startete den Container anschließend
automatisch neu, sodass dieser wieder verfügbar war.

Die acht parallelen Anfragen des zweiten Lasttests wurden
nicht mehr erreicht, da bereits der Warmlauf scheiterte.

**3. Erklärung und Wiederherstellung**

Auch bei mmap werden tatsächlich genutzte Dateiseiten
dem Speicherverbrauch des Containers zugerechnet.
Zusätzlich benötigt der Model Server Speicher für den
KV-Cache, Berechnungspuffer und die Laufzeitumgebung.

Deshalb scheitert der Start mit 1 GiB.

Bei 2304 MiB war der Start möglich. Unter Last stieg
jedoch der anonyme Speicherverbrauch an. Zunächst konnte
dateibasierter Cache freigegeben werden. Beim weiteren
Lastversuch reichte der verfügbare Speicher schließlich
nicht mehr aus und der Container wurde mit OOMKilled beendet.

Während des Ausfalls erhielt der Messclient keine Antwort,
sondern einen Verbindungsabbruch. Kubernetes stellte
den Model Server durch einen automatischen Neustart wieder her.

Der API-Beobachter verzeichnete während der Umstellung
auf 2304 MiB insgesamt 357 erfolgreiche Health-Abfragen
und erkannte beide API-Replikas. Während des späteren
OOMKilled lief der Beobachter nicht mehr.

Anschließend wurden die ursprünglichen Speicherwerte
(requests: 3Gi, limits: 4Gi) wiederhergestellt.
Alle Deployments waren danach wieder vollständig verfügbar.

#### **3.3**

**Aufgabe:** Wann antworten welche Versionen, gab es Fehler, und wurde die laufende Frage beantwortet? Welche Rolle spielen Readiness-Probe, `maxSurge`, `maxUnavailable` und `terminationGracePeriodSeconds`?

In `app/api.py` wurde `VERSION = "1.1"` gesetzt und das Image `cnai-app:4.2` gebaut und in kind geladen. Der Beobachter startete eine echte Mensa-Frage; während sie lief, wurde `kubectl set image deployment/campus-api api=cnai-app:4.2` ausgeführt.

**Auszug aus der Beobachterausgabe:**

```text
   0.0 s  Frage gestartet (Sitzung beobachten-1797889632)
   0.2 s  neuer Pod antwortet: campus-api-544546588d-6jkx8 (Version 1.0)
   0.2 s  [200] Version 1.0
   1.2 s  neuer Pod antwortet: campus-api-544546588d-vbw6b (Version 1.0)
  29.4 s  FEHLER URLError: <urlopen error [Errno 111] Connection refused>
  30.0 s  neuer Pod antwortet: campus-api-54cdc69b6c-fkblf (Version 1.1)
  30.1 s  [200] Version 1.1
  31.1 s  FEHLER URLError: <urlopen error [Errno 111] Connection refused>
  32.8 s  [200] Version 1.0
  34.0 s  [200] Version 1.1
  ...
 177.7 s  [200] Version 1.0
 178.9 s  [200] Version 1.1

Abfragen: {'ok': 319, 'Fehler': 4} · Pods gesehen: 3
```

Der Beobachter meldete innerhalb seiner 180 Sekunden keine abgeschlossene Frage. Eine spätere Abfrage des Valkey-Schlüssels für diese Sitzung lieferte keinen gespeicherten Checkpoint. Damit ist eine erfolgreiche Beantwortung dieses Versuchs nicht belegt; aus dem fehlenden Log allein lässt sich der genaue Abbruchpunkt nicht bestimmen.

Der erste `rollout status` lief in sein Zeitlimit. Eine spätere Kontrolle meldete `deployment "campus-api" successfully rolled out`; beide neuen Pods waren `1/1 Running`. Die Kubernetes-Ereignisse zeigten zeitweise fehlgeschlagene Readiness- und Liveness-Probes mit `connection refused`. Die neuen Container hatten jeweils einen Neustart. Die genaue Ursache der vier beobachteten Verbindungsfehler wurde nicht eindeutig festgestellt.

Die Readiness-Probe `/bereit` soll verhindern, dass nicht bereite Pods regulären Service-Traffic erhalten. `maxSurge: 1` erlaubt einen zusätzlichen Pod während des Austauschs; `maxUnavailable: 0` soll die gewünschte Zahl verfügbarer Pods beim geplanten Update erhalten. `terminationGracePeriodSeconds: 180` gibt einem beendeten Pod Zeit, laufende Anfragen abzuschließen. Diese Einstellungen garantieren jedoch weder bei Probe-Fehlern noch bei langsamen oder länger als die Frist laufenden Anfragen einen fehlerfreien Verlauf. Hier traten trotz dieser Einstellungen Fehler auf.

**Hinweis:** Der Rollout wurde wie im Aufgabenblatt mit `kubectl set image` durchgeführt. Anschließend wurden die Manifeste für API und Replika-Test ebenfalls auf Image `4.2` aktualisiert.


## Teil 4 · Den eigenen Model Server messen

#### **4.1 · Messungen**

**Umgebung:** ThinkPad T570, Intel Core i5-7300U, 4 logische CPUs, 7,6 GiB RAM; Netzbetrieb. Parallel liefen unter anderem VS Code, GNOME, Docker/kind, Kubernetes, zwei API- und zwei MCP-Replikas sowie Valkey. Der Modellserver lief mit Qwen2.5-3B-Instruct Q4_K_M, 4 Slots, Request 3 GiB und Limit 4 GiB. Messung am 21.12.2026 über `kubectl port-forward`; `LLM_API_KEY` wurde als Umgebungsvariable gesetzt. Die Agentenanfrage wurde mit `erste_anfrage.py` erzeugt. Die Messzeit umfasst die Runden ohne Warmlauf.

| Messung | TTFT p50 / p90 (s) | TPOT p50 / p90 (ms/Token) | Gesamtdurchsatz (Output-Token/s) | Prompt-Token | Davon Cache |
|---|---:|---:|---:|---:|---:|
| Kurze Frage, 1 parallel | 2,077 / 2,176 | 190,5 / 193,8 | 4,8 | 67 | 32 |
| Kurze Frage, 4 parallel | 11,330 / 15,447 | 500,9 / 571,3 | 6,9 | 67–68 | 0–32 |
| Agentenanfrage, 1 parallel, Cache | 4,820 / 5,204 | 132,5 / 132,7 | 3,5 | 1.591 | 1.575 |
| Agentenanfrage, 1 parallel, ohne Cache | 109,768 / 118,141 | 139,5 / 146,8 | 0,3 | 1.591 | 0 |
| Agentenanfrage, 4 parallel, Cache | 16,466 / 372,319 | 377,1 / 388,5 | 0,9 | 1.591–1.592 | 3–1.575 |

Die Zahlen stammen vom Messskript; Token-Zählung über `usage` des Servers. Der Durchsatz zählt nur Output-Token und umfasst die gesamte Messzeit. Bei nur zwei beziehungsweise drei Runden sind insbesondere die p90-Werte grobe Schätzungen.

**Originalausgaben der fünf Messungen:**

1. Kurze Frage, eine Anfrage

```text
Server: http://localhost:18080   Modell: (nicht angegeben)
1 parallel x 3 Runden, max_tokens 128, Temperatur 0.0
Warmlauf (nicht gezählt): TTFT 5.211 s, 128 Token in 30.88 s
  Runde 1: 1 Anfrage(n), 128 Token in 26.39 s
  Runde 2: 1 Anfrage(n), 128 Token in 26.79 s
  Runde 3: 1 Anfrage(n), 128 Token in 26.15 s

Kennzahl                   p50       p90    Mittel       Max
TTFT [s]                 2.077     2.176     2.114     2.201
TPOT [ms/Token]          190.5     193.8     191.6     194.6
Gesamtzeit [s]           26.39     26.71     26.44     26.79
Output-Token               128       128       128       128
Token/s je Anfrage         4.9       4.9       4.8       4.9

Anfragen: 3   Output-Token: 384   Messzeit: 79.33 s
Gesamtdurchsatz: 4.8 Token/s
Token gezählt über: usage vom Server
Prompt-Token je Anfrage: 67 bis 67, davon aus dem Cache: 32 bis 32
Prefill auf dem Server (timings.prompt_ms) p50: 2.051 s
```

2. Kurze Frage, vier parallel

```text
Server: http://localhost:18080   Modell: (nicht angegeben)
4 parallel x 3 Runden, max_tokens 128, Temperatur 0.0
Warmlauf (nicht gezählt): TTFT 2.293 s, 128 Token in 28.79 s
  Runde 1: 4 Anfrage(n), 512 Token in 79.07 s
  Runde 2: 4 Anfrage(n), 512 Token in 83.90 s
  Runde 3: 4 Anfrage(n), 512 Token in 59.90 s

Kennzahl                   p50       p90    Mittel       Max
TTFT [s]                11.330    15.447    11.503    15.447
TPOT [ms/Token]          500.9     571.3     494.3     571.4
Gesamtzeit [s]           79.06     83.89     74.28     83.90
Output-Token               128       128       128       128
Token/s je Anfrage         1.6       2.1       1.8       2.1

Anfragen: 12   Output-Token: 1536   Messzeit: 222.86 s
Gesamtdurchsatz: 6.9 Token/s
Token gezählt über: usage vom Server
Prompt-Token je Anfrage: 67 bis 68, davon aus dem Cache: 0 bis 32
Prefill auf dem Server (timings.prompt_ms) p50: 11.272 s
```

3. Agentenanfrage mit Cache

```text
Server: http://localhost:18080   Modell: (nicht angegeben)
1 parallel x 3 Runden, max_tokens 64, Temperatur 0.0, Anfrage aus /tmp/cnai-teil4/anfrage.json
Warmlauf (nicht gezählt): TTFT 4.989 s, 33 Token in 9.50 s
  Runde 1: 1 Anfrage(n), 33 Token in 8.67 s
  Runde 2: 1 Anfrage(n), 33 Token in 9.95 s
  Runde 3: 1 Anfrage(n), 33 Token in 9.57 s

Runde   TTFT s  TPOT ms  Gesamt s  Token  Token/s  Prompt  Cache
    1    4.153    128.5      8.67     33      3.8    1591   1575
    2    5.301    132.7      9.95     33      3.3    1591   1575
    3    4.820    132.5      9.57     33      3.4    1591   1575

Kennzahl                   p50       p90    Mittel       Max
TTFT [s]                 4.820     5.204     4.758     5.301
TPOT [ms/Token]          132.5     132.7     131.2     132.7
Gesamtzeit [s]            9.57      9.88      9.40      9.95
Output-Token                33        33        33        33
Token/s je Anfrage         3.4       3.7       3.5       3.8

Anfragen: 3   Output-Token: 99   Messzeit: 28.19 s
Gesamtdurchsatz: 3.5 Token/s
Token gezählt über: usage vom Server
Prompt-Token je Anfrage: 1591 bis 1591, davon aus dem Cache: 1575 bis 1575
Prefill auf dem Server (timings.prompt_ms) p50: 1.498 s
```

4. Agentenanfrage ohne Cache

```text
Server: http://localhost:18080   Modell: (nicht angegeben)
1 parallel x 2 Runden, max_tokens 64, Temperatur 0.0, Anfrage aus /tmp/cnai-teil4/anfrage.json, ohne Prompt-Cache
Warmlauf (nicht gezählt): TTFT 106.584 s, 33 Token in 111.43 s
  Runde 1: 1 Anfrage(n), 33 Token in 103.89 s
  Runde 2: 1 Anfrage(n), 33 Token in 125.57 s

Runde   TTFT s  TPOT ms  Gesamt s  Token  Token/s  Prompt  Cache
    1   99.303    130.4    103.89     33      0.3    1591      0
    2  120.234    148.6    125.57     33      0.3    1591      0

Kennzahl                   p50       p90    Mittel       Max
TTFT [s]               109.768   118.141   109.768   120.234
TPOT [ms/Token]          139.5     146.8     139.5     148.6
Gesamtzeit [s]          114.73    123.40    114.73    125.57
Output-Token                33        33        33        33
Token/s je Anfrage         0.3       0.3       0.3       0.3

Anfragen: 2   Output-Token: 66   Messzeit: 229.46 s
Gesamtdurchsatz: 0.3 Token/s
Token gezählt über: usage vom Server
Prompt-Token je Anfrage: 1591 bis 1591, davon aus dem Cache: 0 bis 0
Prefill auf dem Server (timings.prompt_ms) p50: 106.672 s
```

5. Agentenanfrage, vier parallel

```text
Server: http://localhost:18080   Modell: (nicht angegeben)
4 parallel x 3 Runden, max_tokens 64, Temperatur 0.0, Anfrage aus /tmp/cnai-teil4/anfrage.json
Warmlauf (nicht gezählt): TTFT 5.622 s, 33 Token in 10.58 s
  Runde 1: 4 Anfrage(n), 132 Token in 385.80 s
  Runde 2: 4 Anfrage(n), 132 Token in 29.86 s
  Runde 3: 4 Anfrage(n), 132 Token in 31.33 s

Runde   TTFT s  TPOT ms  Gesamt s  Token  Token/s  Prompt  Cache
    1  373.127    370.1    385.79     33      0.1    1591      3
    1  372.384    375.1    385.50     33      0.1    1591      3
    1  371.741    374.0    384.96     33      0.1    1591      3
    1  371.153    374.3    384.39     33      0.1    1591   1575
    2   16.464    377.0     29.86     33      1.1    1591   1575
    2   16.467    377.1     29.86     33      1.1    1591   1575
    2   16.467    377.1     29.86     33      1.1    1591   1575
    2   16.466    377.1     29.85     33      1.1    1591   1575
    3   15.868    388.5     31.32     33      1.1    1592   1575
    3   15.873    388.6     31.33     33      1.1    1592   1575
    3   15.873    388.4     31.33     33      1.1    1592   1575
    3   15.874    388.3     31.33     33      1.1    1592   1575

Kennzahl                   p50       p90    Mittel       Max
TTFT [s]                16.466   372.319   134.813   373.127
TPOT [ms/Token]          377.1     388.5     379.6     388.6
Gesamtzeit [s]           31.33    385.45    148.78    385.79
Output-Token                33        33        33        33
Token/s je Anfrage         1.1       1.1       0.7       1.1

Anfragen: 12   Output-Token: 396   Messzeit: 446.99 s
Gesamtdurchsatz: 0.9 Token/s
Token gezählt über: usage vom Server
Prompt-Token je Anfrage: 1591 bis 1592, davon aus dem Cache: 3 bis 1575
Prefill auf dem Server (timings.prompt_ms) p50: 7.406 s
```

#### **4.2 · Eine gegen vier parallele Anfragen**

Bei der kurzen Frage steigt TTFT p50 von 2,077 auf 11,330 s und TPOT p50 von 190,5 auf 500,9 ms/Token. Der Gesamtdurchsatz steigt von 4,8 auf 6,9 Token/s: gemeinsames Verarbeiten verbessert hier den Gesamtdurchsatz, während die einzelne Anfrage länger wartet und langsamer Token erhält.

Bei der Agentenanfrage mit Cache steigt TTFT p50 von 4,820 auf 16,466 s und TPOT p50 von 132,5 auf 377,1 ms/Token. Der Gesamtdurchsatz **sinkt** in diesem Lauf von 3,5 auf 0,9 Token/s. Die vierfache Messung enthält eine sehr langsame erste Runde: 385,80 s gegenüber 29,86 und 31,33 s in den folgenden Runden. Drei der vier Anfragen in Runde 1 hatten nur 3 Cache-Token, später hatten alle 1.575. Der lange Prompt musste anfangs in diesen Slots fast vollständig verarbeitet werden; das belastete auch die parallel laufende Anfrage mit 1.575 Cache-Token. Die TTFT der vier Anfragen in Runde 1 lag zwischen 371 und 373 s. Das erklärt den hohen p90 und den über alle drei Runden gemittelten niedrigen Durchsatz; spätere warme Runden sind schneller. Die unterschiedliche Laufzeit kann zusätzlich von gemeinsam genutzten Ressourcen und Last beeinflusst sein.

#### **4.3 · Prefill und Prompt-Cache**

Das Skript meldet für die einzelne Agentenanfrage den serverseitigen Prefill `timings.prompt_ms` als p50: **1,498 s mit Cache**, **106,672 s ohne Cache**. Die TTFT ist nicht identisch mit der Prefill-Zeit: Sie enthält zusätzlich unter anderem Wartezeit und weitere Verarbeitung bis zum ersten ausgegebenen Token.

- Mit Cache: 1.591 Prompt-Token insgesamt, 1.575 wiederverwendet, also 16 neu verarbeitet. Bezogen auf diese 16 Token ergibt sich **16 / 1,498 ≈ 10,7 neu verarbeitete Token/s**. Über alle 1.591 Token zu teilen würde nur einen scheinbaren Durchsatz inklusive wiederverwendeter Token ergeben, keine tatsächliche Prefill-Geschwindigkeit.
- Ohne Cache: **1.591 / 106,672 ≈ 14,9 Prompt-Token/s**; alle Prompt-Token werden neu verarbeitet.

Der gemeinsame Prompt-Präfix muss bei wiederholten Modellaufrufen nicht jedes Mal neu verarbeitet werden. Das spart in diesem Messlauf rund 105 s serverseitigen Prefill pro Anfrage. Ändert sich der System-Prompt, etwa durch neues Memory, bleibt nur der bis zur ersten Änderung identische Präfix wiederverwendbar; der geänderte Teil und der nachfolgende Kontext müssen neu verarbeitet werden. Cache-Zuordnung, Slot-Verfügbarkeit und konkurrierende Anfragen beeinflussen die tatsächliche Einsparung.


## Teil 5 · Reflexion

#### **5.1 · Wo liegt welcher Zustand?**

Checkpoints und Langzeit-Memory liegen in Valkey unter `sitzung:<id>` und `memory`; Buchungen liegen dort unter `buchung:<raum>:<datum>:<uhrzeit>`. Ein API- oder MCP-Pod verliert beim Tod seinen lokalen Arbeitsspeicher und laufende Anfragen, aber nicht die bereits in Valkey gespeicherten Daten. Der Modell-Pod verliert seinen KV- und Prompt-Cache; die Modellgewichte bleiben auf dem PVC `modelle` und werden nach einem Neustart neu geladen. Valkey schreibt per Append-only-Datei auf sein PVC: Nach einem normalen Pod-Neustart können gespeicherte Daten wiederhergestellt werden, bei einem Ausfall des PVC oder nicht dauerhaft geschriebenen letzten Änderungen besteht Datenverlustrisiko.

#### **5.2 · Verfügbarkeit von Valkey**

Die einzelne Valkey-Replika ist ein zentraler Ausfallpunkt: Während ihres Neustarts oder bei Ausfall ihres Nodes sind Sitzungen, Memory und Buchungen nicht regulär verfügbar. Das PVC hilft bei der Wiederherstellung, bietet aber für sich allein keine Hochverfügbarkeit. In Produktion kämen mehrere Valkey-Instanzen mit Replikation und automatischem Failover, etwa Sentinel oder ein geeigneter Operator beziehungsweise ein verwalteter Dienst, sowie getestete Backups infrage.

#### **5.3 · Genau einmal und Idempotenz**

Wenn eine Bestätigung oder Antwort beim Ausfall verloren geht, kann der Client nicht allein aus dem Timeout erkennen, ob die Buchung bereits ausgeführt wurde; eine Wiederholung kann deshalb dieselbe Operation erneut anstoßen. Die Implementierung gibt keine Garantie für genau eine Ausführung, sondern begrenzt die Wirkung wiederholter Buchungen: `SET ... NX` vergibt einen freien Slot atomar, und derselbe Name für denselben Slot wird als bereits erfolgreicher Zustand bestätigt. Ein anderer Name erhält einen Fehler; diese fachliche Idempotenz identifiziert aber keine einzelnen Aufträge eindeutig und hat die in 2.3 beschriebenen Grenzen.

#### **5.4 · Skalierungssignale**

Für `campus-api` eignen sich beispielsweise die Anzahl gleichzeitig laufender Anfragen und eine anhaltend hohe Warteschlangen- oder Antwortzeit, ergänzt durch CPU und Speicher. Beim Model Server sind wartende beziehungsweise zurückgestellte Anfragen und deren Wartezeit geeigneter, weil sie zeigen, ob die verfügbaren Inferenz-Slots die Nachfrage bewältigen. CPU-Auslastung allein zeigt nicht zuverlässig, ob eine Warteschlange entsteht oder wie stark TTFT und Durchsatz leiden; ein ausgelasteter Server kann auch ohne zusätzlichen Skalierungsbedarf arbeiten. Die konkrete Skalierungsgrenze müsste unter typischer Last und unter Berücksichtigung der Kosten für weitere Modellreplikas gemessen werden.

## Zusatz · Ein Signal fürs Autoscaling

#### **Z.1 · Messskript**

`uebung_4/messen/signal.py` liest `/metrics` des Model Servers und erfasst `llamacpp:requests_processing` (laufende Anfragen) und `llamacpp:requests_deferred` (Warteschlange). Anschließend liest es `usage_usec` aus `/sys/fs/cgroup/cpu.stat` des Modellcontainers. Aus der Differenz zweier Zählerstände und dem tatsächlich verstrichenen Zeitintervall berechnet es genutzte CPU-Kerne und deren Anteil am CPU-Limit; hier sind das 4 Kerne. Die erste CPU-Zeile bleibt leer, weil noch kein vorheriger Zählerstand vorliegt. Messfehler werden als solche in der CSV ausgegeben.

Das Skript strebt ein Intervall von einer Sekunde an. Dauert insbesondere `kubectl exec` länger, werden Abtastpunkte übersprungen; die CPU-Berechnung verwendet trotzdem die tatsächlich verstrichene Zeit. Die Metriken und der CPU-Zähler werden nacheinander gelesen, also nicht exakt gleichzeitig. Während eines Pod-Wechsels kann der kumulative Zähler zurückgehen; dann wird dieser CPU-Differenzwert ausgelassen.

**Aufruf und Reproduktion** (aus `uebung_4`; der Port-Forward läuft in einem eigenen Terminal):

```bash
kubectl port-forward service/modell 8080:8080
```

```bash
export LLM_API_KEY="$(kubectl -n campus get secret llm-key -o 'jsonpath={.data.LLM_API_KEY}' | base64 -d)"
python3 messen/signal.py --sekunden 600 > signal.csv
```

Währenddessen in einem weiteren Terminal, mit derselben Umgebungsvariable `LLM_API_KEY`, nacheinander:

```bash
python3 messen/messen.py -n 1 -r 1 --max-tokens 64 --feste-laenge --kein-warmlauf --details
python3 messen/messen.py -n 4 -r 1 --max-tokens 64 --feste-laenge --kein-warmlauf --details
python3 messen/messen.py -n 8 -r 1 --max-tokens 64 --feste-laenge --kein-warmlauf --details
```

Für die unten dokumentierten Werte wurde jede Laststufe getrennt aufgezeichnet, jeweils mit demselben Befehl für `signal.py` und separater CSV. Feste Ausgabelänge und kein Warmlauf gelten für alle drei Stufen; die kurzen Standardanfragen enthalten laufabhängige Kennungen. Die Rohdaten stehen unter `uebung_4/messen/ergebnisse/` in `signal-{1,4,8}.csv` und `last-{1,4,8}.txt`.

#### **Z.2 · Messverlauf**

Messung auf dem in Teil 4 beschriebenen ThinkPad am Netz; der Modellserver hatte vier Slots (`--parallel 4`) und ein CPU-Limit von vier Kernen. Neben Kubernetes und den Campus-Diensten liefen unter anderem VS Code und die Messprogramme. Das wiederholte `kubectl exec` verursacht selbst zusätzlichen Overhead; besonders auf diesem Laptop können CPU- und Latenzwerte dadurch beeinflusst werden.

Die folgende Tabelle fasst die 20-Sekunden-Intervalle zusammen. `processing`, `deferred` und CPU sind jeweils Mittelwerte der tatsächlich vorhandenen Abtastungen im Intervall; die Phase umfasst auch einige Sekunden vor und nach dem Lastlauf. CPU ist der Anteil am **4-Kern-Limit** des Modellcontainers, nicht am CPU-Verbrauch aller Prozesse. Fehlende Sekunden wurden nicht interpoliert.

| Parallel | Sekunden | Samples | processing Ø | deferred Ø | CPU-Limit Ø |
|---:|---:|---:|---:|---:|---:|
| 1 | 0–20 | 19 | 0,8 | 0,0 | 58,2 % |
| 1 | 20–40 | 12 | 0,9 | 0,0 | 71,1 % |
| 4 | 0–20 | 18 | 3,6 | 0,0 | 66,3 % |
| 4 | 20–40 | 20 | 4,0 | 0,0 | 74,8 % |
| 4 | 40–60 | 20 | 4,0 | 0,0 | 75,7 % |
| 4 | 60–80 | 12 | 3,3 | 0,0 | 68,6 % |
| 8 | 0–20 | 19 | 3,4 | 3,4 | 62,5 % |
| 8 | 20–40 | 20 | 4,0 | 4,0 | 76,1 % |
| 8 | 40–60 | 19 | 4,0 | 4,0 | 74,1 % |
| 8 | 60–80 | 20 | 4,0 | 1,0 | 76,6 % |
| 8 | 80–100 | 19 | 4,0 | 0,0 | 77,0 % |
| 8 | 100–120 | 20 | 4,0 | 0,0 | 75,6 % |
| 8 | 120–140 | 6 | 2,7 | 0,0 | 47,5 % |

**Last- und Latenzergebnisse:**

| Parallel | TTFT p50 / p90 | TTFT einzelner Anfragen | Gesamtdurchsatz | Max. Warteschlange | CPU Ø während Verarbeitung |
|---:|---:|---|---:|---:|---:|
| 1 | 7,941 / 7,941 s | 7,941 s | 2,4 Output-Token/s | 0 | 72,4 % (2,90 Kerne) |
| 4 | 20,006 / 20,008 s | 20,004–20,008 s | 3,8 Output-Token/s | 0 | 75,1 % (3,00 Kerne) |
| 8 | 43,597 / 73,241 s | vier bei 13,945–13,955 s; vier bei 73,239–73,242 s | 4,3 Output-Token/s | 4 | 75,4 % (3,01 Kerne) |

Bei 1, 4 und 8 parallelen Anfragen wurden jeweils 1, 4 beziehungsweise 8 Anfragen einmal gemessen. Insbesondere p90 ist wegen der geringen Stichprobe keine belastbare Schätzung. Die Zeitwerte in der CSV beziehen sich jeweils auf den Start des zugehörigen Signalprozesses, der vor dem Lastlauf gestartet und danach beendet wurde.

#### **Z.3 · CPU, Warteschlange und Skalierungsschwelle**

Eine vollständig ausgelastete CPU am gesetzten 4-Kern-Limit wurde nicht beobachtet: Während der Verarbeitung lag das höchste einzelne Sample bei 83,6 %, und die Mittelwerte lagen bei rund 72–75 %. Die CPU-Auslastung war bereits bei einer Anfrage ähnlich hoch wie bei vier oder acht; daraus allein lässt sich die Warteschlange nicht erkennen. Vier parallele Anfragen füllten die vier Slots, ohne dass `deferred` in den Samples größer als null wurde. Bei acht parallelen Anfragen stieg die Warteschlange erstmals bei etwa 4 Sekunden auf bis zu vier; die vier später gestarteten Anfragen hatten TTFT um 73,24 s gegenüber etwa 13,95 s für die erste Welle.

Als **vorläufige** Schwelle würde ich bei einer über 60 Sekunden gemittelten Warteschlange von mehr als 0,5 Anfragen pro Modell-Pod hochskalieren und erst deutlich verzögert wieder herunterskalieren. Das ist eine Hypothese aus je einem Lauf, kein validierter Produktionswert: Mehrfache Läufe, reales Anfrageprofil, TTFT-Ziel, Sampling-Overhead, Modellstartzeit und Ressourcenbedarf weiterer Replikas müssen bei der Kalibrierung berücksichtigt werden. Ein kurzzeitiger einzelner Peak soll nicht sofort eine neue Modellreplika auslösen.

#### **Z.4 · HPA-Skizze**

Die Skizze setzt voraus, dass ein Metrikadapter eine **pro Pod** zugeordnete Metrik `model_requests_deferred_60s` bereitstellt: den 60-Sekunden-Mittelwert von `llamacpp:requests_deferred`. `averageValue: 500m` bedeutet einen Zielwert von 0,5 wartenden Anfragen pro Pod; `m` ist hier ein Tausendstel der Metrikeinheit, keine CPU-Angabe.

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: modell-queue
  namespace: campus
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: modell
  minReplicas: 1
  maxReplicas: 3
  metrics:
    - type: Pods
      pods:
        metric:
          name: model_requests_deferred_60s
        target:
          type: AverageValue
          averageValue: 500m
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
```

Im Cluster müssten die `/metrics`-Endpunkte aller Modell-Pods mit Authentifizierung zuverlässig erfasst, die 60-Sekunden-Mittelwerte dem richtigen Pod zugeordnet und über die Kubernetes Custom Metrics API verfügbar gemacht werden, zum Beispiel mit Prometheus und einem passend konfigurierten Adapter. Ein gewöhnliches CPU-Metrics-Setup allein stellt diese Metrik nicht bereit; der Adapter und die Metrik wurden hier nicht eingerichtet und der HPA nicht angewendet. Zusätzliche Modellreplikas brauchen außerdem ausreichend CPU, RAM und Zugriff auf die Modellgewichte. Das derzeitige `ReadWriteOnce`-PVC kann auf mehreren Nodes nicht ohne Weiteres gleichzeitig eingebunden werden; dafür wäre ein geeignetes gemeinsames Volume oder eine eigene Gewichtsbereitstellung je Node nötig.
