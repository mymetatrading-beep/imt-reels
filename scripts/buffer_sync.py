#!/usr/bin/env python3
"""Riempie in automatico la coda di Buffer con i post di queue/.

Buffer gratuito tiene al massimo 10 post programmati per canale: questo script
ne carica fino a MAX_IN_BUFFER alla volta (i piu' vicini nel tempo) e, appena
Buffer ne pubblica uno, al giro successivo carica il prossimo.
Buffer poi pubblica ogni post all'ora esatta indicata in "publish_at".

Coda: queue/*.json, un file per post:
{
  "publish_at": "2026-11-23T08:00:00+01:00",
  "type": "REELS",                        # REELS | IMAGE | CAROUSEL | STORIES
  "media": ["reels/2026-11-23-tema.mp4"],  # percorsi nel repo o URL completi
  "caption": "testo...",
  "channel": "instagram",                 # facoltativo (default instagram)
  "no_youtube": false,                     # true = NON pubblicarlo anche come Short
  "youtube_at": "2026-11-24T18:00:00+01:00", # facoltativo: orario dello Short su YouTube
  # (se nella giornata almeno un Reel ha "youtube_at", su YouTube vanno SOLO
  #  i Reel con "youtube_at", ciascuno al proprio orario; altrimenti regola vecchia)
  # ogni REELS su Instagram parte in automatico anche come YouTube Short
  # (se il canale YouTube e' collegato in Buffer)
  "draft": false                           # true = solo bozza in Buffer (test)
}
Flusso dei file: queue/ -> scheduled/ (caricato in Buffer) -> published/.
Variabili d'ambiente: BUFFER_API_KEY, GITHUB_REPOSITORY.
"""
import glob, json, os, shutil, sys, urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.buffer.com"
KEY = os.environ["BUFFER_API_KEY"]
REPO = os.environ.get("GITHUB_REPOSITORY", "mymetatrading-beep/imt-reels")
RAW = f"https://raw.githubusercontent.com/{REPO}/main/"
MAX_IN_BUFFER = 9          # piano gratuito: 10 per canale, teniamo 1 di margine
CHANNELS_CACHE = "buffer_channels.json"


