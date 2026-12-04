"""Pubblica un Reel con l'API di Instagram (accesso con Instagram, account Professionale).

Il video viene caricato direttamente (upload "resumable"), senza bisogno di un server pubblico.
Richiede la variabile d'ambiente INSTAGRAM_TOKEN.
"""
import json, os, time

import requests

API = "https://graph.instagram.com/v23.0"


def _check(r):
    if r.status_code >= 400:
        raise RuntimeError(f"Errore API Instagram {r.status_code}: {r.text}")
    return r.json()


def account(token):
    return _check(requests.get(f"{API}/me", params={"fields": "user_id,username", "access_token": token},
                               timeout=30))


def publish_reel_url(urls, caption, token, wait_s=900, trial=None):
    """Reel da URL pubblico (video_url): l'upload resumable non è accettato su questo account.
    Prova ogni URL della lista finché uno viene accettato.
    trial="SS_PERFORMANCE" o "MANUAL" lo pubblica come Trial Reel: lo vedono prima solo i non follower;
    con SS_PERFORMANCE Instagram lo passa ai follower da solo se va bene, con MANUAL lo decidi dall'app."""
    me = account(token)
    uid, err = me["user_id"], None
    for url in urls:
        try:
            data = {"media_type": "REELS", "video_url": url, "caption": caption,
                    "share_to_feed": "true", "access_token": token}
            if trial:
                data["trial_params"] = json.dumps({"graduation_strategy": trial})
            c = _check(requests.post(f"{API}/{uid}/media", data=data, timeout=60))
            _wait(c["id"], token, wait_s)
            print("  video accettato da", url)
            break
        except RuntimeError as e:
            print("  video rifiutato da", url, "->", e)
            err = e
    else:
        raise err
    p = _check(requests.post(f"{API}/{uid}/media_publish",
                             data={"creation_id": c["id"], "access_token": token}, timeout=60))
    return {"media_id": p["id"], "username": me.get("username")}


def publish_reel(video_path, caption, token, wait_s=900):
    me = account(token)
    uid = me["user_id"]

    # 1. crea il contenitore del Reel
    c = _check(requests.post(f"{API}/{uid}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption,
        "share_to_feed": "true", "access_token": token}, timeout=60))
    cid = c["id"]
    upload_uri = c.get("uri") or f"https://rupload.facebook.com/ig-api-upload/v23.0/{cid}"

    # 2. carica il file video
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        _check(requests.post(upload_uri, data=f, timeout=600, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)}))

    # 3. aspetta che Instagram finisca di elaborare il video
    deadline = time.time() + wait_s
    while True:
        s = _check(requests.get(f"{API}/{cid}", params={"fields": "status_code,status",
                                                         "access_token": token}, timeout=30))
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise RuntimeError(f"Elaborazione del video fallita: {s}")
        time.sleep(10)

    # 4. pubblica
    p = _check(requests.post(f"{API}/{uid}/media_publish",
                             data={"creation_id": cid, "access_token": token}, timeout=60))
    return {"media_id": p["id"], "username": me.get("username")}


def _wait(cid, token, wait_s):
    deadline = time.time() + wait_s
    while True:
        s = _check(requests.get(f"{API}/{cid}", params={"fields": "status_code,status",
                                                         "access_token": token}, timeout=30))
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise RuntimeError(f"Elaborazione fallita: {s}")
        time.sleep(5)


def _carousel_video(uid, urls, token, wait_s):
    """Video come elemento del carosello. Instagram vuole un URL pubblico (video_url):
    si prova ogni URL della lista finché uno viene accettato."""
    err = None
    for url in urls:
        try:
            c = _check(requests.post(f"{API}/{uid}/media", data={
                "media_type": "VIDEO", "video_url": url, "is_carousel_item": "true",
                "access_token": token}, timeout=60))
            _wait(c["id"], token, wait_s)
            print("  video accettato da", url)
            return c["id"]
        except RuntimeError as e:
            print("  video rifiutato da", url, "->", e)
            err = e
    raise err


def _carousel_image(uid, urls, token, wait_s):
    """Immagine del carosello. Instagram a volte non riesce a scaricare un URL:
    riprova e poi passa all'URL alternativo."""
    err = None
    for url in [u for u in urls for _ in range(2)]:
        try:
            c = _check(requests.post(f"{API}/{uid}/media", data={
                "image_url": url, "is_carousel_item": "true", "access_token": token}, timeout=60))
            _wait(c["id"], token, wait_s)
            return c["id"]
        except RuntimeError as e:
            print("  immagine rifiutata da", url, "->", str(e)[:200])
            err = e
            time.sleep(5)
    raise err


