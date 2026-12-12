import os, csv, json, re, random, textwrap, subprocess, shutil, datetime, urllib.request, xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

BASE = Path(__file__).parent
ASSETS = BASE / "assets"
OUT = BASE / "output"
OUT.mkdir(exist_ok=True)
W, H = 1080, 1920
FPS = 30
DURATION = 4
RSS_URL = "https://news.google.com/rss/search?q=GTA+VI&hl=en-US&gl=US&ceid=US:en"
ROCKSTAR_MEDIA = "https://www.rockstargames.com/VI/media"

def fetch_news():
    try:
        req = urllib.request.Request(RSS_URL, headers={"User-Agent":"Mozilla/5.0"})
        data = urllib.request.urlopen(req, timeout=20).read()
        root = ET.fromstring(data)
        items = []
        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            desc = re.sub("<[^>]+>", " ", item.findtext("description") or "")
            desc = re.sub(r"\s+", " ", desc).strip()
            link = (item.findtext("link") or "").strip()
            if title and link and "GTA" in title.upper():
                items.append({"title": title, "summary": desc[:360], "link": link})
        # unique headlines, newest first as ordered by RSS
        seen, unique = set(), []
        for x in items:
            key = re.sub(r"[^a-z0-9]", "", x["title"].lower())
            if key not in seen:
                seen.add(key); unique.append(x)
        return unique[:20]
    except Exception as e:
        print("RSS unavailable:", e)
        return []

def load_manifest():
    rows = []
    p = ASSETS / "manifest.csv"
    if not p.exists(): return rows
    with p.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(line for line in f if not line.lstrip().startswith("#")):
            name = (row.get("filename") or "").strip()
            path = ASSETS / name
            if name and path.exists() and path.suffix.lower() in [".jpg",".jpeg",".png",".webp"]:
                tags = [t.strip().lower() for t in (row.get("keywords") or "").split(",") if t.strip()]
                rows.append({"path": path, "tags": tags, "source": (row.get("source_url") or ROCKSTAR_MEDIA).strip()})
    return rows

