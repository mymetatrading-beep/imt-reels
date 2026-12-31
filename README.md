# imt-reels
Reel di IMT

## Come funziona
- `specs/*.json`: testo e grafico di ogni Reel → `python3 scripts/make_reel.py specs/X.json reels/X.mp4`
- `queue/*.json`: post da pubblicare (ora, video, didascalia)
- GitHub Actions ogni 30 min carica in Buffer i prossimi post (max 9 alla volta, limite piano gratuito) → `scheduled/` → `published/`
- Orari: 08:00, 15:30, 21:00 (Europe/Rome)
- Ogni Reel esce anche come YouTube Short su @imetatrading (stesso orario, titolo = prima riga della didascalia, categoria Education). YouTube via Buffer accetta max 2 Short al giorno: passano i primi 2 Reel della giornata; la domenica e il mercoledì passano il reel del LIBRO + il primo reel tecnico (08:00). Gli altri restano solo su Instagram. Per escluderne uno: `"no_youtube": true`
- YouTube Shorts (da 2026-11-24): SOLO 2 Shorts al giorno, alle 18:00 e alle 21:00 (ora di Roma). Nei file di coda dei Reel scelti si mette `"youtube_at": "AAAA-MM-GGTHH:MM:00+01:00"` (orario dello Short, può essere diverso dall'orario Instagram); gli altri Reel del giorno hanno `"no_youtube": true`. `scripts/buffer_sync.py`: se nella giornata almeno un Reel ha `youtube_at`, su YouTube vanno solo i Reel con `youtube_at`, ciascuno al suo orario; i file senza `youtube_at` seguono la regola vecchia (retrocompatibile).
  - 21:00 = il Reel delle 21:00; 18:00 = il migliore tra i Reel delle 08:00 e 15:30 (preferibilmente order flow); nei giorni del libro lo slot delle 18:00 va al Reel del libro (`youtube_at` alle 18:00 sul file del libro).

## Limite YouTube: 2 Shorts in 24 ore MOBILI (dal 24/11/2026)
- **AGGIORNAMENTO 22/12/2026: il limite di Buffer gratuito ora e' 1 SOLO Short ogni 24 ore MOBILI** (errore di Buffer: "limit of 1 posts per 24 hours"; cambiato tra il 14 e il 15/12). Per questo non sono usciti su YouTube 15/12 last-exit, 16/12 face-structure-vs-value, 18/12 no-room e 20/12 same-size, anche se risultavano caricati in Buffer. Le righe sotto che parlano di 2 Shorts sono SUPERATE.
- Regola nuova: Buffer pubblica solo lo Short automatico (1 al giorno, da lunedi' a sabato, 18:30 e poi ~15 min piu' tardi ogni giorno fino alle 19:45); lo Short con la FACCIA esce da Metricool alle 17:00 (`youtube_via: metricool`). La DOMENICA nessuno Short da Buffer se c'e' quello con la faccia: cosi' l'orario torna alle 18:30 il lunedi'.
- `buffer_sync.py` dal 22/12: `YT_MAX = 1`; `reslot` sposta gli Short gia' in Buffer troppo vicini al precedente; `check_results` dopo l'orario chiede a Buffer se ogni contenuto e' uscito DAVVERO (`instagram_result`, `youtube_result`, `youtube_link`, `youtube_error`) e, se no, fa fallire il workflow = mail di GitHub. "Caricato in Buffer" non significa "uscito".
- Buffer gratuito blocca il 3° Short pubblicato in un qualunque intervallo di 24 ore (non per giorno di calendario): il 23/11 *DOM pulling* è fallito per questo.
- `scripts/buffer_sync.py` prima di mandare uno Short controlla gli orari degli Shorts già mandati (`youtube_scheduled_at`) e, se serve, lo sposta di qualche minuto (margine 4 min) finché in ogni finestra di 24 h ce ne sono al massimo 2. Gli orari quindi slittano di ~4 min al giorno (18:04, 18:08…); quando lo spostamento supererebbe 45 min lo Short di quel giorno resta solo su Instagram e gli orari tornano a 18:00/21:00 (circa una volta ogni 12 giorni).
- DOMENICA: niente Short delle 18 (scelta dell'utente del 24/11/2026), solo quello delle 21:00; nei giorni del libro la domenica lo Short delle 21:00 è il Reel del libro. Questo azzera ogni settimana lo slittamento degli orari (max ~25 min), quindi non si salta più nessun altro Short.
- Campi: `youtube_scheduled_at` = orario effettivo dello Short; `youtube_failed: true` = Short fallito in Buffer (non conta nel limite).
- I video lunghi caricati a mano da YouTube Studio NON passano da Buffer e non contano in questo limite.

## Stile v3 Liquid Glass (default dal 28/11/2026)
- Deciso da Glauco il 28/11/2026: Reel/Shorts, caroselli e storie usano lo stile IMT Liquid Glass con i colori e il logo ORIGINALI di IMT. Default `"version": 3` in `make_reel.py` e `make_static.py`; `"version": 2` = stile v2 (Poppins, bordi magenta), `"version": 1` = vecchio Reel da 16,5 s. Formati, durate, campi delle spec e musica invariati.
- Codice: `scripts/imt_glass.py` (palette, font, fondo con bagliori, lastre di vetro, sfere, pillole, logo vettoriale, candele cilindriche), `scripts/reel_v3.py` (scene dei Reel), `scripts/static_v3.py` (caroselli e storie).
- Colori: rosa #FF66C4 (chiaro #FFB8E2, scuro #A8287A), bianco #FFFFFF / argento #E4EAF2 > #8C96A6, fondo #05070D, testo secondario #9AA6B8, oro #FFC24B solo per POC e livelli chiave (linea del livello e pillola dell'etichetta prima dell'impatto). Niente azzurro, arancione, verde o rosso (SUPERATO dal 11/12/2026 per i contenuti automatici: vedi "Formati e COLORI che ruotano").
- Fondo: bagliore rosa rgba(255,102,196,0.22) in alto a sinistra, freddo rgba(170,180,230,0.10) in basso a destra.
- Lastre di vetro: bianco ~6%, angoli 22-30 px, filo di luce sul bordo alto, riflesso diagonale, ombra morbida. Pillole per etichette (rosa = buy/accento, argento = sell/neutro, oro = livello chiave). Numeri e lettere in sfere rosa con riflesso in alto a sinistra.
- Candele: rialziste bianco-argento, ribassiste rosa, angoli arrotondati e gradiente laterale chiaro > pieno > scuro (effetto cilindro). Bolle opzionali nel grafico: `"bubbles": [{"candle": 8, "y": 61, "r": 26, "buy": true}]` (sfera rosa = buy, argento = sell).
- Logo: marchio originale IMT in vettoriale (box 472x470: anello rosa centro (236,230) r 218/168 aperto in basso tra x 132-340 per y > 300, barre rosa ai lati, barra centrale bianca piu' alta), vetro con gradiente diagonale, riflesso, bordo chiaro, alone rosa e ombra. Header: pillola di vetro con logo + "IMT · SMC ORDER FLOW" in Montserrat SemiBold spaziato, puntino rosa. Mai una sfera con scritto IMT.
- Font: Montserrat per il marchio, Inter per i testi, DejaVu Sans Mono per prezzi e footprint (JetBrains Mono non installato). Niente emoji nelle grafiche.
- Reel: gancio leggibile dal fotogramma 0 sopra la lastra del grafico (parola chiave rosa sottolineata), grafico in movimento da subito, riflesso che scorre sulla lastra nei primi secondi, impatto in una lastra di vetro, regole in lastre che entrano con scala + dissolvenza, finale con logo e FOLLOW.
- Footprint (caroselli): ask in pillola rosa = buy imbalance, bid in pillola argento = sell imbalance, POC con contorno oro.

## Storie video "nuovo Reel" e storie dei Reel promo (dal 01/12/2026)
- `python3 scripts/make_story_video.py reels/REEL.mp4 reels/OUT.mp4 "ETICHETTA" "testo in basso"`: stesso video e musica del Reel ridotto al 78%, pillola di vetro rosa in alto e lastra di vetro in basso (stile v3). Con `>` nel testo in basso la seconda parte va a capo in rosa. `PREVIEW=1` salva `OUT-preview.png` (da cancellare prima del commit).
- Nuovo Reel (08:30): `"NEW REEL" "Full rule on our profile > @institutionalmetatrading"` -> `reels/AAAA-MM-GG-0830-story-newreel.mp4`.
- Libro: `"MY BOOK"`/`"IL MIO LIBRO"` + `"Link in bio"`; Telegram: `"TELEGRAM IMT"` + `"Entra gratis: link in bio"` (30 min dopo il Reel promo).
- Coda: `"type": "STORIES"`, `"media": ["reels/...mp4"]`, caption vuota, `"no_youtube": true`.

## YouTube Shorts alle 17:00 e 18:30 (test dal 01/12/2026)
- Lun-sab: 18:30 = Short principale (miglior Reel tecnico, o Reel del libro) con teaser Telegram; 17:00 = Reel delle 21:00 di Instagram. Domenica: 1 solo Short alle 17:00 (`buffer_sync.py` lo lascia passare se ha `youtube_at`).
- Passaggio dai vecchi orari: il 02/12 per il limite 24 h mobili può uscire un solo Short (quello delle 18:30); l'altro resta solo su Instagram.

## Durata dei Reel ~7 s (dal 01/12/2026)
- Con il gancio v4 (default v3) il Reel dura gia' ~7,5 s e il colpo sul grafico arriva entro ~1 s (verificato sui Reel del 01/12: 7,47-7,57 s).
- Campo opzionale `"duration": 7.0` nella spec: accorcia la scena della regola e il finale (impatto invariato). Senza campo nulla cambia.

## Stile dei Reel v2 (dal 24/11/2026)
- `make_reel.py` usa di default lo stile v2: gancio leggibile già dal primo fotogramma (sopra il grafico), grafico in movimento da subito, regola 1-2-3 veloce, durata ~9-10 s. Per il vecchio stile da 16,5 s: `"version": 1` nella spec.
- Motivo: nella settimana 17-23/11 circa l'81% degli spettatori lasciava il Reel nei primi 3 secondi.
- Musica v2 (`scripts/music_v2.py`, dal 24/11/2026): stereo con riverbero, sidechain sui pad, filtro che si apre nell'intro, riser + mezzo secondo di silenzio prima del colpo, impatto, outro che si chiude. 3 stili: `dark_trap`, `cinematic`, `synthwave`; stile scelto dall'utente: `dark_trap` (default; tonalità diversa per ogni Reel). Altri stili solo con `"music"` nella spec; `"music": "classic"` = vecchia musica.
- Test dei ganci: ogni Reel ha `"hook_type"` (question / number / mistake / contrarian) nella spec e nel file di coda; nei 3 Reel di un giorno si usano 3 tipi diversi. Alla verifica del martedì si confrontano i tipi.

## Slot già occupati e gancio contrarian (dal 27/11/2026)
- Prima di creare i Reel del giorno dopo controlla queue/, scheduled/ e published/: se per uno slot (08:00, 15:30, 21:00) esiste già un Reel (es. creato a mano in chat), NON crearne un altro per quello slot e non toccare i suoi campi youtube_at / no_youtube; se esiste già telegram/teasers/<data>.json non sovrascriverlo. Carosello e storie si creano comunque, TRANNE se in queue/ c'è già un carosello per quella data (in quel caso niente carosello nuovo).
- Il gancio "contrarian" nella forma "[convinzione comune] isn't [verità] ⚠️" è quello che rende di più ("Tight stop isn't less RISK." = 111,8% di visualizzazione media): ogni giorno almeno 1 Reel usa questo formato, gli altri continuano il test degli altri ganci.
- Già creati in chat il 27/11: 29/11 08:00, 15:30, 21:00 e 30/11 08:00 (con Short YouTube del 30/11 alle 18:00 e teaser Telegram).

## Reel del LIBRO (2 a settimana, domenica e mercoledì alle 19:00)
- Libro: "Smart Money Concepts" di Glauco Giovinazzi – https://www.amazon.it/dp/B0C9S5R573
- Copertina: `assets/book_cover.jpg` (scaricata dal workflow "Scarica asset" da `assets/urls.txt`)
- `specs/libro/*.json` → `python3 scripts/make_book_reel.py specs/libro/X.json reels/X.mp4`
- Reel in italiano (il libro è in italiano), chiusura "LINK IN BIO": il link Amazon sta nella bio di Instagram
- RECENSIONI (dal 24/11/2026, richiesta dell'utente): ogni Reel e ogni storia del libro mostra le recensioni Amazon VERE in `assets/recensioni.json` (scena `scripts/reviews_card.py`, tra i punti chiave e il LINK IN BIO; Reel da 19,5 s). Mai inventare o modificare recensioni: se ne aggiungono altre solo se le fornisce l'utente. Per escluderle da un Reel: `"reviews": false` nella spec.

## Bot Telegram del canale IMT (`scripts/telegram_bot.py`, workflow "Bot Telegram IMT")
- Ogni 15 min legge il feed RSS di YouTube @imetatrading (ID UC5FAGTJzGsvW2z8_cWMwn6g) e per ogni video nuovo pubblica sul canale Telegram: titolo, breve sintesi (prime frasi della descrizione, senza link/hashtag) e link con anteprima. Al primo avvio i video già esistenti vengono solo segnati come visti (`telegram/youtube_seen.json`).
- Shorts: su Telegram va SOLO lo Short delle 18:00 (fascia `"shorts_window"` in `telegram/config.json`, ora di Roma); gli altri Shorts vengono saltati, i video lunghi escono sempre. `"include_shorts": false` li esclude tutti. Conta l'orario previsto (`youtube_at` del Reel con lo stesso titolo): lo Short delle 17:00 slittato dopo le 17:45 non va su Telegram.
- Didascalia dello Short delle 18: `telegram/teasers/AAAA-MM-GG.json` → `{"teaser": "HTML Telegram, in italiano"}` scritto ogni giorno dall'attività "Reel IMT del giorno dopo"; se manca, il bot usa la sintesi della descrizione.
- Coda messaggi: `telegram/queue/*.json` → `{"send_at": "...+01:00", "kind": "briefing", "text": "HTML Telegram"}`; inviati quando arriva l'ora, poi spostati in `telegram/sent/`. Il briefing viene limitato a 10 righe. Messaggi più vecchi di 10 ore non vengono inviati.
- Secret: `TELEGRAM_BOT_TOKEN` (da @BotFather). L'ID del canale viene trovato da solo (il bot deve essere amministratore del canale) e salvato in `telegram/config.json`; in alternativa secret `TELEGRAM_CHAT_ID`.

## Telegram: post con foto, video e album
Oltre al testo, i file in `telegram/queue/*.json` possono avere:
- `"photo": "posts/x.jpg"` → foto con il testo come didascalia
- `"video": "reels/x.mp4"` → video (max 50 MB) con il testo come didascalia
- `"media": ["a.jpg", "b.mp4", ...]` → album di 2-10 elementi, didascalia sul primo

Percorsi nel repo oppure URL https. Se il testo supera 1024 caratteri il media esce senza didascalia e il testo subito dopo.
Esempio: `{"send_at": "2026-11-25T12:30:00+01:00", "text": "<b>Titolo</b>\nTesto", "video": "reels/2026-11-25-0800-x.mp4"}`

## Reel con la faccia di Glauco alle 17:00 (dal 02/12/2026)
- Video girati da Glauco dai copioni e montati in chat: file `reels/AAAA-MM-GG-1700-face-*.mp4`, coda `queue/AAAA-MM-GG-1700-face-*.json`, `"hook_type": "face"`. Sono un Reel Instagram IN PIÙ alle 17:00 (non occupano gli slot 08:00/15:30/21:00).
- Nei giorni in cui esiste un Reel face con `youtube_at` alle 17:00, lo Short YouTube delle 17:00 è il Reel face: il Reel delle 21:00 di quel giorno va creato con `"no_youtube": true` (senza `youtube_at`). Lo Short delle 18:30 resta invariato.
- In programma: 02/12 absorption (solo Instagram, limite 24 h del passaggio orari), 03/12 POC, 04/12 sweep, 05/12 mindset (con Short alle 17:00).
- Seconda serie (riprese 04/12): 06/12 absorption-crowd (domenica: solo Instagram, lo Short unico della domenica resta invariato), 07/12 winrate e 08/12 telegram-promo (con Short alle 17:00: il Reel delle 21:00 di quei giorni va creato con `"no_youtube": true`).
- Terza serie (riprese 10/12, 7 reel con grafici animati di Claude come B-roll): 11/12 vwap-trap, 12/12 absorption-initiative, 13/12 profile-shapes (domenica: è lo Short unico), 14/12 trade-the-range, 15/12 revenge-trading, 16/12 structure-vs-value, 17/12 initial-balance-aaa, tutti Instagram + Short alle 17:00. Reel delle 21:00 dell'11 e 12/12 messi `no_youtube`.
- In attesa in `hold/face-volume-imbalance.mp4`: rimanda al video lungo YouTube sui Volume Imbalances; va messo in coda solo dopo l'uscita di quel video. (21/12/2026: NON pubblicarlo: definisce l'imbalance come gap tra corpi, in contraddizione con il video lungo uscito il 20/12.)
- Reel tratti dal video lungo 1 (cl0uOZxBCpU): 22/12 empty-part, 23/12 wall-or-highway, 24/12 zone-not-trigger, 26/12 not-a-gap, 27/12 rows-too-big (domenica: e' lo Short unico), 28/12 four-mistakes, Instagram + Short alle 17:00. Hanno gia' voce Adobe e `tighten.py`: non ripassarli.

## Primo secondo senza marchio + gancio "crowd" (dal 02/12/2026)
- Analisi Short "Price opened BELOW value" (02/12): fidelizzazione 96% ma visualizzazioni ferme dopo il 1° giorno, 81,6% dal feed Shorts -> il problema e' lo scroll nel primo secondo, non il contenuto.
- `reel_v3.py` (gancio v4): l'header "IMT · SMC ORDER FLOW" NON compare nel primo secondo; entra in dissolvenza da 1,0 s. Il frame 0 e' solo gancio + grafico in movimento. Il marchio resta nel finale con FOLLOW.
- Nuovo `"hook_type": "crowd"`: "[90%/Most] traders [fanno X] here. Big money [fa Y]." (es. "90% of traders / SELL here. / Big money BUYS."). Ogni giorno: 1 contrarian ("X isn't Y") + 1 crowd + 1 mistake. Niente ganci a domanda.
- Gancio max 7 parole, leggibile in mezzo secondo.
- Serie con voce "The OPEN decides the trade" (Ep. 1 e 3 ancora da fare): partire subito sul grafico in movimento con il gancio scritto grande al frame 0, niente intro o titolo prima.

## Nuovo piano dal 09/12/2026 (verifica del martedì 08/12)
- Analisi 01-07/12: visualizzazioni dei Reel dimezzate (~830 contro ~1.600), copertura media ~26 persone per Reel contro ~50. Lo scroll nei primi 3 s è rimasto uguale (70-85%): Instagram ha mostrato meno i Reel automatici perché troppo simili tra loro (stesso grafico Nasdaq, stessi livelli 24.4xx, stessa struttura e hashtag, 3 al giorno), con tempo di visione 2-3 s e zero condivisioni. I Reel con la faccia hanno tenuto (Absorption 133, POC 108; tempo medio 7-28 s).
- Ogni giorno 2 Reel tecnici invece di 3+1:
  1. **Reel automatico con VOCE sintetica** (formato "The OPEN decides the trade": grafico animato + voce, sottotitoli grandi). Instagram 15:30, YouTube 18:30 (Short principale, con teaser Telegram). Voce via `tts/<nome>.json` + workflow "Voce sintetica (TTS)" (edge-tts, voce en-US-AndrewNeural), poi video a tempo della voce come `scripts/reel_vp_ep2_open_below_val.py`. Se la voce non arriva, si pubblica comunque il Reel v3 senza voce (la pubblicazione non salta mai).
  2. **Reel con la faccia di Glauco** alle 17:00 (Instagram + Short YouTube 17:00), girato in verticale 4K dai copioni con le grafiche montate sopra le sue parole. Copioni 09-15/12: doc "IMT – Copioni riprese settimana 9-15 dicembre". Se per un giorno non c'è un Reel face completo, al suo posto esce un secondo Reel automatico (v3, gancio "mistake") alle 21:00 Instagram con `youtube_at` alle 17:00.
- I Reel promo del libro e del canale Telegram restano IN PIÙ (2 a settimana): totale ~16 Reel a settimana. Su YouTube restano max 2 Shorts al giorno: nei giorni promo il Reel promo prende uno dei due slot.
- Varietà obbligatoria nei Reel automatici: alternare DAX, Nasdaq e oro (mai lo stesso strumento due giorni di fila), livelli di prezzo realistici per lo strumento, tipo di grafica diverso ogni giorno (footprint, volume profile, DOM, candele + delta, VWAP), hashtag variati.
- Gancio parlato e semplice, un'idea sola, niente numeri o livelli nei primi 3 secondi (compaiono dopo sul grafico).
- Chiusura: invito a condividere o salvare ("Send this to a trader who…", "Save this for your next session") invece del solo "Follow".
- Storia "nuovo Reel": alle 16:00, rilancia il Reel con la voce delle 15:30 (non più il Reel delle 08:00).
- Storico dei numeri: foglio Google "IMT – Storico social e progetti" (https://docs.google.com/spreadsheets/d/1Kh9fHCnFJDXvfUr7osbVOD0U6zBmGG36BJs9S2xima8/edit). Alla verifica del martedì si aggiungono i reel della settimana nel foglio "Reel Instagram" e una riga nei fogli settimanali (Instagram, YouTube, Telegram). Il foglio è in locale italiano: nelle formule si usa il punto e virgola.

## Formati e COLORI che ruotano (dal 11/12/2026, deciso da Glauco; ha la precedenza sulle regole di colore del v3)
- Motivo: Shorts monotoni (stesso schema, stessi colori) -> visualizzazioni basse anche con buona fidelizzazione. Glauco vuole soprattutto un gioco di colori diverso.
- `python3 scripts/pick_style.py AAAA-MM-GG` -> `{"layout","theme","music","guide"}` per il Reel automatico (con voce) di quel giorno. Cicli 5 formati x 6 colori x 3 musiche: mai lo stesso formato o colore due giorni di fila, stessa combinazione solo dopo 30 giorni. Mettere `"layout"`, `"theme"`, `"music"` nella spec.
- Temi colore (`imt_glass.THEMES`, campo `"theme"` nelle spec di `make_voice_reel.py`, `make_reel.py` e `make_static.py`): `imt` (rosa originale), `ember` (nero + rosso-arancio, stile Black Friday TradingView), `cyan`, `emerald`, `violet`, `amber`. Il tema cambia accento (candele ribassiste, parole chiave, pillole, sfere), fondo, bagliori e colore dei livelli chiave. Logo IMT e puntino dell'header restano SEMPRE rosa/bianco originali. Per i caroselli usare il tema del giorno di `pick_style.py`.
- Formati (campi di `make_voice_reel.py`):
  - `fix` ERRORE -> CORREZIONE: `"stamps"` WRONG (silver) e poi RIGHT (pink), timbro grande che dopo ~1 s si rimpicciolisce nell'angolo del grafico.
  - `quiz` "Long or short here?": `"quiz": {"seg","reveal","options","answer"}`, conto alla rovescia 3-2-1 tra le due scelte, poi risposta evidenziata e l'altra barrata (lasciare `"keywords"` vuoto nelle frasi del quiz).
  - `trade` trade reale commentato: livelli ENTRY/STOP/TARGET + `"pnl": {"seg","until","from","to","unit"}` contatore in alto a destra. Opzionale `"points": [[seg, at, valore], ...]` nel `pnl` per far seguire il prezzo al contatore.
  - `myth` MITO vs REALTA': `"myth": {"myth": [seg, testo], "reality": [seg, testo]}` (testi max ~22 caratteri; keywords vuote).
  - `list` classifica "3 segnali, il terzo alla fine": `"list": [[seg, testo] x3]` (testi max ~20 caratteri; keywords vuote).
- GRAFICO REALISTICO (default in `make_voice_reel.py`, chiesto da Glauco l'11/12): ~22 candele di storia gia' visibili a sinistra, candele piatte con stoppini sottili, griglia, volumi in basso, linea e etichetta dell'ultimo prezzo, CVD/delta anche sulla storia. Mettere SEMPRE nel "chart" il campo `"axis": {"value": v, "price": p, "per_unit": k}` (v = valore della scala della spec di un livello noto, p = il suo prezzo vero, k = punti per unita') cosi' sull'asse compaiono prezzi veri coerenti con le etichette dei livelli. `"history": 0` / `"volume": false` / `"realistic": false` per tornare indietro.
- Primo esempio: `specs/2026-12-12-1530-stop-liquidity.json` (fix + ember + grafico realistico). Anteprime: `PREVIEW=...` come sempre.

## Recupero reach Instagram dal 11/12/2026 (ha la precedenza sul "Nuovo piano dal 09/12/2026")
- Analisi Metricool 11/12: views medie per Reel Instagram 65 (17-30/11) > 35 (1-7/12) > ~13 (8-10/12); YouTube invece +60% (1-7/12 contro settimana prima). Il calo e' di tutto l'account Instagram dal 03/12. Reel automatici: 75-90% scorre via nei primi 3 s, 2-3 s di visione; Reel face: 40-55% e 5-28 s. Condivisioni e salvataggi quasi a zero su 80 Reel. Causa probabile: troppi Reel automatici quasi identici (stesso schema, stessa chiusura della caption, stessi hashtag).
- MAX 1 REEL AUTOMATICO AL GIORNO su Instagram (il Reel con voce delle 15:30). Niente piu' Reel automatici alle 21:00, nemmeno nei giorni senza Reel face: in quei giorni lo Short delle 17:00 si salta (resta solo lo Short delle 18:30). I Reel delle 21:00 gia' fatti per l'11 e il 12/12 sono stati spostati in `hold/` (riutilizzabili piu' avanti).
- Al centro i Reel con la faccia di Glauco (17:00). I Reel promo in italiano (libro, canale Telegram) restano come prima: Glauco vuole tenerli.
- Varieta' anche nel testo: ogni caption con apertura e chiusura diverse (vietata la frase fissa "Follow @institutionalmetatrading for daily order flow and SMC rules"), hashtag diversi ogni giorno (max 2 in comune con il giorno prima), formato del video diverso (strumento, grafica, durata).
- Ogni Reel chiede una condivisione CONCRETA rivolta a una persona precisa (es. "Send this to the friend who always moves his stop", "Tag the trader who buys every breakout"), non generica.
- Temi: piu' rischio e psicologia (i Reel migliori: "Losing streak? Size DOWN" 134, "Down -2R today?" 115, "Lose 50%? You need +100%" 89) presentati con un gancio di order flow; meno sigle tecniche nel gancio (niente IB, FVG, LVN, tail, naked POC nei primi 3 s).
- Verifica martedi' 15/12: obiettivo media sopra 50 views per Reel Instagram.

## Reel con voce: script generico `scripts/make_voice_reel.py` (dal 09/12/2026)
- 1) Scrivi `tts/AAAA-MM-GG-1530-tema.json` (voices ["en-US-AndrewNeural"], rate "+6%", sigle puntate tipo "P.O.C.") e fai push: il workflow "Voce sintetica (TTS)" crea `tts/out/<nome>/en-US-AndrewNeural/NN.mp3` in 1-3 min; poi `git pull`.
- 2) Scrivi `specs/AAAA-MM-GG-1530-tema.json` con `"format": "voice"`, `"tts": "<nome>"`, `"captions"` (una per frase, sigle senza punti), `"hook"`, `"keywords"`, `"chart"`, `"rule"`, `"outro"` (campi descritti in testa allo script; esempi: `specs/2026-12-09-1530-poc-coin-flip.json` = volume profile, `specs/2026-12-10-1530-trail-orderflow.json` = candele + delta).
- 3) `python3 scripts/make_voice_reel.py specs/X.json reels/X.mp4` (~30 s di calcolo). Anteprime: `PREVIEW=hit` (fotogramma 0 + impatto) o `PREVIEW=3.5,12` (PNG `reels/X-prev_*.png`, da cancellare prima del commit).
- Stile v3 (imt_glass): gancio dal fotogramma 0, header da 1,0 s, grafico in una lastra di vetro, parola chiave in pillola sotto il gancio, sottotitoli grandi in basso, regola in lastra, finale con logo + SEND/SAVE + header + disclaimer. Il video segue la durata reale di ogni frase. Grafici: candele, volume profile (`profile`), barre delta (`delta`) o CVD (`cvd`), VWAP (`vwap`), livelli, marker, bolle.

## Workflow voce: tentativi automatici (dal 10/12/2026)
- edge-tts a volte chiude la connessione a metà (errore `ConnectionClosedBeforeAudio`, 10/12 tre run falliti): il workflow ora riprova ogni frase fino a 6 volte con attese crescenti e salta gli mp3 già generati. Se fallisce comunque: rilancialo a mano (workflow_dispatch).
- Shorts 11-12/12: con gli Shorts del 09-10/12 già schiacciati a 18:30-19:00, il secondo Short è stato messo alle 20:00 (11/12) e 20:30 (12/12) invece delle 17:00, così lo Short col teaser resta nella fascia 17:45-19:45 e l'altro fuori.

## Caroselli: formati VARI (dal 08/12/2026, richiesta di Glauco)
- Glauco vuole contenuti più variegati: i caroselli NON devono avere sempre la stessa struttura. Alternare i formati: "What they see / What I see" (split candele vs order flow), QUIZ "Long or short?" con risposta nelle slide dopo, STORIA VERA in prima persona, MITO vs REALTÀ (indicatori), "Same candle, opposite result" (pattern che funziona / fallisce), CHEAT SHEET da salvare. Mai due caroselli di fila con lo stesso formato.
- Serie creata in chat l'08/12/2026, già in queue/: 10/12 smc-vs-orderflow, 12/12 quiz-long-short, 15/12 fomo-3r, 17/12 indicator-myths, 19/12 same-candle, 22/12 footprint-cheat-sheet, 24/12 volume-profile-gap (creato in chat il 14/12) (tutti alle 12:30, ritmo mar/gio/sab). In quei giorni l'attività giornaliera NON crea un altro carosello.

## Short con la FACCIA in prima fila + nuova apertura (dal 15/12/2026, deciso da Glauco alla verifica del martedì; ha la precedenza sulle regole precedenti degli Shorts)
- Lo Short con la faccia ha sempre il primo posto libero dalle 17:00 (obiettivo 17-19); lo Short automatico esce DOPO, almeno 75 minuti più tardi. Lo fa da solo `buffer_sync.py` (`reserve_face`), anche se il Reel face è ancora in queue/. Negli altri giorni non cambia nulla.
- NON scambiare più i `youtube_at` per far cadere lo Short col teaser tra le 17:45 e le 19:45: è normale che esca alle 20-21. `telegram_bot.py` (`face_day_rule`) manda su Telegram lo Short automatico col teaser a qualunque ora esca, e mai quello con la faccia in quei giorni. Lasciare `youtube_at` 17:00 per il face e 18:30 per l'automatico.
- Apertura dei Reel face: gancio GRANDE dal fotogramma 0 + zoom rapido, poi entro 1,2 s schermo diviso (gancio e grafico che si muove sopra, faccia sotto). Script `scripts/face_opening.py` (si applica a un Reel già montato, audio invariato): aggiungere una voce in `CFG` per ogni nuovo Reel. Motivo: 08-13/12 i 3 Reel face senza gancio nel fotogramma 0 perdevano in media il 77% nei primi 3 s.
- Primi due con la nuova apertura: 16/12 structure-vs-value e 17/12 initial-balance-aaa. Confrontarli alla verifica del 22/12.
- RITMO (dal 15/12/2026, chiesto da Glauco): ogni Reel face passa SEMPRE da `scripts/tighten.py` come ULTIMO passaggio (dopo montaggio e `face_opening.py`): taglia l'aria fino a pochi centesimi dalle parole. Prima il 16-23% della durata era silenzio; ora le pause sotto 0,2 s. Controllare che la riga stampata dica "volume massimo nelle parti tolte" almeno 20 dB sotto la voce.
- VELOCITÀ (dal 15/12/2026, approvata da Glauco): `tighten.py` accelera anche il Reel di 1,07x con tono della voce invariato (`--speed`). Applicarlo UNA sola volta, mai su un Reel già passato da tighten. Controllare sempre che nessuna etichetta esca dal bordo del grafico.

## Shorts rifiutati da Buffer: precedenza alla faccia, nuovi tentativi e avviso (dal 17/12/2026, approvato da Glauco)
- `scripts/buffer_sync.py` carica in Buffer lo Short con la FACCIA PRIMA di quello automatico dello stesso giorno (`face_first`), anche se il Reel face e' ancora in queue/. Finche' la faccia non ha il posto, l'altro aspetta (`youtube_waiting`).
- Se Buffer rifiuta uno Short per il limite, NON viene piu' messo subito `no_youtube`: riprova ogni 2 ore (`youtube_retry_at`) fino a 3 ore dopo l'orario previsto, poi rinuncia (`no_youtube` + `youtube_missed`).
- AVVISO: al primo rifiuto e alla rinuncia il workflow "Riempi coda Buffer" finisce in errore apposta, cosi' GitHub manda la mail. Lo stato viene salvato lo stesso.
- Ripiego: programmare lo Short da Metricool (YouTube collegato, fuori dal limite di Buffer) e scrivere nel file `"no_youtube": true, "youtube_via": "metricool"`. Fatto per 16/12 winner-done (20:15) e 17/12 initial-balance-aaa (17:00).
- DAL 22 AL 28/12/2026 (approvato da Glauco alla verifica del 22/12): TUTTI gli Short con la faccia escono da Metricool alle 17:00, non da Buffer. Se lo Short e' gia' in Buffer basta scrivere `"youtube_via": "metricool"` nel file: `buffer_sync.py` toglie da Buffer solo il gemello YouTube (Instagram resta) e lo conferma con `buffer_id_youtube_removed`; solo DOPO va creato in Metricool, per non pubblicarlo due volte.
- Dal 29/12/2026: 1 Reel con la faccia al giorno alle 17:00 (12 Reel, fino al 09/01/2027).

## ZONA SICURA DEL FEED INSTAGRAM (dal 23/12/2026, deciso da Glauco; ha la precedenza sulle misure precedenti)
- Nel feed Instagram il 9:16 viene tagliato: si vede solo y 325-1595 circa (su 1920) e il nome del profilo copre fino a 433. In OGNI Reel gancio, grafico, sottotitoli e viso (occhi e bocca) stanno tra y=440 e y=1590. Fuori solo sfondo, marchio (y 215-325) e disclaimer.
- Reel automatici con voce: `make_voice_reel.py` ha gia' le misure nuove (HOOK_Y, KEY_Y, BOX, LOWBOX, CAPBOX). Tenere i sottotitoli entro 3 righe.
- Reel con la faccia: montarli direttamente cosi': titolo 440-590, grafico 600-1140, sottotitoli 1145-1290, faccia da 1300 con il mento sopra 1590; a faccia grande: viso 600-1375, sottotitoli 1390-1575; "FULL VIDEO ON YOUTUBE" piccolo nell'angolo in alto a destra del grafico. Per i Reel gia' montati col layout dei ritagli del video lungo: `python3 scripts/feed_safe.py IN.mp4 OUT.mp4` (una sola volta, per ultimo).
- DA FARE: `reel_v3.py` (Reel senza voce) e `make_book_reel.py` (promo) hanno ancora le misure vecchie: adattarli prima di usarli.
- Cambiare il video di un Reel gia' in Buffer: nel file in scheduled/ scrivere `"replace_media": ["reels/nuovo.mp4"]` e avviare il workflow. Cambia solo Instagram; prima carica il nuovo, poi toglie il vecchio.

## ROTAZIONE DEI 3 FORMATI (dal 23/12/2026, approvata da Glauco; ha la precedenza sulle regole precedenti di formato)
- Modello: dariusfxtrading. Si prende la STRUTTURA, MAI testi, grafiche o frasi sue. Script unico `scripts/formati.py`, tutto gia' nella zona sicura del feed.
- **17:00 = FACCIA IN ALTO** (`face`): faccia fissa in alto sfumata, sottotitoli a cavallo, grafico sotto. Vale per TUTTI i Reel con la faccia, anche i 12 dal 29/12. Per quelli col layout dei ritagli del video lungo: `python3 scripts/formati.py face IN.mp4 OUT.mp4` partendo dal file ORIGINALE (non da -feed), una volta sola.
- **15:30 = rotazione di 3 giorni**: LISTA scritta > CONFRONTO animato > Reel con VOCE classico. Lo decide `pick_style.py` (campo `formato_1530` e `guide`): seguirlo sempre. Resta 1 solo Reel automatico al giorno; `theme` e `music` del giorno vanno nella spec.
- LISTA (`specs/fmt-list-lies.json`), 12 s, senza voce: titolo di 2 righe (max ~24 caratteri l'una) con numero e parola chiave a colori `[testo, 1]`; 4-5 voci: riga a colori max ~26 caratteri + battuta bianca max ~34. Tono ironico e riconoscibile, l'ultima voce e' quella che riporta a volumi/order flow. Temi: errori, bugie, scuse, regole, prima/dopo. Non attribuire a Glauco fatti o risultati non veri. `photo`: assets/trading_room_dark.jpg (quando arrivano i clip di Glauco alla scrivania usare quelli); cambiare `pan`.
- CONFRONTO (`specs/fmt-versus-breakout-trap.json`), 20-28 s: due concetti che sul grafico sembrano uguali; `common` = candele identiche nei due riquadri, `after`/`vol` = come proseguono, `labels` = pillole (max ~14 caratteri, una alla volta per riquadro), `at`/`from`/`to` = [frase, frazione], `focus` = quale riquadro resta acceso, `range` deve contenere tutti i valori. Voce in 8 frasi: gancio, sembrano uguali, promessa "at the end", sinistra, destra, esito, regola, condivisione. Controllare che le candele raccontino davvero quello che dice la voce.
- Anteprime: `FRAMES=0,6,11 python3 scripts/formati.py ...` (PNG da cancellare prima del commit).
- Visualizzazioni dei suoi Reel viste il 23/12: liste 46,8K e 40,9K (altre 4,6-16,7K), confronto 28,9K, faccia in alto + grafico 3-12K.
- `ready/`: Reel delle 15:30 gia' pronti e approvati, da spostare in queue/ nel loro giorno.
- Verifica del martedi': confrontare i 3 formati (views, % che resta dopo 3 s, condivisioni) e dare piu' spazio al migliore.

## YOUTUBE MAI VUOTO (dal 31/12/2026, approvato da Glauco; ha la precedenza sulle regole precedenti)
- Ogni giorno deve uscire almeno 1 Short. Il 29/12 Buffer l'ha rifiutato per il limite, il 30/12 non e' mai entrato in Buffer e nessuno e' stato avvisato.
- `buffer_sync.py`: QUALSIASI rifiuto di Buffer ora fa riprovare ogni 2 ore e manda l'avviso (`youtube_last_error`). Con un errore di rete non riprova (rischio doppioni) ma avvisa.
- L'attivita' "Controllo Telegram IMT" (8:00) controlla anche YouTube: se per oggi non c'e' uno Short sicuro lo programma da Metricool alle 17:00. PRIMA scrive nel file del Reel `"no_youtube": true, "youtube_via": "metricool", "youtube_at": "..."` e fa push, POI crea il post in Metricool, e infine aggiunge `"metricool_id"`.
- Metricool gratuito: max 20 post al mese, quindi e' la riserva, non il canale fisso.
- Recuperati cosi' il 31/12: resolutions (31/12), pullback-vs-reversal (01/01), third-setup (02/01), tutti alle 17:00.

## 6 REEL DAL VIDEO LUNGO 2 (31/12/2026 - 05/01/2027, approvati da Glauco)
- Fonte: "Right Zone, Wrong Click" (lLUZNqUfVHs). 31/12 dont-buy-yet, 01/01 effort-result, 02/01 three-mistakes, 03/01 pause-reversal, 04/01 leave-zone, 05/01 before-click. Instagram 17:00 da Buffer; YouTube da Metricool alle 19:00 fino al 02/01, poi alle 17:00. Gia' montati e stretti: non ripassarli da `tighten.py`, `feed_safe.py` o `formati.py`.
- Telegram: nei giorni con la faccia va sul canale lo Short automatico col suo teaser, anche se esce da Metricool. `"no_telegram": true` = Short recuperato, senza teaser suo: non va su Telegram.
- Aggiunti il 31/12: 06/01 right-zone, 07/01 just-watch (17:00 su entrambi).
- Dopo il 07/01 servono i nuovi reel con la faccia (copioni 9-15 dicembre: 1, 2, 3, 4, 6, 7 + Footprint), ancora da girare.

## SHORT SU YOUTUBE DAL 31/12/2026: SI PROGRAMMANO DA YOUTUBE STUDIO (ha la precedenza su TUTTE le regole precedenti per YouTube)
- Buffer gratuito NON pubblica piu' in automatico su YouTube (errore del 31/12: "Automatic publishing to YouTube is not available on the Free plan right now"). Instagram da Buffer continua normalmente.
- Metricool gratuito fa pubblicare solo 4 video YouTube al mese (errore del 31/12), non 20: e' solo una riserva.
- Gli Short si caricano e programmano in YouTube Studio dal browser integrato del computer di Glauco. Nel file del Reel: `"no_youtube": true, "youtube_via": "studio", "youtube_at": "...", "youtube_id": "..."`. Quando esce, l'id compare in `telegram/youtube_seen.json`: e' la prova che e' uscito davvero.
- Gia' programmati e confermati da Studio: con la faccia dal 31/12 al 07/01 alle 19:00; recuperi pullback-vs-reversal 01/01 17:00 e third-setup 02/01 17:00. I post YouTube rimasti in Metricool per quei giorni sono BOZZE: non riattivarli (doppioni).
- Dall'08/01 YouTube e' scoperto finche' non si caricano altri Short in Studio.
