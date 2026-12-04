"""Pubblica sulla Pagina Facebook i Reel già usciti su Instagram che non ci sono ancora.

Dal più vecchio, al massimo N per esecuzione (una Pagina nuova che pubblica 20 video in un'ora
sembra spam). Segna fb_video_id in state/published.json.
Uso: python -m tools.facebook_arretrati [N]
"""
import json, os, sys, time
from pathlib import Path

from reels import facebook
from reels.captions import with_brand_tags

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state" / "published.json"


def caption(name):
    folder = ROOT / "posts" / name
    for f in ("ig_caption.txt", "reel_caption.txt", "caption.txt"):
        if (folder / f).exists():
            return with_brand_tags((folder / f).read_text(encoding="utf-8").strip())
    raise FileNotFoundError(f"caption mancante per {name}")


def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    if not facebook.configured():
        raise SystemExit("Manca IG_FB_TOKEN (o FB_PAGE_ID + FB_PAGE_TOKEN).")
    print("Pagina:", facebook.check_page()["name"])
    state = json.loads(STATE.read_text())
    todo = [e for e in state if str(e.get("formato", "")).startswith("reel") and e.get("formato") != "reel-trial"
            and e.get("media_id") and not e.get("fb_video_id")]
    print(f"Reel ancora da portare su Facebook: {len(todo)}; oggi ne pubblico {min(n, len(todo))}")
    repo = os.environ.get("GITHUB_REPOSITORY", "erinhrstudio/instagram")
    ref = os.environ.get("GITHUB_SHA", "main")
    fatti = 0
    for e in todo[:n]:
        name = e["id"].split(":", 1)[1]
        video = ROOT / "media" / "instagram" / f"{name}.mp4"
        if not video.exists():
            video = ROOT / "media" / "tiktok" / f"{name}.mp4"
        if not video.exists():
            print("  manca il video di", name, "- salto")
            continue
        rel = video.relative_to(ROOT).as_posix()
        urls = [f"https://cdn.jsdelivr.net/gh/{repo}@{ref}/{rel}", f"https://raw.githubusercontent.com/{repo}/{ref}/{rel}"]
        e["fb_video_id"] = facebook.publish_reel(urls, caption(name))
        e["fb_arretrato"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        print(f"  {name}: pubblicato su Facebook, video {e['fb_video_id']}")
        STATE.write_text(json.dumps(state, indent=2) + "\n")
        fatti += 1
        time.sleep(60)
    print(f"Fatto: {fatti}. Restano {len(todo) - fatti}.")


if __name__ == "__main__":
    main()
