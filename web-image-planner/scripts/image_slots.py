#!/usr/bin/env python3
"""web-image-planner 圖片清單工具。

用法（在網站專案根目錄執行）：
  python image_slots.py validate     --plan docs/image-plan/image-plan.json
  python image_slots.py placeholders --plan docs/image-plan/image-plan.json [--force]
  python image_slots.py ingest       --plan docs/image-plan/image-plan.json [--dry-run] [--allow-upscale] [--no-crop]
  python image_slots.py credits      --plan docs/image-plan/image-plan.json
  python image_slots.py audit        --plan docs/image-plan/image-plan.json

只讀寫專案根目錄底下的檔案，不連網、不安裝任何東西。ingest／audit 需要 Pillow。
"""
import argparse
import datetime
import io
import json
import os
import re
import shutil
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

METHODS = {"A": "程式繪製", "B": "免費圖庫", "C": "本機模型", "D": "外部繪圖", "U": "使用者提供"}
FILE_METHODS = {"B", "C", "D", "U"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CJK_RE = re.compile(r"[㐀-鿿]")
FOCUS = {
    "center": (0.5, 0.5), "top": (0.5, 0.0), "bottom": (0.5, 1.0),
    "left": (0.0, 0.5), "right": (1.0, 0.5),
    "top-left": (0.0, 0.0), "top-right": (1.0, 0.0),
    "bottom-left": (0.0, 1.0), "bottom-right": (1.0, 1.0),
}
INBOX_EXT = {".png", ".jpg", ".jpeg", ".webp", ".avif", ".tif", ".tiff"}
TEXT_EXT = {".html", ".htm", ".css", ".scss", ".sass", ".less", ".js", ".jsx", ".mjs", ".cjs",
            ".ts", ".tsx", ".vue", ".svelte", ".astro", ".md", ".mdx", ".json", ".php", ".liquid", ".njk"}
SKIP_DIRS = {"node_modules", ".git", ".next", ".nuxt", ".svelte-kit", ".astro", "dist", "build", "out",
             ".turbo", "coverage", "_processed"}
DEFAULT_SRC = ["src", "app", "components", "pages", "styles", "content"]
MIN_QUALITY = 50


class Ctx:
    def __init__(self, args):
        self.root = Path(args.root or os.getcwd()).resolve()
        self.plan_path = self.abs(args.plan)
        if not self.plan_path.is_file():
            die(f"找不到清單：{self.plan_path}")
        with open(self.plan_path, encoding="utf-8") as f:
            self.plan = json.load(f)
        p = self.plan
        self.inbox = self.abs(p.get("inbox", "image-inbox"))
        self.public_dir = p.get("public_dir", "public").strip("/")
        self.src_dirs = p.get("src_dirs", DEFAULT_SRC)
        d = p.get("defaults", {})
        self.d_quality = int(d.get("quality", 80))
        self.d_max_kb = int(d.get("max_kb", 300))
        self.d_focus = d.get("focus", "center")
        self.errors = 0
        self.warnings = 0
        self._text_files = None

    def err(self, msg):
        print(f"  ❌ {msg}")
        self.errors += 1

    def warn(self, msg):
        print(f"  ⚠️  {msg}")
        self.warnings += 1

    def abs(self, rel):
        path = (self.root / rel).resolve()
        if self.root not in path.parents and path != self.root:
            die(f"路徑跑出專案根目錄：{rel}")
        return path

    def suffix(self, rel):
        """去掉 public_dir 前綴後的路徑，程式碼裡的引用以它為準。"""
        rel = rel.replace("\\", "/").lstrip("./")
        if self.public_dir and rel.startswith(self.public_dir + "/"):
            return rel[len(self.public_dir) + 1:]
        return rel

    def text_files(self):
        if self._text_files is None:
            files = []
            skip_abs = {self.inbox.resolve(), self.plan_path.parent.resolve()}
            for d in self.src_dirs:
                base = self.abs(d)
                if not base.exists():
                    continue
                for dirpath, dirnames, filenames in os.walk(base):
                    dp = Path(dirpath).resolve()
                    dirnames[:] = [n for n in dirnames if n not in SKIP_DIRS and (dp / n).resolve() not in skip_abs]
                    for n in filenames:
                        if Path(n).suffix.lower() in TEXT_EXT:
                            files.append(dp / n)
            self._text_files = sorted(set(files))
        return self._text_files

    def save_plan(self):
        with open(self.plan_path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(self.plan, f, ensure_ascii=False, indent=2)
            f.write("\n")


def die(msg, code=2):
    print(f"❌ {msg}")
    sys.exit(code)


def need_pillow():
    try:
        from PIL import Image, ImageOps  # noqa: F401
    except ImportError:
        die("需要 Pillow 才能處理圖片。本腳本不會自動安裝；請先徵得使用者同意，再執行：python -m pip install Pillow")
    from PIL import Image, ImageOps
    return Image, ImageOps


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


# ---------------------------------------------------------------- validate

def validate_slots(ctx):
    seen = set()
    for s in ctx.plan.get("slots", []):
        sid = s.get("id", "")
        print(f"▸ {sid or '(沒有 id)'}")
        if not ID_RE.match(sid):
            ctx.err("id 必須是 kebab-case 英文小寫")
        if sid in seen:
            ctx.err("id 重複")
        seen.add(sid)
        m = s.get("method")
        if m not in METHODS:
            ctx.err(f"method「{m}」不是 A／B／C／D／U")
            continue
        for k in ("page", "section", "purpose", "meaning"):
            if not s.get(k):
                ctx.warn(f"缺少 {k}")
        if s.get("focus", ctx.d_focus) not in FOCUS:
            ctx.err(f"focus「{s.get('focus')}」不支援，可用：{'、'.join(FOCUS)}")
        check_alt_text(ctx, s)
        if m not in FILE_METHODS:
            continue
        w, h = s.get("width"), s.get("height")
        if not (isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0):
            ctx.err("width／height 必須是正整數")
        final = s.get("final", "")
        if not final:
            ctx.err("缺少 final")
        else:
            name = Path(final).name
            if name != f"{sid}.webp":
                ctx.err(f"final 檔名必須是 {sid}.webp（現在是 {name}）")
            if final != final.lower() or " " in final:
                ctx.err("final 路徑要全小寫、不含空白")
        ph = s.get("placeholder", "")
        if not ph:
            ctx.err("缺少 placeholder")
        elif final and Path(ph).parent != Path(final).parent:
            ctx.err("placeholder 必須和 final 在同一個資料夾")
        if m == "B":
            src = s.get("source") or {}
            missing = [k for k in ("url", "license") if not src.get(k)]
            if missing:
                (ctx.err if s.get("status") == "done" else ctx.warn)(f"圖庫來源缺少 {'、'.join(missing)}")


def check_alt_text(ctx, s):
    alt = (s.get("alt") or "").strip()
    if s.get("decorative"):
        if alt:
            ctx.warn("裝飾圖不需要 alt（程式碼要用 alt=\"\"）；清單裡的 alt 會被忽略")
        return
    if s.get("method") == "A" and not alt:
        return
    if not alt:
        ctx.err("非裝飾圖缺少 alt")
    elif not CJK_RE.search(alt):
        ctx.err(f"alt 不是中文：{alt}")
    elif re.match(r"^(圖片|照片|圖像|image|photo|picture)", alt, re.I):
        ctx.warn(f"alt 不要以「圖片／照片」開頭：{alt}")


def cmd_validate(ctx):
    validate_slots(ctx)
    summary(ctx)


# ---------------------------------------------------------------- placeholders

def xml_escape(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def placeholder_svg(sid, w, h, method):
    fs = max(14, min(w, h) // 14)
    label = f"{w}×{h}｜{method} {METHODS.get(method, '')}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">\n'
        f'  <rect width="{w}" height="{h}" fill="#E5E7EB"/>\n'
        f'  <path d="M0 0L{w} {h}M{w} 0L0 {h}" stroke="#CBD5E1" stroke-width="{max(1, fs // 8)}"/>\n'
        f'  <rect x="{w * 0.15:.0f}" y="{h / 2 - fs * 1.6:.0f}" width="{w * 0.7:.0f}" height="{fs * 3.2:.0f}" rx="{fs // 2}" fill="#F8FAFC"/>\n'
        f'  <text x="50%" y="{h / 2 - fs * 0.2:.0f}" text-anchor="middle" font-family="system-ui, sans-serif" '
        f'font-size="{fs}" font-weight="700" fill="#334155">{xml_escape(sid)}</text>\n'
        f'  <text x="50%" y="{h / 2 + fs * 1.1:.0f}" text-anchor="middle" font-family="system-ui, sans-serif" '
        f'font-size="{max(12, int(fs * 0.7))}" fill="#64748B">{xml_escape(label)}</text>\n'
        f'</svg>\n'
    )


def cmd_placeholders(ctx, force):
    validate_slots(ctx)
    if ctx.errors:
        summary(ctx)
        return
    print("\n產生佔位圖")
    made = 0
    for s in ctx.plan["slots"]:
        if s["method"] not in FILE_METHODS or s.get("status") == "done":
            continue
        path = ctx.abs(s["placeholder"])
        if path.exists() and not force:
            print(f"  ・{s['id']}：已存在，略過（要重做加 --force）")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(placeholder_svg(s["id"], s["width"], s["height"], s["method"]), encoding="utf-8")
            print(f"  ✅ {s['id']} → {s['placeholder']}")
            made += 1
        if s.get("status", "planned") == "planned":
            s["status"] = "placeholder"
    ctx.inbox.mkdir(parents=True, exist_ok=True)
    ctx.save_plan()
    print(f"\n已產生 {made} 張佔位圖；inbox：{ctx.inbox.relative_to(ctx.root).as_posix()}/")
    summary(ctx)


# ---------------------------------------------------------------- alt 檢查

ALT_ATTR_RE = re.compile(r"""\balt\s*=\s*(?:"([^"]*)"|'([^']*)'|\{\s*(["'`])(.*?)\3\s*\}|(\{[^}]*\}))""", re.S)


def enclosing_tag(content, idx):
    start = content.rfind("<", 0, idx)
    if start == -1 or idx - start > 1200:
        return None
    end = content.find(">", idx)
    if end == -1:
        return None
    tag = content[start:end + 1]
    if re.match(r"<\s*source\b", tag, re.I):  # <picture> 的 <source>，alt 在後面的 <img>
        m = re.compile(r"<\s*img\b", re.I).search(content, end)
        if m and m.start() - end < 1500:
            e2 = content.find(">", m.start())
            tag = content[m.start():e2 + 1] if e2 != -1 else tag
    return tag


def check_refs_alt(ctx, s, needle):
    """找出引用 needle 的地方，檢查 alt。回傳引用次數。"""
    decorative = bool(s.get("decorative"))
    count = 0
    for f in ctx.text_files():
        content = read_text(f)
        if not content or needle not in content:
            continue
        rel = f.relative_to(ctx.root).as_posix()
        for m in re.finditer(re.escape(needle), content):
            count += 1
            line_no = content.count("\n", 0, m.start()) + 1
            where = f"{rel}:{line_no}"
            line = content[content.rfind("\n", 0, m.start()) + 1: content.find("\n", m.start()) if content.find("\n", m.start()) != -1 else len(content)]
            ext = f.suffix.lower()
            if ext in {".css", ".scss", ".sass", ".less"} or "url(" in line:
                if not decorative:
                    ctx.warn(f"{where}：用 CSS 背景引用內容圖，無法帶 alt；內容圖請改用 <img>")
                continue
            if re.match(r"\s*(import|export)\b|.*\brequire\(", line):
                print(f"  ℹ️  {where}：以 import 引用，請手動確認使用處的 alt")
                continue
            if ext in {".md", ".mdx"}:
                mm = re.search(r"!\[([^\]]*)\]\([^)]*" + re.escape(needle), line)
                if mm:
                    judge_alt(ctx, where, mm.group(1), decorative)
                    continue
            if ext == ".json":
                continue
            tag = enclosing_tag(content, m.start())
            if not tag:
                print(f"  ℹ️  {where}：不在標籤裡，請手動確認 alt")
                continue
            am = ALT_ATTR_RE.search(tag)
            if not am:
                ctx.warn(f"{where}：沒有 alt")
                continue
            if am.group(5):
                print(f"  ℹ️  {where}：alt 是變數 {am.group(5)}，請手動確認內容")
                continue
            val = am.group(1) if am.group(1) is not None else am.group(2) if am.group(2) is not None else am.group(4)
            judge_alt(ctx, where, val, decorative)
    return count


def judge_alt(ctx, where, val, decorative):
    val = (val or "").strip()
    if decorative:
        if val:
            ctx.warn(f"{where}：裝飾圖應用 alt=\"\"，現在是「{val}」")
        return
    if not val:
        ctx.warn(f"{where}：alt 是空的，但這張不是裝飾圖")
    elif not CJK_RE.search(val):
        ctx.warn(f"{where}：alt 不是中文「{val}」")


# ---------------------------------------------------------------- ingest

def find_inbox_file(ctx, sid):
    if not ctx.inbox.is_dir():
        return []
    return sorted(p for p in ctx.inbox.iterdir()
                  if p.is_file() and p.suffix.lower() in INBOX_EXT and p.stem.lower() == sid)


def encode_webp(img, quality, max_kb):
    q = quality
    while True:
        buf = io.BytesIO()
        img.save(buf, "WEBP", quality=q, method=6)
        data = buf.getvalue()
        if len(data) <= max_kb * 1024 or q <= MIN_QUALITY:
            return data, q
        q = max(MIN_QUALITY, q - 5)


def replace_refs(ctx, old, new, dry):
    n = 0
    for f in ctx.text_files():
        content = read_text(f)
        if not content or old not in content:
            continue
        c = content.count(old)
        n += c
        if not dry:
            with open(f, "w", encoding="utf-8", newline="") as fh:
                fh.write(content.replace(old, new))
        print(f"  {'（預覽）' if dry else ''}替換 {c} 處：{f.relative_to(ctx.root).as_posix()}")
    return n


def cmd_ingest(ctx, dry, allow_upscale, no_crop):
    Image, ImageOps = need_pillow()
    validate_slots(ctx)
    if ctx.errors:
        print("\n清單有錯誤，先修正再回收。")
        summary(ctx)
        return
    print(f"\n{'預覽' if dry else '回收'}：{ctx.inbox.relative_to(ctx.root).as_posix()}/")
    rows = []
    known = set()
    today = datetime.date.today().isoformat()
    for s in ctx.plan["slots"]:
        if s["method"] not in FILE_METHODS:
            continue
        sid = s["id"]
        known.add(sid)
        files = find_inbox_file(ctx, sid)
        if not files:
            if s.get("status") != "done":
                rows.append((sid, "等待中", "", "", "", "", "", "inbox 沒有檔案"))
            continue
        print(f"\n▸ {sid}")
        if len(files) > 1:
            ctx.err(f"inbox 有多個同名檔：{'、'.join(p.name for p in files)}，請只留一個")
            rows.append((sid, "略過", "", "", "", "", "", "多個同名檔"))
            continue
        src = files[0]
        W, H = s["width"], s["height"]
        try:
            with Image.open(src) as im0:
                im = ImageOps.exif_transpose(im0)
                im.load()
        except Exception as e:  # noqa: BLE001
            ctx.err(f"無法開啟 {src.name}：{e}")
            rows.append((sid, "失敗", "", "", "", "", "", "無法開啟"))
            continue
        sw, sh = im.size
        src_ratio, dst_ratio = sw / sh, W / H
        crop = abs(src_ratio - dst_ratio) / dst_ratio > 0.01
        if crop:
            cw, ch = (sh * dst_ratio, sh) if src_ratio > dst_ratio else (sw, sw / dst_ratio)
        else:
            cw, ch = sw, sh
        notes = []
        if crop:
            if no_crop:
                ctx.warn(f"比例不符（原始 {sw}×{sh}，目標 {W}×{H}），--no-crop 所以略過")
                rows.append((sid, "略過", f"{sw}×{sh}", "", "", "", "需裁切", "比例不符"))
                continue
            notes.append(f"依 {s.get('focus', ctx.d_focus)} 裁切")
            ctx.warn(f"比例不符（原始 {sw}×{sh}，目標 {W}×{H}），將依 focus「{s.get('focus', ctx.d_focus)}」裁切")
        if cw + 0.5 < W or ch + 0.5 < H:
            msg = f"解析度不足：可用 {int(cw)}×{int(ch)}，目標 {W}×{H}"
            if not allow_upscale:
                ctx.err(msg + "（不放大；請提供更大的圖，或確認後加 --allow-upscale）")
                rows.append((sid, "略過", f"{sw}×{sh}", "", "", "", "是" if crop else "", "解析度不足"))
                continue
            ctx.warn(msg + "，已允許放大，畫質會變差")
            notes.append("放大")
        has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
        im = im.convert("RGBA" if has_alpha else "RGB")
        out = ImageOps.fit(im, (W, H), method=Image.Resampling.LANCZOS, centering=FOCUS[s.get("focus", ctx.d_focus)])
        max_kb = int(s.get("max_kb", ctx.d_max_kb))
        data, q = encode_webp(out, int(s.get("quality", ctx.d_quality)), max_kb)
        kb = round(len(data) / 1024, 1)
        if kb > max_kb:
            ctx.warn(f"壓到品質 {q} 仍有 {kb} KB，超過上限 {max_kb} KB；考慮降低尺寸或換一張較單純的圖")
            notes.append("超過大小上限")
        final = ctx.abs(s["final"])
        if final.exists():
            notes.append("覆蓋既有檔")
        print(f"  {sw}×{sh} → {W}×{H}，WebP 品質 {q}，{kb} KB → {s['final']}")
        ph_suffix, final_suffix = ctx.suffix(s["placeholder"]), ctx.suffix(s["final"])
        n = replace_refs(ctx, ph_suffix, final_suffix, dry)
        if not dry:
            final.parent.mkdir(parents=True, exist_ok=True)
            final.write_bytes(data)
            done_dir = ctx.inbox / "_processed"
            done_dir.mkdir(exist_ok=True)
            dest = done_dir / src.name
            if dest.exists():
                dest = done_dir / f"{src.stem}--{datetime.datetime.now():%Y%m%d%H%M%S}{src.suffix}"
            shutil.move(str(src), str(dest))
            s["status"] = "done"
            s["ingested"] = {"date": today, "original": src.name, "original_size": f"{sw}x{sh}",
                             "kb": kb, "quality": q}
        if dry:  # 檔案還沒換，佔位圖與最終路徑的引用都檢查
            refs = check_refs_alt(ctx, s, ph_suffix) + check_refs_alt(ctx, s, final_suffix)
        else:
            refs = check_refs_alt(ctx, s, final_suffix)
        if refs == 0:
            ctx.warn("程式碼裡找不到這張圖的引用（佔位圖或最終路徑都沒有）")
            notes.append("沒有引用")
        if s["method"] == "B" and not (s.get("source") or {}).get("url"):
            ctx.warn("圖庫照片還沒記錄來源網址與授權（source）")
            notes.append("缺來源")
        rows.append((sid, "預覽" if dry else "完成", f"{sw}×{sh}", f"{W}×{H}", str(kb), str(q),
                     "是" if crop else "", "、".join(notes)))

    if ctx.inbox.is_dir():
        for p in sorted(ctx.inbox.iterdir()):
            if p.is_file() and p.suffix.lower() in INBOX_EXT and p.stem.lower() not in known:
                ctx.warn(f"inbox 有清單外的檔案：{p.name}（檔名要等於 id）")

    if not dry:
        ctx.save_plan()
        report = ctx.plan_path.parent / "ingest-report.md"
        lines = [f"# 圖片回收報告（{today}）", "",
                 "| id | 結果 | 原始尺寸 | 輸出尺寸 | KB | 品質 | 裁切 | 備註 |", "|---|---|---|---|---|---|---|---|"]
        lines += ["| " + " | ".join(r) + " |" for r in rows]
        lines += ["", f"錯誤 {ctx.errors}，警告 {ctx.warnings}。佔位圖檔沒有刪除，確認頁面正常後可自行移除。", ""]
        report.write_text("\n".join(lines), encoding="utf-8")
        print(f"\n報告：{report.relative_to(ctx.root).as_posix()}")
    summary(ctx)


# ---------------------------------------------------------------- credits

def cmd_credits(ctx):
    rows = []
    for s in ctx.plan.get("slots", []):
        if s.get("method") != "B":
            continue
        src = s.get("source") or {}
        if not src.get("url") or not src.get("license"):
            ctx.warn(f"{s.get('id')}：來源或授權未填")
        rows.append("| {id} | {final} | {site} | {author} | {url} | {license} | {downloaded} |".format(
            id=s.get("id", ""), final=s.get("final", ""), site=src.get("site", ""),
            author=f"[{src.get('author')}]({src['author_url']})" if src.get("author_url") else src.get("author", ""),
            url=src.get("url", ""),
            license=f"[{src.get('license')}]({src['license_url']})" if src.get("license_url") else src.get("license", ""),
            downloaded=src.get("downloaded", "")))
    out = ctx.plan_path.parent / "CREDITS.md"
    text = ["# 圖庫照片來源與授權", "", f"專案：{ctx.plan.get('project', '')}｜產生日期：{datetime.date.today().isoformat()}", "",
            "| id | 檔案 | 網站 | 作者 | 照片網址 | 授權 | 下載日期 |", "|---|---|---|---|---|---|---|", *rows, ""]
    out.write_text("\n".join(text), encoding="utf-8")
    print(f"已寫入 {out.relative_to(ctx.root).as_posix()}（{len(rows)} 張）")
    summary(ctx)


# ---------------------------------------------------------------- audit

def cmd_audit(ctx):
    Image, _ = need_pillow()
    validate_slots(ctx)
    print("\n檢查成品與引用")
    ph_names = set()
    for s in ctx.plan.get("slots", []):
        if s.get("method") not in FILE_METHODS or not s.get("final"):
            if s.get("method") == "A" and s.get("status") != "done":
                print(f"▸ {s.get('id')}：A 類尚未完成")
            continue
        sid = s["id"]
        print(f"▸ {sid}")
        if s.get("placeholder"):
            ph_names.add(Path(s["placeholder"]).name)
        final = ctx.abs(s["final"])
        if not final.exists():
            ctx.warn(f"還沒有成品（狀態 {s.get('status', 'planned')}）")
            continue
        with Image.open(final) as im:
            if im.format != "WEBP":
                ctx.err(f"成品不是 WebP（{im.format}）")
            if im.size != (s["width"], s["height"]):
                ctx.err(f"尺寸 {im.size[0]}×{im.size[1]}，規格 {s['width']}×{s['height']}")
        kb = final.stat().st_size / 1024
        max_kb = int(s.get("max_kb", ctx.d_max_kb))
        if kb > max_kb:
            ctx.warn(f"{kb:.1f} KB 超過上限 {max_kb} KB")
        ph_suffix = ctx.suffix(s["placeholder"])
        for f in ctx.text_files():
            c = read_text(f)
            if c and ph_suffix in c:
                ctx.err(f"{f.relative_to(ctx.root).as_posix()} 仍引用佔位圖 {ph_suffix}")
        if check_refs_alt(ctx, s, ctx.suffix(s["final"])) == 0:
            ctx.warn("程式碼裡沒有引用這張成品")
    # 清單外的佔位圖引用
    pat = re.compile(r"[\w./-]+\.placeholder\.svg")
    for f in ctx.text_files():
        c = read_text(f)
        if not c:
            continue
        for m in pat.finditer(c):
            if Path(m.group(0)).name not in ph_names:
                ctx.warn(f"{f.relative_to(ctx.root).as_posix()}：引用了清單外的佔位圖 {m.group(0)}")
    summary(ctx)


# ----------------------------------------------------------------

def summary(ctx):
    print(f"\n錯誤 {ctx.errors}，警告 {ctx.warnings}")
    if ctx.errors:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description="web-image-planner 圖片清單工具")
    ap.add_argument("command", choices=["validate", "placeholders", "ingest", "credits", "audit"])
    ap.add_argument("--plan", default="docs/image-plan/image-plan.json")
    ap.add_argument("--root", help="專案根目錄（預設為目前目錄）")
    ap.add_argument("--force", action="store_true", help="placeholders：覆蓋既有佔位圖")
    ap.add_argument("--dry-run", action="store_true", help="ingest：只預覽，不寫任何檔案")
    ap.add_argument("--allow-upscale", action="store_true", help="ingest：解析度不足時仍放大")
    ap.add_argument("--no-crop", action="store_true", help="ingest：比例不符時略過，不裁切")
    args = ap.parse_args()
    ctx = Ctx(args)
    if args.command == "validate":
        cmd_validate(ctx)
    elif args.command == "placeholders":
        cmd_placeholders(ctx, args.force)
    elif args.command == "ingest":
        cmd_ingest(ctx, args.dry_run, args.allow_upscale, args.no_crop)
    elif args.command == "credits":
        cmd_credits(ctx)
    elif args.command == "audit":
        cmd_audit(ctx)


if __name__ == "__main__":
    main()