def gql(query, variables=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    req = urllib.request.Request(API, data=body, method="POST", headers={
        "Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            out = json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode()}")
    if out.get("errors"):
        raise RuntimeError(json.dumps(out["errors"], ensure_ascii=False))
    return out["data"]


def channels():
    if os.path.exists(CHANNELS_CACHE):
        cached = json.load(open(CHANNELS_CACHE))
        if "youtube" in cached:
            return cached
    orgs = gql("query { account { organizations { id name } } }")["account"]["organizations"]
    found = {}
    for o in orgs:
        q = """query($org: OrganizationId!) {
                 channels(input: {organizationId: $org}) { id name service } }"""
        for c in gql(q, {"org": o["id"]})["channels"]:
            found.setdefault(c["service"].lower(), c["id"])
            print(f"Canale trovato: {c['service']} '{c['name']}' -> {c['id']}")
    json.dump(found, open(CHANNELS_CACHE, "w"), indent=2)
    return found


def url_of(m):
    return m if m.startswith("http") else RAW + m


def is_video(m):
    return m.lower().endswith((".mp4", ".mov"))


CREATE = """mutation($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}"""


def build_input(post, channel_id, asset_style):
    kind = post.get("type", "REELS").upper()
    ig_type = {"REELS": "reel", "STORIES": "story"}.get(kind, "post")
    media = post["media"]
    if asset_style == "list":     # formato attuale della documentazione Buffer
        assets = [{"video": {"url": url_of(m)}} if is_video(m)
                  else {"image": {"url": url_of(m)}} for m in media]
    else:                         # formato precedente, usato come ripiego
        vids = [{"url": url_of(m)} for m in media if is_video(m)]
        imgs = [{"url": url_of(m)} for m in media if not is_video(m)]
        assets = {k: v for k, v in (("videos", vids), ("images", imgs)) if v}
    inp = {
        "channelId": channel_id,
        "text": post.get("caption", ""),
        "schedulingType": "automatic",
        "mode": "customScheduled",
        "dueAt": datetime.fromisoformat(post["publish_at"]).astimezone(timezone.utc)
                         .strftime("%Y-%m-%dT%H:%M:%S.000Z"),
        "assets": assets,
    }
    if post.get("channel", "instagram") == "instagram":
        inp["metadata"] = {"instagram": {"type": ig_type, "shouldShareToFeed": kind != "STORIES"}}
    elif post.get("channel") == "youtube":
        inp["metadata"] = {"youtube": {"title": post["yt_title"], "categoryId": "27",
                                       "madeForKids": False, "notifySubscribers": True}}
    if post.get("draft"):
        inp["saveToDraft"] = True
    return inp


def push(post, chans):
    service = post.get("channel", "instagram")
    if service not in chans:
        raise RuntimeError(f"nessun canale '{service}' collegato in Buffer: {list(chans)}")
    last = None
    for style in ("list", "object"):
        try:
            res = gql(CREATE, {"input": build_input(post, chans[service], style)})["createPost"]
        except RuntimeError as e:
            last = e
            continue
        if res.get("message"):
            raise RuntimeError(f"Buffer ha rifiutato il post: {res['message']}")
        return res["post"]["id"]
    raise last


AMAZON = "https://amzn.eu/d/0fsxwSEH"

LINKS = [  # (emoji, testo EN, testo IT, link) - footer fisso sotto ogni Short
    ("📖", 'My book "Smart Money Concepts" on Amazon', 'Il mio libro "Smart Money Concepts" su Amazon', AMAZON),
    ("🎁", '2 FREE gifts: trading guide + free book chapter on Liquidity (Italian)', '2 regali GRATIS: guida "La bussola del trading" + capitolo del libro sulla Liquidità', "https://subscribepage.io/KiSZN8"),
    ("📢", "Free Telegram analysis channel", "Canale Telegram gratuito di analisi", "https://t.me/+EkcsHUUEjig3YTY0"),
    ("🎓", "Free beginner course (playlist)", "Corso base gratuito per principianti", "https://youtube.com/playlist?list=PL_oGz3uWRGI2C2UsExwjXxXpX_tBQrVCr"),
    ("🚀", "My trading program", "Il mio percorso di trading", "https://mymetatrader.gumroad.com/l/ghllv"),
    ("📸", "Instagram", "Instagram", "https://www.instagram.com/institutionalmetatrading/"),
    ("✉️", "Info", "Info", "mymetatrading@gmail.com"),
]


def footer(italian, skip_book):
    rows = [f"{e} {it if italian else en}: {url}" for e, en, it, url in LINKS
            if not (skip_book and url == AMAZON)]
    return "\n\n━━━━━━━━━━━━━━━\n" + "\n".join(rows)


YT_MAX = 1                           # Buffer gratuito: max 1 Short in 24 ore MOBILI (era 2 fino al 14/12/2026)
YT_WINDOW = timedelta(hours=24)
YT_MARGIN = timedelta(minutes=15)    # margine: Buffer registra lo Short a fine caricamento,
                                     # qualche minuto dopo l'orario (26/11: 4 min non bastavano)
YT_MAX_SHIFT = timedelta(hours=3)   # oltre questo spostamento lo Short si salta (resta su IG)


def yt_time(post):
    """Orario a cui lo Short e' (o sara') pubblicato su YouTube."""
    return datetime.fromisoformat(post.get("youtube_sent_at") or post.get("youtube_scheduled_at") or post.get("youtube_at")
                                  or post["publish_at"])


def yt_taken(exclude=None):
    """Orari degli Shorts gia' mandati a Buffer (non falliti)."""
    out = []
    for f in glob.glob("queue/*.json") + glob.glob("scheduled/*.json") + glob.glob("published/*.json"):
        if exclude and os.path.basename(f) == os.path.basename(exclude):
            continue
        q = json.load(open(f))
        if q.get("buffer_id_youtube") and not q.get("youtube_failed"):
            out.append(yt_time(q))
    return out


def yt_slot(target, taken):
    """Primo orario >= target per cui, contando anche questo Short, in qualunque
    finestra di 24 ore (+ margine) ci sono al massimo YT_MAX Shorts. None se servirebbe
    spostarlo di piu' di YT_MAX_SHIFT: in quel caso lo Short si salta e il ritardo
    accumulato giorno dopo giorno si azzera."""
    c = target
    while c - target <= YT_MAX_SHIFT:
        s = sorted(taken + [c])
        if all(s[i + YT_MAX] - s[i] >= YT_WINDOW + YT_MARGIN
               for i in range(len(s) - YT_MAX) if c in s[i:i + YT_MAX + 1]):
            return c
        c += timedelta(minutes=1)
    return None


FACE_GAP = timedelta(minutes=75)     # distanza minima dello Short automatico da quello con la faccia


def reserve_face(f, post, target, taken):
    """Dal 15/12/2026: lo Short con la FACCIA ha la precedenza sull'orario (17-19).
    Prima di assegnare un posto a un altro Short dello stesso giorno, tiene occupato quello
    del Reel face (anche se e' ancora in queue/) e manda l'altro almeno FACE_GAP dopo."""
    if post.get("hook_type") == "face":
        return target, taken
    for g in sorted(glob.glob("queue/*.json") + glob.glob("scheduled/*.json") + glob.glob("published/*.json")):
        q = json.load(open(g))
        if (os.path.basename(g) == os.path.basename(f) or q.get("hook_type") != "face"
                or not q.get("youtube_at") or q.get("no_youtube") or q.get("youtube_failed")
                or datetime.fromisoformat(q["youtube_at"]).date() != target.date()):
            continue
        if q.get("buffer_id_youtube"):
            face = yt_time(q)                 # gia' contato in taken
        else:
            face = yt_slot(datetime.fromisoformat(q["youtube_at"]), taken)
            if face is None:
                continue
            taken = taken + [face]
        target = max(target, face + FACE_GAP)
    return target, taken


def youtube_twin(post):
    """Stesso Reel adattato a YouTube Shorts (titolo + descrizione)."""
    cap = post.get("caption", "")
    first = cap.strip().split("\n")[0].strip() or "Order flow rule"
    title = (first[:88].rstrip() + " #shorts")[:100]
    desc = cap.replace("Follow @institutionalmetatrading", "Subscribe to @imetatrading")
    desc = desc.replace("Il link per acquistarlo è nella BIO: un tocco e sei su Amazon.",
                        "Acquistalo su Amazon: " + AMAZON)
    book = is_book(post)
    if book and AMAZON not in desc:
        desc = desc.replace("\n\n#", f"\n\n📖 Amazon: {AMAZON}\n\n#", 1)
    # hashtag in fondo (YouTube ne usa max 15), footer con i link prima degli hashtag
    body, sep, tags = desc.rpartition("\n\n#")
    if not sep:
        body, tags = desc, ""
    desc = body + footer(italian=book, skip_book=book) + (("\n\n#" + tags) if tags else "")
    return {**post, "channel": "youtube", "yt_title": title, "caption": desc,
            "publish_at": post["youtube_scheduled_at"]}


BOOK_DAYS = (6, 2)   # domenica e mercoledi': giorni dei reel del libro


def is_book(post):
    return "libro" in post["media"][0]


def wants_youtube(post):
    """YouTube via Buffer: max 2 Short al giorno.
    Se il Reel ha "youtube_at" -> si' (a quell'orario); se un altro Reel dello stesso
    giorno ha "youtube_at" -> no. Altrimenti (vecchi file) regola precedente:
    giorni del libro -> reel del libro + primo reel tecnico; altri giorni -> primi 2."""
    if not (post.get("type", "REELS").upper() == "REELS"
            and post.get("channel", "instagram") == "instagram"
            and not post.get("draft") and not post.get("no_youtube")):
        return False
    if post.get("youtube_at"):
        return True
    day = datetime.fromisoformat(post["publish_at"])
    for f in glob.glob("queue/*.json") + glob.glob("scheduled/*.json") + glob.glob("published/*.json"):
        q = json.load(open(f))
        if q.get("youtube_at") and datetime.fromisoformat(q["publish_at"]).date() == day.date():
            return False   # giornata con orari YouTube espliciti: solo i Reel con "youtube_at"
    if is_book(post):
        return True
    if day.weekday() not in BOOK_DAYS:
        return True
    tech = []
    for f in glob.glob("queue/*.json") + glob.glob("scheduled/*.json") + glob.glob("published/*.json"):
        q = json.load(open(f))
        d = datetime.fromisoformat(q["publish_at"])
        if (q.get("type", "REELS").upper() == "REELS" and not is_book(q)
                and q.get("channel", "instagram") == "instagram" and d.date() == day.date()):
            tech.append(q["publish_at"])
    return not tech or post["publish_at"] == min(tech)


ALERTS = []                          # Short rifiutati o saltati: il workflow fallisce -> mail GitHub
YT_RETRY = timedelta(hours=2)        # pausa tra un tentativo e l'altro dopo un rifiuto di Buffer


def save(f, post):
    json.dump(post, open(f, "w"), indent=2, ensure_ascii=False)


def skip_youtube(f, post, why):
    """Rinuncia allo Short (resta su Instagram) e lo segnala."""
    post["no_youtube"] = True
    post["youtube_missed"] = True
    post.pop("youtube_waiting", None)
    save(f, post)
    ALERTS.append(f"{os.path.basename(f)}: Short NON uscito su YouTube ({why})")


def face_first(f, post, chans):
    """Dal 17/12/2026: lo Short con la FACCIA entra in Buffer PRIMA dell'altro dello stesso
    giorno. False = la faccia non ha ancora il posto, l'altro Short aspetta."""
    if post.get("hook_type") == "face":
        return True
    day = datetime.fromisoformat(post.get("youtube_at") or post["publish_at"]).date()
    ready = True
    for g in sorted(glob.glob("queue/*.json") + glob.glob("scheduled/*.json") + glob.glob("published/*.json")):
        q = json.load(open(g))
        if (q.get("hook_type") != "face" or not q.get("youtube_at") or q.get("no_youtube")
                or q.get("youtube_failed") or q.get("buffer_id_youtube")
                or datetime.fromisoformat(q["youtube_at"]).date() != day):
            continue
        add_youtube(g, q, chans)
        if not q.get("buffer_id_youtube") and not q.get("no_youtube"):
            ready = False
    return ready


def add_youtube(f, post, chans):
    """Carica lo Short gemello; in caso di errore non blocca Instagram."""
    if "youtube" not in chans or post.get("buffer_id_youtube") or not wants_youtube(post):
        return False
    target = datetime.fromisoformat(post.get("youtube_at") or post["publish_at"])
    now = datetime.now(timezone.utc)
    soon = now.replace(microsecond=0) + timedelta(minutes=5)
    if post.get("youtube_waiting"):
        if soon > target + YT_MAX_SHIFT:
            skip_youtube(f, post, "nessun posto in Buffer in tempo utile")
            return False
        if now < datetime.fromisoformat(post.get("youtube_retry_at", "2000-01-01T00:00:00+00:00")):
            return False
    if not face_first(f, post, chans):
        post["youtube_waiting"] = True
        save(f, post)
        print(f"YouTube: {f} aspetta che entri prima lo Short con la faccia")
        return False
    target = max(target, soon.astimezone(target.tzinfo))
    if target.weekday() == 6 and target.hour < 20 and not post.get("youtube_at"):
        # (dal 01/12/2026 la domenica esce 1 solo Short alle 17:00 con youtube_at: quello passa)
        # domenica: niente Short delle 18 (scelta dell'utente); azzera anche lo slittamento
        post["no_youtube"] = True
        json.dump(post, open(f, "w"), indent=2, ensure_ascii=False)
        print(f"YouTube: domenica, niente Short delle 18 per {f} (solo Instagram)")
        return False
    target, taken = reserve_face(f, post, target, yt_taken(exclude=f))
    slot = yt_slot(target, taken)
    if slot is None:
        skip_youtube(f, post, "nessun posto entro le 24 ore mobili")
        print(f"YouTube: nessun posto entro 24h mobili per {f}, solo Instagram")
        return False
    post["youtube_scheduled_at"] = slot.isoformat()
    try:
        post["buffer_id_youtube"] = push(youtube_twin(post), chans)
        post.pop("youtube_waiting", None)
        post.pop("youtube_retry_at", None)
        json.dump(post, open(f, "w"), indent=2, ensure_ascii=False)
        print(f"OK YouTube {f} -> Buffer {post['buffer_id_youtube']} alle {slot.isoformat()}")
        return True
    except Exception as e:
        if "maximum number of posts YouTube allows" in str(e):
            # rifiutato per il limite: si riprova ogni YT_RETRY fino a YT_MAX_SHIFT oltre l'orario
            post["youtube_waiting"] = True
            post["youtube_retry_at"] = (now.replace(microsecond=0) + YT_RETRY).isoformat()
            print(f"YouTube: limite Buffer raggiunto per {f}, riprovo piu' tardi")
            if not post.get("youtube_alerted"):
                post["youtube_alerted"] = True
                ALERTS.append(f"{os.path.basename(f)}: Short rifiutato da Buffer (limite), riprovo ogni 2 ore")
        else:
            # dal 31/12/2026: nessun rifiuto resta muto (il 30/12 lo Short era sparito senza avviso)
            print(f"ERRORE YouTube {f}: {e}", file=sys.stderr)
            post["youtube_last_error"] = str(e)[:300]
            if isinstance(e, OSError):
                # rete/timeout: Buffer potrebbe averlo preso lo stesso, quindi niente nuovo tentativo (doppioni)
                post["no_youtube"] = True
                post["youtube_missed"] = True
                ALERTS.append(f"{os.path.basename(f)}: Short, esito incerto per errore di rete ({e}): controllare in Buffer")
            else:
                post["youtube_waiting"] = True
                post["youtube_retry_at"] = (now.replace(microsecond=0) + YT_RETRY).isoformat()
                if not post.get("youtube_alerted"):
                    post["youtube_alerted"] = True
                    ALERTS.append(f"{os.path.basename(f)}: Short rifiutato da Buffer ({e}), riprovo ogni 2 ore")
        post.pop("youtube_scheduled_at", None)
        json.dump(post, open(f, "w"), indent=2, ensure_ascii=False)
        return False


def delete_short(bid):
    """Toglie da Buffer un singolo post (di solito il gemello YouTube). Solleva un errore se Buffer non conferma."""
    res = gql("mutation($input: DeletePostInput!) { deletePost(input: $input) { __typename } }",
              {"input": {"id": bid}})["deletePost"]
    if "Success" not in res["__typename"]:
        raise RuntimeError(res["__typename"])


def reslot(f, post):
    """Short gia' in Buffer ma a meno di 24 ore dal precedente (verrebbe rifiutato all'ora di
    pubblicare): lo toglie, cosi' add_youtube lo ricarica al primo orario valido."""
    bid = post.get("buffer_id_youtube")
    now = datetime.now(timezone.utc)
    if not bid or yt_time(post) <= now + timedelta(minutes=10):
        return
    earlier = [t for t in yt_taken(exclude=f) if t <= yt_time(post)]
    if sum(yt_time(post) - t < YT_WINDOW + YT_MARGIN for t in earlier) < YT_MAX:
        return
    try:
        delete_short(bid)
    except Exception as e:
        print(f"ERRORE spostamento Short {f}: {e}", file=sys.stderr)
        ALERTS.append(f"{os.path.basename(f)}: Short a rischio rifiuto, non sono riuscito a spostarlo ({e})")
        return
    print(f"YouTube: {f} tolto dalle {yt_time(post).isoformat()}, cerco un orario valido")
    post.pop("buffer_id_youtube")
    post.pop("youtube_scheduled_at", None)
    save(f, post)


def move_to_metricool(f, post):
    """"youtube_via": "metricool" su uno Short gia' in Buffer: toglie da Buffer SOLO il gemello
    YouTube (Instagram non si tocca). Se Buffer non conferma, lo Short resta in Buffer."""
    bid = post.get("buffer_id_youtube")
    if post.get("youtube_via") != "metricool" or not bid:
        return
    if yt_time(post) <= datetime.now(timezone.utc):
        return
    try:
        delete_short(bid)
    except Exception as e:
        print(f"ERRORE rimozione Short {f}: {e}", file=sys.stderr)
        ALERTS.append(f"{os.path.basename(f)}: Short NON tolto da Buffer ({e})")
        return
    post["buffer_id_youtube_removed"] = post.pop("buffer_id_youtube")
    post.pop("youtube_scheduled_at", None)
    post["no_youtube"] = True
    save(f, post)
    print(f"OK {f}: Short tolto da Buffer, esce da Metricool")


def replace_media(f, post, chans):
    """"replace_media": ["reels/nuovo.mp4"] su un post gia' in Buffer: cambia il video SOLO su
    Instagram (il gemello YouTube resta com'e'). Prima carica il nuovo, poi toglie il vecchio:
    se qualcosa va storto resta in Buffer il vecchio, mai zero e mai due."""
    new = post.get("replace_media")
    if not new or not post.get("buffer_id"):
        return
    name = os.path.basename(f)
    if datetime.fromisoformat(post["publish_at"]) <= datetime.now(timezone.utc) + timedelta(minutes=10):
        post.pop("replace_media")
        save(f, post)
        ALERTS.append(f"{name}: troppo tardi per sostituire il video, esce quello vecchio")
        return
    old = post["buffer_id"]
    try:
        bid = push({**post, "media": new}, chans)
    except Exception as e:
        ALERTS.append(f"{name}: video NON sostituito, resta il vecchio ({e})")
        return
    try:
        delete_short(old)
    except Exception as e:
        try:
            delete_short(bid)
            ALERTS.append(f"{name}: video NON sostituito, resta il vecchio ({e})")
        except Exception as e2:
            post.pop("replace_media")
            post["buffer_id_duplicate"] = bid
            save(f, post)
            ALERTS.append(f"{name}: ATTENZIONE, il Reel e' DOPPIO in Buffer, togline uno a mano ({e2})")
        return
    post["buffer_id_replaced"], post["buffer_id"] = old, bid
    post["media"] = post.pop("replace_media")
    save(f, post)
    print(f"OK {f}: video sostituito in Buffer ({old} -> {bid})")


CHECK_FROM = "2026-12-07"            # controllo degli esiti da questa data
CHECK_AFTER = timedelta(minutes=20)  # Buffer pubblica qualche minuto dopo l'orario


def check_results():
    """Dal 22/12/2026: "caricato in Buffer" non vuol dire "uscito". Dopo l'orario previsto chiede
    a Buffer lo stato vero di ogni Reel (Instagram) e del gemello YouTube e avvisa se e' fallito."""
    now = datetime.now(timezone.utc)
    for f in sorted(glob.glob("published/*.json") + glob.glob("scheduled/*.json")):
        if os.path.basename(f)[:10] < CHECK_FROM:
            continue
        p = json.load(open(f))
        changed = False
        for key, field, when in (("instagram", "buffer_id", datetime.fromisoformat(p["publish_at"])),
                                 ("youtube", "buffer_id_youtube", yt_time(p))):
            if not p.get(field) or p.get(f"{key}_result") or when + CHECK_AFTER > now:
                continue
            try:
                r = gql("query($input: PostInput!) { post(input: $input) "
                        "{ status sentAt externalLink error { message rawError } } }",
                        {"input": {"id": p[field]}})["post"]
            except Exception as e:
                print(f"ESITO {key} {os.path.basename(f)}: non leggibile ({e})")
                continue
            st = str(r["status"]).lower()
            err = r.get("error") or {}
            print(f"ESITO {key} {os.path.basename(f)}: {st} sentAt={r.get('sentAt')} "
                  f"link={r.get('externalLink')} errore={json.dumps(err, ensure_ascii=False)}")
            if st == "sent":
                p[f"{key}_result"] = "sent"
                if key == "youtube" and r.get("sentAt"):
                    p["youtube_sent_at"] = r["sentAt"].replace("Z", "+00:00")
                if r.get("externalLink"):
                    p[f"{key}_link"] = r["externalLink"]
            elif st in ("error", "failed"):
                p[f"{key}_result"] = "error"
                p[f"{key}_error"] = err.get("message") or "errore non specificato"
                if key == "youtube":
                    p["youtube_failed"] = True
                ALERTS.append(f"{os.path.basename(f)}: NON uscito su {key} ({p[f'{key}_error']})")
            elif now - when > timedelta(hours=2):
                if not p.get(f"{key}_late"):
                    p[f"{key}_late"] = st
                    changed = True
                    ALERTS.append(f"{os.path.basename(f)}: {key} ancora '{st}' 2 ore dopo l'orario")
                continue
            else:
                continue
            changed = True
        if changed:
            save(f, p)


def run():
    now = datetime.now(timezone.utc)
    os.makedirs("scheduled", exist_ok=True)

    # 1) i post gia' in Buffer con orario passato sono stati pubblicati
    in_buffer = 0
    chans = channels()
    for f in sorted(glob.glob("scheduled/*.json")):
        p = json.load(open(f))
        if datetime.fromisoformat(p["publish_at"]) <= now:
            shutil.move(f, os.path.join("published", os.path.basename(f)))
        else:
            in_buffer += 1
            replace_media(f, p, chans)
            move_to_metricool(f, p)
            reslot(f, p)
            add_youtube(f, p, chans)

    # 1b) Short in attesa di un posto il cui Reel e' gia' uscito su Instagram
    for f in sorted(glob.glob("published/*.json")):
        p = json.load(open(f))
        if p.get("youtube_waiting"):
            add_youtube(f, p, chans)

    # 2) riempi i posti liberi con i prossimi post della coda
    todo = sorted(glob.glob("queue/*.json"),
                  key=lambda f: json.load(open(f))["publish_at"])
    free = MAX_IN_BUFFER - in_buffer
    print(f"In Buffer: {in_buffer} | posti liberi: {free} | in coda: {len(todo)}")
    if free <= 0 or not todo:
        return 0
    errors = 0
    for f in todo[:free]:
        post = json.load(open(f))
        if datetime.fromisoformat(post["publish_at"]) < now and not post.get("draft"):
            # orario gia' passato: lo pubblichiamo tra 5 minuti
            post["publish_at"] = (now.replace(microsecond=0) + timedelta(minutes=5)).isoformat()
        try:
            bid = push(post, chans)
            post["buffer_id"] = bid
            json.dump(post, open(f, "w"), indent=2, ensure_ascii=False)
            add_youtube(f, post, chans)
            dest = "published" if post.get("draft") else "scheduled"
            shutil.move(f, os.path.join(dest, os.path.basename(f)))
            print(f"OK {f} -> Buffer {bid} ({'bozza' if post.get('draft') else post['publish_at']})")
        except Exception as e:
            errors += 1
            print(f"ERRORE {f}: {e}", file=sys.stderr)
    return errors


def main():
    check_results()                  # prima gli esiti: gli Short falliti non occupano posto
    errors = run()
    for a in ALERTS:
        print(f"::error title=Short YouTube::{a}")
    sys.exit(1 if errors or ALERTS else 0)


if __name__ == "__main__":
    main()
