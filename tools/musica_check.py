"""Verifica il token Facebook Login (secret IG_FB_TOKEN) e la libreria musicale dell'Audio API.

Non pubblica niente. Stampa: Pagina collegata, id Instagram, scadenza token, primi brani.
Uso: python -m tools.musica_check [parola da cercare]
"""
import os, sys, time

import requests

API = "https://graph.facebook.com/v23.0"


def _get(path, **params):
    params["access_token"] = os.environ["IG_FB_TOKEN"]
    r = requests.get(f"{API}/{path}", params=params, timeout=30)
    if r.status_code >= 400:
        raise SystemExit(f"Errore API {r.status_code} su {path}: {r.text[:500]}")
    return r.json()


def main():
    if not os.environ.get("IG_FB_TOKEN"):
        raise SystemExit("Manca il secret IG_FB_TOKEN.")
    me = _get("me", fields="id,name")
    print("Utente Facebook:", me.get("name"))
    perms = [x["permission"] for x in _get("me/permissions").get("data", []) if x.get("status") == "granted"]
    print("Permessi:", ", ".join(sorted(perms)))
    pages = _get("me/accounts", fields="id,name,instagram_business_account{id,username}").get("data", [])
    ig_id = None
    for p in pages:
        ig = p.get("instagram_business_account") or {}
        print(f"Pagina: {p['name']} (id {p['id']}) -> Instagram: {ig.get('username')} (id {ig.get('id')})")
        if ig.get("username") == "erin.soundlab":
            ig_id = ig["id"]
    if not ig_id:
        raise SystemExit("Nessuna Pagina collegata a erin.soundlab trovata con questo token.")
    q = " ".join(sys.argv[1:])
    params = {"audio_type": "music", "user_id": ig_id}
    if q:
        params["search_query"] = q
    audio = _get("ig_audio", **params).get("audio", [])
    print(f"\nBrani disponibili ({'ricerca: ' + q if q else 'tendenza'}): {len(audio)}")
    for a in audio[:25]:
        s = (a.get("duration_in_ms") or 0) // 1000
        print(f"  {a.get('audio_id')}  {a.get('display_artist')} - {a.get('title')} ({s}s)")


if __name__ == "__main__":
    main()
