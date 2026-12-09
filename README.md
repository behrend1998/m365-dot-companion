# m365-dot-companion

![CI](https://github.com/behrend1998/m365-dot-companion/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Microsoft Cloud](https://img.shields.io/badge/Microsoft%20Cloud-Graph%20%7C%20Intune%20%7C%20Azure-0078D4?logo=microsoft&logoColor=white)
![Ollama](https://img.shields.io/badge/Local%20AI-Ollama-10b981)
![License](https://img.shields.io/badge/License-MIT-22c55e)

Ein lokal gehosteter **IT-Desktop-Companion im modernen „Dot“-Design**, der **Microsoft Cloud Services (Microsoft Graph / Intune / Azure)** mit einer **100 % lokalen KI (Ollama)** und transparenter **Zugriffskontrolle** verbindet.

> **Motivation:** Inspiriert von neuen KI-Companions wollte ich ausprobieren, wie sich so eine moderne Oberfläche mit klaren Sicherheitsprinzipien (BSI-Schutzziel **Vertraulichkeit**, explizite Freigabe `Kein Zugriff` ↔ `Nur Lesen` und lokale Datenverarbeitung über Ollama) im Windows-/Microsoft-365-Umfeld umsetzen lässt.

---

## Funktionen & Sicherheitskonzept

* **Übersichtliche dunkle Oberfläche:** Animierte Statuskarte, Schnellzugriffe (**Microsoft Teams** & **Cloud-Abgleich**), Geräte-Übersicht und Aktivitätsprotokoll.
* **Explizite Zugriffskontrolle (*Minimalprinzip*):** Dein lokaler Computer startet standardmäßig im Modus **`Kein Zugriff`** und lässt sich per Klick transparent auf **`Nur Lesen`** umschalten – jeder Wechsel wird protokolliert.
* **Anbindung an Microsoft Graph (`src/graph_bridge.py`):**
  * **Demo-Modus (Standard):** Läuft sofort ohne Tenant-Anmeldung mit realistischen Intune- & Azure-Beispieldaten.
  * **Live-Modus (Microsoft Graph):** Verbindet sich über die Azure CLI (`M365_DOT_USE_AZ_CLI=1`) oder ein Zugriffstoken (`MS_GRAPH_TOKEN`) mit `/v1.0/me` und `/v1.0/deviceManagement/managedDevices` – **keine Zugangsdaten im Code**.
* **Lokale KI über Ollama (`src/ollama_bridge.py`):** Analysiert deinen Gerätestatus direkt lokal mit `qwen2.5:7b` (mit sauberem Offline-Ausweichmodus, falls Ollama nicht läuft).
* **Keine externen Pakete nötig:** Nutzt ausschließlich die Python-Standardbibliothek (`http.server`, `urllib`, `json`).

---

## Architektur

```mermaid
flowchart LR
    UI["Dot Dark-UI<br/>(Browser 127.0.0.1:8787)"] <--> SRV["Python Local Server<br/>(src/server.py)"]
    SRV <--> GRAPH["Microsoft Graph Bridge<br/>(Azure CLI / Token / Demo)"]
    SRV <--> OLLAMA["Lokales Ollama<br/>(127.0.0.1:11434)"]
    GRAPH --> M365["Microsoft Intune & Azure"]
```

---

## Schnellstart

```powershell
# 1. Lokalen Server starten (bindet sicher nur auf 127.0.0.1:8787)
python .\src\server.py

# Danach im Browser öffnen:
# http://127.0.0.1:8787

# 2. Optional: Live-Verbindung über angemeldete Azure CLI aktivieren
az login
$env:M365_DOT_USE_AZ_CLI = "1"
python .\src\server.py --model qwen2.5:7b

# 3. Unit-Tests ausführen
python -m unittest discover -s tests -v
```

---

## Autor

**Jan Behrend** – Angehender Fachinformatiker für Systemintegration (FISI)  
Fokus: Microsoft Intune, Entra ID, Azure, PowerShell, NIS-2-Security & lokale KI-Automatisierung.
