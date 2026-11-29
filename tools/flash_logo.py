"""Flash del logo ERIN SOUNDLAB in un Reel gia' renderizzato (esperimento 11/2026).

Inserisce il logo per pochi fotogrammi a bassa opacita' poco dopo l'inizio,
cosi' si intravede appena e spinge a tornare indietro / aprire il profilo.
Il video originale non viene toccato: l'output va in un file nuovo.

Uso:
  python -m tools.flash_logo IN.mp4 OUT.mp4 [--t 2.5] [--opacita 0.55,0.25] [--lato 760]
"""
import argparse
import os
import subprocess
import tempfile

from PIL import Image

LOGO = os.path.join(os.path.dirname(__file__), "..", "assets", "logo-erin-soundlab-v3.png")


def logo_rgba(lato, opacita):
    # logo ufficiale (29/11/2026) con sfondo gia' trasparente
    im = Image.open(LOGO).convert("RGBA").resize((lato, lato), Image.LANCZOS)
    a = im.getchannel("A").point(lambda v: int(v * opacita))
    im.putalpha(a)
    return im


def fps_di(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=r_frame_rate", "-of", "csv=p=0", path],
                         capture_output=True, text=True, check=True).stdout.strip()
    n, d = out.split("/")
    return float(n) / float(d)


def applica(inp, out, t=2.5, opacita=(0.55, 0.25), lato=760, y=None):
    fps = fps_di(inp)
    f0 = int(round(t * fps))
    with tempfile.TemporaryDirectory() as tmp:
        args = ["ffmpeg", "-loglevel", "error", "-y", "-i", inp]
        for i, a in enumerate(opacita):
            p = os.path.join(tmp, f"logo{i}.png")
            logo_rgba(lato, a).save(p)
            args += ["-i", p]
        pos_y = "(H-h)/2" if y is None else str(y)
        chain, prev = [], "[0:v]"
        for i in range(len(opacita)):
            lab = f"[v{i}]"
            chain.append(f"{prev}[{i + 1}:v]overlay=x=(W-w)/2:y={pos_y}:"
                         f"enable='eq(n\\,{f0 + i})'{lab}")
            prev = lab
        args += ["-filter_complex", ";".join(chain), "-map", prev, "-map", "0:a?",
                 "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
                 "-c:a", "copy", "-movflags", "+faststart", out]
        subprocess.run(args, check=True)
    return f0, fps


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("inp")
    ap.add_argument("out")
    ap.add_argument("--t", type=float, default=2.5)
    ap.add_argument("--opacita", default="0.55,0.25")
    ap.add_argument("--lato", type=int, default=760)
    a = ap.parse_args()
    f0, fps = applica(a.inp, a.out, a.t, tuple(float(x) for x in a.opacita.split(",")), a.lato)
    print(f"flash ai fotogrammi {f0}-{f0 + len(a.opacita.split(',')) - 1} ({fps:g} fps)")
