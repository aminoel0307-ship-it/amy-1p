#!/usr/bin/env python3
"""AMINOEL BEAUTY ACADEMY  SNS縦型動画レンダラー

manifest.json(台本+素材リスト)から、9:16(1080x1920)・BGMなしの動画を書き出します。

使い方:
    python3 sns-video/render.py sns-video/projects/<案件>/manifest.json            # 確認用(プレビュー)
    python3 sns-video/render.py sns-video/projects/<案件>/manifest.json --publish  # 公開用

公開用(--publish)は、次をすべて満たさないと書き出しません。
  - 使う素材すべてに "approved": true(公開許諾済み)と出典が書かれている
  - 公式LINEのURLが確認済み("line_confirmed": true)
  - 全体の長さが15〜30秒
  - 日付・締切などの「確定情報」に未確認のものがない("facts_confirmed": true)
プレビューは条件を満たしていなくても書き出せますが、画面に「確認用・公開不可」の透かしが入ります。
音声トラックはどちらのモードでも入れません(著作権トラブル防止のため)。
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30

# ブランドカラー(黒×シャンパンゴールド)
BLACK = (10, 10, 10)
GOLD = (227, 207, 163)        # シャンパンゴールド
GOLD_DEEP = (184, 154, 98)    # 線・アクセント用
IVORY = (244, 239, 228)

# SNSの操作ボタンに隠れない範囲(TikTok/リール/ショート共通で安全側)
SAFE_X = (96, W - 160)
SAFE_Y = (260, H - 420)

ROOT = Path(__file__).resolve().parent
FONT_DIR = ROOT / "fonts"
FONTS = {
    # Google Fonts(SIL Open Font License)
    "mincho": ("ShipporiMincho-Bold.ttf",
               "https://fonts.gstatic.com/s/shipporimincho/v17/VdGDAZweH5EbgHY6YExcZfDoj0B4Z9Cm5A.ttf"),
    "sans": ("NotoSansJP-Medium.ttf",
             "https://fonts.gstatic.com/s/notosansjp/v57/-F6jfjtqLzI2JPCgQBnw7HFyzSD-AsregP8VFCMj75s.ttf"),
}
NO_LINE_START = set("、。，．・：；？！ー）」』】〉》!?,.)")
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXT = {".mp4", ".mov", ".m4v"}


# ---------------------------------------------------------------- fonts

def font_path(kind: str) -> Path:
    name, url = FONTS[kind]
    path = FONT_DIR / name
    if not path.exists():
        FONT_DIR.mkdir(parents=True, exist_ok=True)
        print(f"フォントを取得しています: {name}")
        with urllib.request.urlopen(url) as r, open(path, "wb") as f:
            shutil.copyfileobj(r, f)
    return path


def font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(font_path(kind)), size)


# ---------------------------------------------------------------- text layout

def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    """日本語は1文字単位、英語・スペイン語は単語単位で折り返す。\\n は強制改行。"""
    lines: list[str] = []
    for para in text.split("\n"):
        if not para:
            lines.append("")
            continue
        spaced = " " in para and not any("\u3000" <= c <= "\u9fff" for c in para)
        tokens = para.split(" ") if spaced else list(para)
        sep = " " if spaced else ""
        cur = ""
        for tok in tokens:
            trial = f"{cur}{sep}{tok}" if cur else tok
            # 句読点・閉じ括弧は行頭に置かない(禁則処理)
            if draw.textlength(trial, font=fnt) <= max_w or (not spaced and tok in NO_LINE_START):
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = tok
        lines.append(cur)
    return lines


STYLES = {
    #        font,    ja size, sub size, ja color
    "hook":  ("mincho", 70, 36, GOLD),
    "body":  ("sans",   58, 34, IVORY),
    "title": ("mincho", 92, 40, GOLD),
    "cta":   ("mincho", 70, 36, GOLD),
}


def draw_block(img: Image.Image, scene: dict, center_y: int) -> None:
    style = STYLES[scene.get("style", "body")]
    kind, ja_size, sub_size, ja_color = style
    d = ImageDraw.Draw(img)
    max_w = SAFE_X[1] - SAFE_X[0]

    blocks = []  # (lines, font, color, line_gap)
    if scene.get("kicker"):
        blocks.append((wrap(d, scene["kicker"], font("sans", 30), max_w), font("sans", 30), GOLD_DEEP, 14))
    if scene.get("ja"):
        f = font(kind, ja_size)
        blocks.append((wrap(d, scene["ja"], f, max_w), f, ja_color, int(ja_size * 0.42)))
    subs = [scene[k] for k in ("en", "es") if scene.get(k)]
    if subs:
        f = font("mincho", sub_size)
        sub_lines: list[str] = []
        for s in subs:
            if sub_lines:
                sub_lines.append("")
            sub_lines += wrap(d, s, f, max_w)
        blocks.append(("RULE", None, None, 0))
        blocks.append((sub_lines, f, IVORY, int(sub_size * 0.35)))
    if scene.get("footer"):
        f = font("sans", 34)
        blocks.append((wrap(d, scene["footer"], f, max_w), f, GOLD, 10))

    def block_h(b):
        lines, f, _, gap = b
        if lines == "RULE":
            return 70
        asc, desc = f.getmetrics()
        return len(lines) * (asc + desc) + (len(lines) - 1) * gap

    gap_between = 34
    total = sum(block_h(b) for b in blocks) + gap_between * (len(blocks) - 1)
    y = max(SAFE_Y[0], min(center_y - total // 2, SAFE_Y[1] - total))

    for b in blocks:
        lines, f, color, gap = b
        if lines == "RULE":
            cx = (SAFE_X[0] + SAFE_X[1]) // 2
            d.line([(cx - 90, y + 35), (cx + 90, y + 35)], fill=GOLD_DEEP, width=2)
            d.ellipse([cx - 5, y + 30, cx + 5, y + 40], fill=GOLD)
            y += 70 + gap_between
            continue
        asc, desc = f.getmetrics()
        for line in lines:
            tw = d.textlength(line, font=f)
            x = (SAFE_X[0] + SAFE_X[1]) / 2 - tw / 2
            # 背景が写真でも読めるよう、ごく薄い影をつける
            d.text((x + 2, y + 3), line, font=f, fill=(0, 0, 0, 160))
            d.text((x, y), line, font=f, fill=color)
            y += asc + desc + gap
        y += gap_between - gap


def frame_decor(img: Image.Image, scene_index: int, total: int, brand: str) -> None:
    d = ImageDraw.Draw(img)
    # 細いゴールドの内枠
    d.rectangle([40, 40, W - 41, H - 41], outline=GOLD_DEEP + (200,), width=2)
    d.rectangle([52, 52, W - 53, H - 53], outline=GOLD_DEEP + (90,), width=1)
    # 上部のブランド名
    f = font("mincho", 30)
    tw = d.textlength(brand, font=f)
    d.text(((W - tw) / 2, 120), brand, font=f, fill=GOLD)
    d.line([(W / 2 - 60, 172), (W / 2 + 60, 172)], fill=GOLD_DEEP, width=1)
    # 進行バー(場面数)
    seg = 26
    x0 = W / 2 - (total * seg + (total - 1) * 10) / 2
    for i in range(total):
        c = GOLD if i <= scene_index else GOLD_DEEP + (80,)
        d.line([(x0 + i * (seg + 10), 200), (x0 + i * (seg + 10) + seg, 200)], fill=c, width=3)


def watermark(img: Image.Image, reasons: list[str]) -> None:
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = font("sans", 44)
    for y in range(300, H, 420):
        d.text((120, y), "確認用・公開不可  PREVIEW ONLY", font=f, fill=(255, 80, 80, 70))
    small = font("sans", 26)
    yy = H - 400
    for r in reasons[:5]:
        d.text((90, yy), "• " + r, font=small, fill=(255, 120, 120, 230))
        yy += 38
    img.alpha_composite(layer)


# ---------------------------------------------------------------- backgrounds

def background(scene: dict, base: Path) -> Image.Image:
    media = scene.get("media")
    if media and Path(base / media["file"]).suffix.lower() in IMAGE_EXT:
        src = Image.open(base / media["file"]).convert("RGB")
        if media.get("crop"):  # 素材の一部だけを使う [x, y, 幅, 高さ](0〜1の割合)
            cx, cy, cw, ch = media["crop"]
            src = src.crop((int(cx * src.width), int(cy * src.height),
                            int((cx + cw) * src.width), int((cy + ch) * src.height)))
        scale = max(W / src.width, H / src.height)
        src = src.resize((int(src.width * scale) + 1, int(src.height * scale) + 1), Image.LANCZOS)
        left, top = (src.width - W) // 2, (src.height - H) // 2
        img = src.crop((left, top, left + W, top + H))
        if media.get("blur"):
            img = img.filter(ImageFilter.GaussianBlur(float(media["blur"])))
        img = img.convert("RGBA")
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(media.get("darken", 150)))))
        return img
    # 素材なし: 黒地に、ごく淡いシャンパンゴールドの光
    img = Image.new("RGBA", (W, H), BLACK + (255,))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([W * 0.1, H * 0.25, W * 0.9, H * 0.65], fill=GOLD_DEEP + (60,))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(220)))
    return img


# ---------------------------------------------------------------- checks

def check(manifest: dict, base: Path) -> list[str]:
    problems = []
    total = 0.0
    for i, s in enumerate(manifest["scenes"], 1):
        total += float(s["duration"])
        m = s.get("media")
        if m:
            p = base / m["file"]
            if not p.exists():
                problems.append(f"場面{i}: 素材ファイルがありません({m['file']})")
            if m.get("approved") is not True:
                problems.append(f"場面{i}: 素材の公開許諾が未確認です({m['file']})")
            if not m.get("source"):
                problems.append(f"場面{i}: 素材の出典(Driveのパスなど)が未記入です")
    lo, hi = manifest.get("min_sec", 15), manifest.get("max_sec", 30)
    if not (lo <= total <= hi):
        problems.append(f"長さが{total:.1f}秒です({lo}〜{hi}秒にしてください)")
    if not manifest.get("line_confirmed") or not manifest.get("line_url"):
        problems.append("公式LINEのURLが未確認です")
    if not manifest.get("facts_confirmed"):
        problems.append("日程・締切などの情報が未確認です")
    return problems


# ---------------------------------------------------------------- render

def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def render(manifest_path: Path, publish: bool, out: Path | None) -> Path:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base = manifest_path.parent
    problems = check(manifest, base)
    if publish and problems:
        print("公開用には書き出せません。次を解決してください:")
        for p in problems:
            print("  - " + p)
        sys.exit(2)

    scenes = manifest["scenes"]
    brand = manifest.get("brand", "AMINOEL BEAUTY ACADEMY")
    suffix = "" if publish else "_preview"
    out = out or base / "output" / f"{manifest['id']}{suffix}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        parts = []
        for i, s in enumerate(scenes):
            dur = float(s["duration"])
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            if s.get("decor", True):
                frame_decor(overlay, i, len(scenes), brand)
            if s.get("style") == "cta" and manifest.get("line_confirmed") and manifest.get("line_url"):
                s = {**s, "footer": manifest["line_url"]}
            if any(s.get(k) for k in ("ja", "en", "es", "kicker", "footer")):
                draw_block(overlay, s, int(s.get("center_y", H * 0.47)))
            if not publish and problems:
                watermark(overlay, problems)
            ov = tmp / f"ov{i}.png"
            overlay.save(ov)

            media = s.get("media")
            is_video = media and Path(media["file"]).suffix.lower() in VIDEO_EXT
            part = tmp / f"part{i}.mp4"
            fade = f"fade=t=in:st=0:d=0.35,fade=t=out:st={dur - 0.35:.2f}:d=0.35"
            if is_video:
                src = base / media["file"]
                start = float(media.get("start", 0))
                vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
                      f"setsar=1,fps={FPS},eq=brightness=-0.18[bg];"
                      f"[bg][1:v]overlay=0:0,{fade},format=yuv420p[v]")
                run(["ffmpeg", "-y", "-ss", str(start), "-t", str(dur), "-i", str(src),
                     "-i", str(ov), "-filter_complex", vf, "-map", "[v]", "-an",
                     "-c:v", "libx264", "-preset", "medium", "-crf", "19", str(part)])
            else:
                bg = tmp / f"bg{i}.png"
                background(s, base).convert("RGB").save(bg)
                frames = int(dur * FPS)
                # ゆっくり寄るカメラワーク(静止画でも動きを出す)
                zoom = (f"[0:v]scale={W * 2}:{H * 2},zoompan=z='1+0.04*on/{frames}':"
                        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS}[bg];"
                        f"[bg][1:v]overlay=0:0,{fade},format=yuv420p[v]")
                run(["ffmpeg", "-y", "-loop", "1", "-i", str(bg), "-i", str(ov),
                     "-filter_complex", zoom, "-map", "[v]", "-t", str(dur), "-an",
                     "-c:v", "libx264", "-preset", "medium", "-crf", "19", str(part)])
            parts.append(part)

        lst = tmp / "list.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-an",
             "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(out)])

    report = {
        "output": str(out),
        "mode": "publish" if publish else "preview",
        "duration_sec": sum(float(s["duration"]) for s in scenes),
        "audio": "なし",
        "unresolved": problems,
    }
    out.with_suffix(".report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--publish", action="store_true", help="公開用に書き出す(未確認事項があると停止)")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg が見つかりません")
    render(a.manifest, a.publish, a.out)


if __name__ == "__main__":
    main()
