"""Analisi dettagliata Instagram: tutte le metriche per Reel + insight account. Stampa JSON.

Uso (GitHub Actions, INSTAGRAM_TOKEN): python -m tools.analisi
"""
import json
import os

import requests

API = "https://graph.instagram.com/v23.0"
TOK = os.environ["INSTAGRAM_TOKEN"]
MEDIA_METRICS = ["reach", "views", "saved", "shares", "likes", "comments", "total_interactions", "follows",
                 "profile_visits", "profile_activity", "ig_reels_avg_watch_time",
                 "ig_reels_video_view_total_time", "reels_skip_rate", "crossposted_views", "facebook_views"]


def get(path, **params):
    return requests.get(f"{API}/{path}", params={"access_token": TOK, **params}, timeout=30).json()


def val(d):
    if d.get("values"):
        return d["values"][0]["value"]
    return d.get("total_value", {}).get("value")


def main():
    out = {"me": get("me", fields="username,followers_count,follows_count,media_count,biography,website")}
    media = get("me/media", fields="id,caption,media_product_type,timestamp,like_count,comments_count,permalink",
                limit=100).get("data", [])
    rows = []
    for m in media:
        ins, err = {}, {}
        for k in MEDIA_METRICS:
            r = get(f"{m['id']}/insights", metric=k)
            if "error" in r:
                err[k] = r["error"].get("message", "")[:80]
            for d in r.get("data", []):
                ins[d["name"]] = val(d)
        rows.append({"id": m["id"], "ts": m["timestamp"], "tipo": m.get("media_product_type"),
                     "caption": (m.get("caption") or "")[:400], "permalink": m.get("permalink"),
                     "ins": ins, "err": err})
    out["media"] = rows
    acc = {}
    for metric, extra in [("reach", {}), ("follower_count", {}), ("profile_views", {"metric_type": "total_value"}),
                          ("accounts_engaged", {"metric_type": "total_value"}),
                          ("follows_and_unfollows", {"metric_type": "total_value", "breakdown": "follow_type"}),
                          ("profile_links_taps", {"metric_type": "total_value"}),
                          ("views", {"metric_type": "total_value"})]:
        acc[metric] = get("me/insights", metric=metric, period="day", since="2026-11-06", until="2026-12-04", **extra)
    for metric in ["follower_demographics", "engaged_audience_demographics"]:
        for b in ["country", "age", "gender"]:
            acc[f"{metric}_{b}"] = get("me/insights", metric=metric, period="lifetime", timeframe="this_month",
                                       metric_type="total_value", breakdown=b)
    acc["online_followers"] = get("me/insights", metric="online_followers", period="lifetime")
    out["account"] = acc
    print("===JSON===")
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