def publish_carousel(items, caption, token, wait_s=300, publish=True):
    """Pubblica un carosello (2-10 elementi). Un elemento è l'URL pubblico di un JPEG
    una lista di URL alternativi dello stesso JPEG,
    oppure {"video": [URL alternativi]} per un video MP4. Con publish=False crea solo i contenitori
    (verifica che Instagram accetti tutto) senza pubblicare nulla."""
    me = account(token)
    uid = me["user_id"]
    children = []
    for item in items:
        if isinstance(item, dict):
            children.append(_carousel_video(uid, item["video"], token, max(wait_s, 600)))
            continue
        children.append(_carousel_image(uid, item if isinstance(item, (list, tuple)) else [item], token, wait_s))
    c = _check(requests.post(f"{API}/{uid}/media", data={
        "media_type": "CAROUSEL", "children": ",".join(children), "caption": caption,
        "access_token": token}, timeout=60))
    _wait(c["id"], token, wait_s)
    if not publish:
        return {"media_id": None, "container_id": c["id"], "username": me.get("username")}
    p = _check(requests.post(f"{API}/{uid}/media_publish",
                             data={"creation_id": c["id"], "access_token": token}, timeout=60))
    return {"media_id": p["id"], "username": me.get("username")}


def refresh_token(token):
    """Rinnova il token (vale 60 giorni). Restituisce il nuovo token."""
    r = _check(requests.get("https://graph.instagram.com/refresh_access_token",
                            params={"grant_type": "ig_refresh_token", "access_token": token}, timeout=30))
    return r["access_token"], r.get("expires_in")


# --- Reel con musica (Audio API di Meta) ---------------------------------------------------
# Serve il token "login con Facebook" (secret IG_FB_TOKEN): l'API con login di Instagram
# non supporta la musica. Usa graph.facebook.com e l'id Instagram collegato alla Pagina.
FB_API = "https://graph.facebook.com/v23.0"


def fb_ig_user(fb_token, username="erin.soundlab"):
    pages = _check(requests.get(f"{FB_API}/me/accounts", params={
        "fields": "instagram_business_account{id,username}", "access_token": fb_token}, timeout=30))
    for p in pages.get("data", []):
        ig = p.get("instagram_business_account") or {}
        if ig.get("username") == username:
            return ig["id"]
    raise RuntimeError(f"Nessuna Pagina Facebook collegata a {username} con questo token")


def cerca_audio(fb_token, uid, query=None):
    params = {"audio_type": "music", "user_id": uid, "access_token": fb_token}
    if query:
        params["search_query"] = query
    return _check(requests.get(f"{FB_API}/ig_audio", params=params, timeout=30)).get("audio", [])


def scegli_audio(fb_token, uid, musica):
    """musica = {"audio_id": ...} oppure {"cerca": "artista titolo"} (prende il primo risultato)."""
    if musica.get("audio_id"):
        return str(musica["audio_id"]), musica.get("titolo", "")
    res = cerca_audio(fb_token, uid, musica["cerca"])
    if not res:
        raise RuntimeError(f"Nessun brano trovato per '{musica['cerca']}'")
    a = res[0]
    return a["audio_id"], f"{a.get('display_artist')} - {a.get('title')}"


def publish_reel_music(urls, caption, fb_token, musica, wait_s=900, trial=None):
    """Come publish_reel_url, ma con un brano della libreria musicale attaccato al Reel."""
    uid = fb_ig_user(fb_token, musica.get("account", "erin.soundlab"))
    audio_id, titolo = scegli_audio(fb_token, uid, musica)
    print(f"  musica: {titolo or audio_id} (id {audio_id})")
    conf = {"audio_id": audio_id, "audio_volume": int(musica.get("audio_volume", 100)),
            "video_volume": int(musica.get("video_volume", 100))}
    err = None
    for url in urls:
        try:
            data = {"media_type": "REELS", "video_url": url, "caption": caption, "share_to_feed": "true",
                    "audio_configuration": json.dumps(conf), "access_token": fb_token}
            if trial:
                data["trial_params"] = json.dumps({"graduation_strategy": trial})
            c = _check(requests.post(f"{FB_API}/{uid}/media", data=data, timeout=60))
            _wait_fb(c["id"], fb_token, wait_s)
            print("  video accettato da", url)
            break
        except RuntimeError as e:
            print("  video rifiutato da", url, "->", e)
            err = e
    else:
        raise err
    p = _check(requests.post(f"{FB_API}/{uid}/media_publish",
                             data={"creation_id": c["id"], "access_token": fb_token}, timeout=60))
    return {"media_id": p["id"], "username": musica.get("account", "erin.soundlab"), "musica": titolo or audio_id}


def _wait_fb(cid, token, wait_s):
    deadline = time.time() + wait_s
    while True:
        s = _check(requests.get(f"{FB_API}/{cid}", params={"fields": "status_code,status",
                                                            "access_token": token}, timeout=30))
        if s.get("status_code") == "FINISHED":
            return
        if s.get("status_code") in ("ERROR", "EXPIRED") or time.time() > deadline:
            raise RuntimeError(f"Elaborazione fallita: {s}")
        time.sleep(5)
