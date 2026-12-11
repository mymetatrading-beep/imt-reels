#!/usr/bin/env python3
"""Rotazione automatica di FORMATO, COLORI e MUSICA dei Reel automatici (dal 11/12/2026).

Uso: python3 scripts/pick_style.py AAAA-MM-GG   -> stampa JSON {"layout","theme","music"}

5 formati x 6 temi colore x 3 musiche: cicli di lunghezza diversa, quindi la stessa
combinazione torna solo dopo 30 giorni e mai lo stesso formato o colore due giorni di fila.
Lo stesso schema vale per i caroselli (solo "theme").
"""
import json, sys
from datetime import date

LAYOUTS = ["fix", "quiz", "trade", "myth", "list"]
THEMES = ["ember", "cyan", "imt", "emerald", "violet", "amber"]
MUSIC = ["dark_trap", "cinematic", "synthwave"]
START = date(2026, 12, 12)

GUIDE = {
    "fix":   "ERRORE -> CORREZIONE: \"stamps\" WRONG (silver) sulla frase dell'errore, RIGHT (pink) sulla correzione.",
    "quiz":  "QUIZ: gancio 'Long or short here?', \"quiz\" {seg, reveal, options, answer}: 2-3 s di conto alla rovescia, poi risposta.",
    "trade": "TRADE COMMENTATO: livelli ENTRY/STOP/TARGET + \"pnl\" {seg, until, from, to, unit} che conta il risultato.",
    "myth":  "MITO vs REALTA': \"myth\" {myth: [seg, testo], reality: [seg, testo]} (testi brevi, max 22 caratteri).",
    "list":  "CLASSIFICA: \"list\" [[seg, testo], x3] '3 segnali..., il terzo alla fine' (testi max 20 caratteri).",
}


def pick(d):
    i = (d - START).days
    lay = LAYOUTS[i % len(LAYOUTS)]
    return {"layout": lay, "theme": THEMES[i % len(THEMES)], "music": MUSIC[i % len(MUSIC)],
            "guide": GUIDE[lay]}


if __name__ == "__main__":
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    print(json.dumps(pick(d), ensure_ascii=False))
