"""Lokale KI-Bridge zu Ollama mit schnellem Offline-Fallback."""

from __future__ import annotations

import json
import urllib.error
import urllib.request

SYSTEM_PROMPT = (
    "Du bist 'Dot', ein freundlicher, präziser lokaler IT-Companion für Windows 11, "
    "Microsoft Intune, Entra ID und Azure. Antworte kurz, praxisnah und auf Deutsch "
    "(maximal 4-5 Sätze). Beachte immer das Prinzip Human-in-the-Loop."
)


def ask_dot(
    question: str,
    context_summary: str,
    model: str = "qwen2.5:7b",
    base_url: str = "http://localhost:11434",
) -> dict:
    """Sendet eine Frage an das lokale Ollama-Modell; fällt sauber zurück, falls Ollama nicht läuft."""
    url = f"{base_url.rstrip('/')}/api/chat"
    payload = {
        "model": model,
        "stream": False,
        "options": {"temperature": 0.2},
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f"Aktueller Status:\n{context_summary}\n\nFrage: {question}",
            },
        ],
    }

    req = urllib.request.Request(
        url=url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return {
                "reply": data["message"]["content"],
                "provider": f"Ollama ({model})",
                "live_ai": True,
            }
    except (urllib.error.URLError, TimeoutError, KeyError, json.JSONDecodeError):
        return {
            "reply": (
                "Lokales Ollama ist gerade nicht erreichbar (oder Modell lädt noch). "
                f"Aktuelle Übersicht: {context_summary} – "
                "Starte Ollama lokal (`ollama pull qwen2.5:7b`), um vollwertige Offline-KI-Antworten zu erhalten."
            ),
            "provider": "Offline-Fallback",
            "live_ai": False,
        }