def load_font(size):
    candidates = [
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for p in candidates:
        if Path(p).exists():
            try: return ImageFont.truetype(p, size)
            except: pass
    return ImageFont.load_default()

def wrap_fa(text, max_chars=22):
    words = text.split()
    lines, line = [], ""
    for word in words:
        test = (line + " " + word).strip()
        if len(test) > max_chars and line:
            lines.append(line); line = word
        else: line = test
    if line: lines.append(line)
    return "\n".join(lines)

def choose_image(topic, manifest, used):
    terms = [t.lower() for t in topic.get("keywords", [])]
    scored = []
    for item in manifest:
        score = sum(1 for tag in item["tags"] if any(tag in term or term in tag for term in terms))
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    candidates = [x[1] for x in scored if x[0] > 0 and str(x[1]["path"]) not in used]
    if not candidates:
        candidates = [x for x in manifest if str(x["path"]) not in used]
    if candidates:
        picked = candidates[0]
        used.add(str(picked["path"]))
        return picked
    return None

def make_background(image_path=None):
    if image_path:
        try:
            im = Image.open(image_path).convert("RGB")
            im = ImageOps.fit(im, (W,H), method=Image.Resampling.LANCZOS)
            im = im.filter(ImageFilter.GaussianBlur(1.2))
            overlay = Image.new("RGBA", (W,H), (13,5,28,105))
            return Image.alpha_composite(im.convert("RGBA"), overlay)
        except Exception as e:
            print("Bad image:", e)
    # neutral Vice City-like gradient, no fabricated game screenshot
    im = Image.new("RGB", (W,H))
    pix = im.load()
    for y in range(H):
        t = y / H
        c1, c2 = (42,20,78), (236,91,112)
        c = tuple(int(c1[i]*(1-t)+c2[i]*t) for i in range(3))
        for x in range(W): pix[x,y] = c
    return im.convert("RGBA")

def draw_center(draw, text, y, font, fill, stroke=0, stroke_fill=(40,10,35,255), spacing=22):
    wrapped = wrap_fa(text, 21)
    draw.multiline_text((W//2,y), wrapped, font=font, fill=fill, anchor="mm",
                        align="center", direction="rtl", language="fa",
                        spacing=spacing, stroke_width=stroke, stroke_fill=stroke_fill)

def render_slide(topic, headline, summary, scene_index, total, image_path, outpath, source=False):
    im = make_background(image_path)
    d = ImageDraw.Draw(im)
    # upper brand line
    d.rounded_rectangle((64,70,W-64,170), radius=42, fill=(255,255,255,235), outline=(255,110,60,255), width=5)
    d.text((W//2,120), "VICE CITY AI  •  GTA VI", font=load_font(42), fill=(92,15,54,255), anchor="mm")
    # scene number
    d.rounded_rectangle((70,230,W-70,320), radius=36, fill=(232,54,27,235), outline=(255,255,255,240), width=4)
    d.text((W//2,275), f"بخش {scene_index} از {total}", font=load_font(44), fill="white", anchor="mm", direction="rtl", language="fa")
    # text panel
    panel = Image.new("RGBA",(W-100,800),(255,245,230,238))
    im.alpha_composite(panel,(50,690))
    d = ImageDraw.Draw(im)
    title_font = load_font(76 if len(headline)<35 else 62)
    body_font = load_font(49)
    draw_center(d, headline, 900, title_font, (82,8,39,255), stroke=1, stroke_fill=(255,255,255,255))
    draw_center(d, summary, 1190, body_font, (42,18,28,255), stroke=0)
    # footer/source note
    d.rounded_rectangle((90,1580,W-90,1710), radius=38, fill=(226,49,26,238), outline=(255,255,255,245), width=4)
    d.text((W//2,1645), "اخبار و جزئیات GTA VI", font=load_font(44), fill="white", anchor="mm", direction="rtl", language="fa")
    d.text((W//2,1810), f"{scene_index:02d}  /  VICE CITY AI", font=load_font(34), fill=(255,255,255,240), anchor="mm")
    im.convert("RGB").save(outpath, quality=94)

def render_video(slides, mp4):
    temp_files = []
    for i, slide in enumerate(slides):
        seg = OUT / f"_segment_{i}.mp4"
        vf = f"zoompan=z='min(zoom+0.0007,1.08)':d={FPS*DURATION}:s={W}x{H}:fps={FPS},format=yuv420p"
        cmd = ["ffmpeg","-y","-loop","1","-i",str(slide),"-vf",vf,"-t",str(DURATION),"-r",str(FPS),"-an","-c:v","libx264","-preset","veryfast","-crf","23",str(seg)]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        temp_files.append(seg)
    concat = OUT / "_concat.txt"
    concat.write_text("".join(f"file '{p.name}'\n" for p in temp_files), encoding="utf-8")
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy",str(mp4)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for p in temp_files: p.unlink(missing_ok=True)
    concat.unlink(missing_ok=True)

def build_reel(index, topic, manifest, used):
    title = topic["title"]
    summary = topic["summary"]
    # Each scene can use a separately tagged image from the local official-media library.
    scenes = [
        (title, "یک موضوع تازه درباره GTA VI؛ در چند ثانیه با آن آشنا شو.", topic.get("keywords", [])),
        (title, summary[:160] or "این موضوع را با تکیه بر اطلاعات منتشرشده بررسی می‌کنیم.", topic.get("keywords", [])),
        ("چه چیزی را باید بدانیم؟", "فقط اطلاعاتی را قطعی بدان که در منبع اصلی یا رسانه رسمی تأیید شده باشد.", ["details", "city", "character"]),
        ("تصویر مرتبط با موضوع", "برای این بخش از تصویری استفاده می‌کنیم که برچسب‌هایش با موضوع مطابقت داشته باشد.", topic.get("keywords", [])),
        ("منبع را بررسی کن", "برای خبرها و تصاویر رسمی، رسانه‌های Rockstar Games را دنبال کن.", ["rockstar", "official", "media"])
    ]
    slides = []
    for n, (h,s,scene_keywords) in enumerate(scenes, 1):
        scene_topic = {"keywords": scene_keywords}
        selected = choose_image(scene_topic, manifest, used)
        image_path = selected["path"] if selected else None
        p = OUT / f"_slide_{index}_{n}.jpg"
        render_slide(topic, h, s, n, len(scenes), image_path, p)
        slides.append(p)
    mp4 = OUT / f"reel_{index}.mp4"
    render_video(slides, mp4)
    for p in slides: p.unlink(missing_ok=True)
    caption = f"{title}\n\n{summary}\n\nمنبع خبر: {topic.get('link','')}\nرسانه رسمی GTA VI: {ROCKSTAR_MEDIA}\n\n#GTA6 #GTAVI #ViceCity #RockstarGames"
    (OUT / f"reel_{index}_caption.txt").write_text(caption, encoding="utf-8")
    return {"title":title,"source":topic.get("link","fallback"),"image":str(image_path) if image_path else "neutral gradient"}

def main():
    news = fetch_news()
    fallback = json.loads((BASE/"topics.json").read_text(encoding="utf-8"))["fallback_topics"]
    topics = []
    for item in news:
        topics.append({
            "title": item["title"][:90],
            "summary": item["summary"] or "این عنوان در خبرهای تازه مرتبط با GTA VI دیده شده است. جزئیات را از منبع اصلی بررسی کن.",
            "link": item["link"],
            "keywords": re.findall(r"[A-Za-z]{3,}|[\u0600-\u06FF]{3,}", item["title"].lower())
        })
    # Two distinct fresh items, otherwise evergreen topics
    if len(topics) < 2:
        topics = fallback[:]
        for x in topics: x["link"] = ROCKSTAR_MEDIA
    selected = topics[:2]
    manifest = load_manifest()
    used = set()
    report = {"generated_at_utc":datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "mode":"RSS headlines + templates" if news else "fallback templates",
              "assets_available":len(manifest),"reels":[]}
    for i, topic in enumerate(selected, 1):
        report["reels"].append(build_reel(i, topic, manifest, used))
    (OUT/"run_report.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__ == "__main__":
    main()
