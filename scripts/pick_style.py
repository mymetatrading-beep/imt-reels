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


# Dal 25/12/2026 (Glauco: "mi piacciono molto tutti e 3, li farei ruotare") il Reel delle 15:30 ruota:
# lista scritta -> confronto animato -> Reel con voce classico. La faccia in alto e' il formato delle 17:00.
START3 = date(2026, 12, 25)
KIND = ["lista", "confronto", "voce"]
NEW = {
    "lista": "NON usare make_voice_reel.py. LISTA SCRITTA senza voce: spec come specs/fmt-list-lies.json (theme e music di oggi), "
             "poi python3 scripts/formati.py list SPEC reels/AAAA-MM-GG-1530-tema.mp4. Niente TTS.",
    "confronto": "NON usare make_voice_reel.py. CONFRONTO ANIMATO 'X vs Y' con voce: tts/ come tts/fmt-breakout-vs-trap.json e spec come "
                 "specs/fmt-versus-breakout-trap.json (theme e music di oggi), poi python3 scripts/formati.py versus SPEC reels/AAAA-MM-GG-1530-tema.mp4.",
}
READY = {"2026-12-25": "2026-12-25-1530-five-lies", "2026-12-26": "2026-12-26-1530-breakout-vs-trap"}


def pick(d):
    if d >= START3:
        i = (d - START3).days; k = KIND[i % 3]; j = (d - START).days
        out = {"formato_1530": k, "layout": k, "theme": THEMES[j % len(THEMES)], "music": MUSIC[(j // 3) % len(MUSIC)]}
        if k == "voce":
            out["layout"] = LAYOUTS[(i // 3) % len(LAYOUTS)]; out["guide"] = GUIDE[out["layout"]]
        else:
            out["guide"] = NEW[k] + " Regole e campi: README, sezione 'ROTAZIONE DEI 3 FORMATI'."
        n = READY.get(d.isoformat())
        if n:
            out["theme"] = "imt"
            out["guide"] = (f"REEL DELLE 15:30 GIA' PRONTO E APPROVATO: non crearne un altro, sposta ready/{n}.json in queue/. "
                            "Crea come sempre il resto della giornata (storie, teaser, topics.md, eventuale carosello).")
        return out
    i = (d - START).days
    lay = LAYOUTS[i % len(LAYOUTS)]
    return {"layout": lay, "theme": THEMES[i % len(THEMES)], "music": MUSIC[i % len(MUSIC)],
            "guide": GUIDE[lay]}


if __name__ == "__main__":
    d = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    print(json.dumps(pick(d), ensure_ascii=False))
