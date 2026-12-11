import io
import os
import re
import uuid
import shutil
import textwrap
import traceback
import subprocess
import urllib.request
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple

import edge_tts
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from PIL import Image, ImageDraw, ImageFont

app = FastAPI(title="Media Factory Video Renderer")

BRAND_NAME = os.getenv("BRAND_NAME", "MEDIA FACTORY").strip() or "MEDIA FACTORY"

OUTPUT_DIR = Path("/data/videos")
ICON_CACHE_DIR = OUTPUT_DIR / "icons_cache"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
ICON_CACHE_DIR.mkdir(parents=True, exist_ok=True)

FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

ACCENTS = {
    "blue": ("#38BDF8", "#0C192C"),
    "green": ("#34D399", "#09211B"),
    "amber": ("#FBBF24", "#241909"),
    "purple": ("#C084FC", "#1B102B"),
    "red": ("#F87171", "#260E13"),
}

TECH_SPECS: Dict[str, Dict[str, str]] = {
    "postgresql": {
        "name": "PostgreSQL",
        "color": "#38BDF8",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/postgresql/postgresql-original.png",
    },
    "redis": {
        "name": "Redis",
        "color": "#F87171",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/redis/redis-original.png",
    },
    "docker": {
        "name": "Docker",
        "color": "#38BDF8",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/docker/docker-original.png",
    },
    "python": {
        "name": "Python",
        "color": "#FBBF24",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/python/python-original.png",
    },
    "fastapi": {
        "name": "FastAPI",
        "color": "#34D399",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/fastapi/fastapi-original.png",
    },
    "rabbitmq": {
        "name": "RabbitMQ",
        "color": "#FB923C",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/rabbitmq/rabbitmq-original.png",
    },
    "nginx": {
        "name": "NGINX",
        "color": "#34D399",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/nginx/nginx-original.png",
    },
    "kubernetes": {
        "name": "Kubernetes",
        "color": "#60A5FA",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/kubernetes/kubernetes-original.png",
    },
    "nodejs": {
        "name": "Node.js",
        "color": "#4ADE80",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/nodejs/nodejs-original.png",
    },
    "go": {
        "name": "Go",
        "color": "#22D3EE",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/go/go-original.png",
    },
    "linux": {
        "name": "Linux",
        "color": "#FBBF24",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/linux/linux-original.png",
    },
    "mysql": {
        "name": "MySQL",
        "color": "#38BDF8",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/mysql/mysql-original.png",
    },
    "mongodb": {
        "name": "MongoDB",
        "color": "#4ADE80",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/mongodb/mongodb-original.png",
    },
    "prometheus": {
        "name": "Prometheus",
        "color": "#F87171",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/prometheus/prometheus-original.png",
    },
    "php": {
        "name": "PHP",
        "color": "#A78BFA",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/php/php-original.png",
    },
    "typescript": {
        "name": "TypeScript",
        "color": "#60A5FA",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/typescript/typescript-original.png",
    },
    "javascript": {
        "name": "JavaScript",
        "color": "#FACC15",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/javascript/javascript-original.png",
    },
    "graphql": {
        "name": "GraphQL",
        "color": "#F472B6",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/graphql/graphql-plain.png",
    },
    "kafka": {
        "name": "Kafka",
        "color": "#E2E8F0",
        "url": "https://cdn.jsdelivr.net/gh/devicons/devicon@latest/icons/apachekafka/apachekafka-original.png",
    },
}

TECH_ALIASES: List[Tuple[str, str]] = [
    ("postgres", "postgresql"),
    ("pgbouncer", "postgresql"),
    ("sql", "postgresql"),
    ("redis", "redis"),
    ("caché", "redis"),
    ("cache", "redis"),
    ("docker", "docker"),
    ("contenedor", "docker"),
    ("fastapi", "fastapi"),
    ("python", "python"),
    ("orm", "python"),
    ("rabbitmq", "rabbitmq"),
    ("cola", "rabbitmq"),
    ("queue", "rabbitmq"),
    ("kafka", "kafka"),
    ("event", "kafka"),
    ("nginx", "nginx"),
    ("gateway", "nginx"),
    ("proxy", "nginx"),
    ("http", "nginx"),
    ("kubernetes", "kubernetes"),
    ("k8s", "kubernetes"),
    ("node", "nodejs"),
    ("jwt", "nodejs"),
    ("golang", "go"),
    (" go ", "go"),
    ("linux", "linux"),
    ("mysql", "mysql"),
    ("mongo", "mongodb"),
    ("prometheus", "prometheus"),
    ("observabilidad", "prometheus"),
    ("métrica", "prometheus"),
    ("php", "php"),
    ("laravel", "php"),
    ("symfony", "php"),
    ("typescript", "typescript"),
    ("javascript", "javascript"),
    ("graphql", "graphql"),
]

KEYWORDS = {
    "def", "async", "await", "return", "if", "elif", "else", "for", "while",
    "try", "except", "raise", "import", "from", "class", "const", "let", "var",
    "function", "func", "go", "defer", "SELECT", "FROM", "WHERE", "INSERT",
    "INTO", "VALUES", "UPDATE", "DELETE", "CREATE", "INDEX", "CONCURRENTLY",
    "JOIN", "LEFT", "ON", "GROUP", "BY", "ORDER", "LIMIT", "SET", "GET",
    "EXPIRE", "SETNX", "EVAL", "HSET", "LPUSH", "PUBLISH", "BEGIN", "COMMIT",
    "FOR", "SKIP", "LOCKED", "True", "False", "None", "null", "true", "false"
}


class Scene(BaseModel):
    tag: Optional[str] = ""
    title: str
    subtitle: Optional[str] = ""
    narration: str
    tech_icons: Optional[List[str]] = []
    metric: Optional[Dict[str, Any]] = None
    diagram: Optional[Dict[str, Any]] = None
    comparison: Optional[Dict[str, Any]] = None
    code_lang: Optional[str] = "PYTHON"
    code: Optional[str] = ""
    bullets: Optional[List[str]] = []
    takeaway: Optional[str] = ""


class RenderRequest(BaseModel):
    topic: Optional[str] = "Ingeniería de Software"
    voice: Optional[str] = "es-MX-JorgeNeural"
    scenes: List[Scene]


def load_font(path: str, size: int, fallback: str = FONT_REGULAR) -> ImageFont.FreeTypeFont:
    target = path if os.path.exists(path) else fallback
    return ImageFont.truetype(target, size)


def text_size(font: ImageFont.FreeTypeFont, text: str) -> Tuple[int, int]:
    if not text:
        return (0, 0)
    bbox = font.getbbox(text)
    return (bbox[2] - bbox[0], bbox[3] - bbox[1])


def fit_line(font: ImageFont.FreeTypeFont, text: str, max_w: int) -> str:
    clean = " ".join(str(text).split())
    if text_size(font, clean)[0] <= max_w:
        return clean
    while len(clean) > 3 and text_size(font, clean + "…")[0] > max_w:
        clean = clean[:-1]
    return clean.rstrip() + "…"


def run_cmd(cmd: List[str]) -> str:
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"Error ejecutando {cmd[0]}: {res.stderr.strip()}")
    return res.stdout.strip()


def get_duration(file_path: Path) -> float:
    out = run_cmd([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_path)
    ])
    return float(out)


def normalize_tech_key(raw: str) -> Optional[str]:
    low = f" {str(raw).lower().strip()} "
    clean = str(raw).lower().strip()
    if clean in TECH_SPECS:
        return clean
    for alias, canonical in TECH_ALIASES:
        if alias in low:
            return canonical
    return None


def detect_scene_techs(scene: Scene, topic: str) -> List[str]:
    found: List[str] = []
    for item in (scene.tech_icons or []):
        k = normalize_tech_key(item)
        if k and k not in found:
            found.append(k)

    corpus = f" {topic} {scene.title} {scene.subtitle} {scene.code_lang} {scene.code} "
    if scene.diagram and scene.diagram.get("nodes"):
        for n in scene.diagram["nodes"]:
            lbl = n.get("label", "") if isinstance(n, dict) else str(n)
            corpus += f" {lbl} "

    low_corpus = corpus.lower()
    for alias, canonical in TECH_ALIASES:
        if alias in low_corpus and canonical not in found:
            found.append(canonical)

    if not found:
        found = ["postgresql", "redis", "docker"]
    return found[:3]


def build_fallback_emblem(key: str, size: int) -> Image.Image:
    spec = TECH_SPECS.get(key, {"name": key.upper(), "color": "#38BDF8"})
    accent = spec["color"]
    badge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(badge)
    d.rounded_rectangle([2, 2, size - 3, size - 3], radius=12, fill="#111C30", outline=accent, width=2)
    initials = spec["name"][:3].upper()
    f = load_font(FONT_MONO_BOLD, max(14, size // 3))
    tw, th = text_size(f, initials)
    d.text(((size - tw) // 2, (size - th) // 2 - 2), initials, font=f, fill=accent)
    return badge


def get_tech_logo(key: str, size: int = 44) -> Image.Image:
    canonical = normalize_tech_key(key) or key.lower().strip()
    cache_file = ICON_CACHE_DIR / f"{canonical}.png"

    if not cache_file.exists() and canonical in TECH_SPECS:
        url = TECH_SPECS[canonical]["url"]
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "MediaFactoryRenderer/1.0"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                data = resp.read()
            pil_check = Image.open(io.BytesIO(data)).convert("RGBA")
            pil_check.save(cache_file, "PNG")
        except Exception:
            pass

    if cache_file.exists():
        try:
            raw_img = Image.open(cache_file).convert("RGBA")
            return raw_img.resize((size, size), Image.Resampling.LANCZOS)
        except Exception:
            pass

    return build_fallback_emblem(canonical, size)


def draw_editorial_canvas(img: Image.Image, draw: ImageDraw.Draw):
    W, H = img.size
    draw.ellipse([-180, -240, 620, 320], fill="#0C1526")
    draw.ellipse([480, -220, 1260, 280], fill="#0A1924")
    for gx in range(72, W - 56, 52):
        for gy in range(72, H - 56, 52):
            draw.point((gx, gy), fill="#1A2436")


def render_tech_strip(img: Image.Image, draw: ImageDraw.Draw, scene: Scene, topic: str, top: int) -> int:
    height = 96
    bottom = top + height
    draw.rectangle([72, top, 1008, bottom], fill="#0C121E", outline="#1E293B", width=1)
    draw.rectangle([72, top, 76, bottom], fill="#38BDF8")

    techs = detect_scene_techs(scene, topic)
    f_lbl = load_font(FONT_MONO_BOLD, 17)
    f_tech = load_font(FONT_BOLD, 21)
    draw.text((94, top + 12), "STACK TECNOLÓGICO", font=f_lbl, fill="#64748B")

    cx = 94
    for tk in techs:
        logo = get_tech_logo(tk, size=38)
        img.paste(logo, (cx, top + 42), logo)
        tname = TECH_SPECS.get(tk, {}).get("name", tk.capitalize())
        draw.text((cx + 46, top + 49), tname, font=f_tech, fill="#E2E8F0")
        cx += 46 + text_size(f_tech, tname)[0] + 26
        if cx > 640:
            break

    # Bloque derecho: métrica de impacto si existe o se detecta en el subtítulo
    metric = scene.metric or {}
    before_v = str(metric.get("before") or "").strip()
    after_v = str(metric.get("after") or "").strip()
    m_label = str(metric.get("label") or "").strip()

    if not after_v:
        m = re.search(r'(\d+(?:[.,]\d+)?\s*(?:ms|s|req/s|%|x|MB|GB))', f"{scene.subtitle} {scene.title}")
        if m:
            after_v = m.group(1)
            m_label = "MÉTRICA CLAVE"

    if after_v:
        draw.line([675, top + 14, 675, bottom - 14], fill="#1E293B", width=1)
        f_mlbl = load_font(FONT_MONO_BOLD, 17)
        f_mval = load_font(FONT_MONO_BOLD, 23)
        draw.text((694, top + 12), fit_line(f_mlbl, (m_label or "IMPACTO").upper(), 295), font=f_mlbl, fill="#64748B")
        val_str = f"{before_v} → {after_v}" if before_v else after_v
        draw.text((694, top + 46), fit_line(f_mval, val_str, 298), font=f_mval, fill="#34D399")

    return bottom


def draw_flow_connector(draw: ImageDraw.Draw, x1: int, x2: int, y: int, label: str, font: ImageFont.FreeTypeFont):
    if x2 <= x1 + 12:
        return
    draw.line([x1, y, x2 - 10, y], fill="#475569", width=3)
    draw.polygon([(x2, y), (x2 - 11, y - 6), (x2 - 11, y + 6)], fill="#38BDF8")
    if label:
        lbl = fit_line(font, label, max(70, (x2 - x1) + 46))
        lw, lh = text_size(font, lbl)
        mx = (x1 + x2) // 2
        draw.text((mx - lw // 2, y - lh - 10), lbl, font=font, fill="#7DD3FC")


def render_diagram(img: Image.Image, draw: ImageDraw.Draw, diagram: Dict[str, Any], top: int, height: int) -> int:
    raw_nodes = diagram.get("nodes") or []
    arrows = diagram.get("arrows") or []
    if not raw_nodes:
        return top

    bottom = top + height
    nodes = []
    default_colors = ["blue", "green", "amber", "purple"]
    for i, n in enumerate(raw_nodes[:4]):
        if isinstance(n, str):
            nodes.append({"label": n, "sub": "", "color": default_colors[i % 4], "tech": normalize_tech_key(n)})
        elif isinstance(n, dict):
            lbl = str(n.get("label") or n.get("name") or f"Nodo {i+1}")
            tech_hint = str(n.get("tech") or lbl)
            nodes.append({
                "label": lbl,
                "sub": str(n.get("sub") or n.get("detail") or ""),
                "color": str(n.get("color") or default_colors[i % 4]).lower(),
                "tech": normalize_tech_key(tech_hint),
            })

    f_sec = load_font(FONT_MONO_BOLD, 20)
    draw.text((72, top), "ARQUITECTURA DEL FLUJO", font=f_sec, fill="#64748B")

    f_lbl = load_font(FONT_BOLD, 26)
    f_sub = load_font(FONT_MONO, 21)
    f_arr = load_font(FONT_MONO, 19)

    area_top = top + 34
    area_h = bottom - area_top
    count = len(nodes)

    if count <= 3:
        gap = 78 if count > 1 else 0
        total_w = 1008 - 72
        box_w = (total_w - gap * (count - 1)) // count
        box_h = area_h
        by = area_top

        for i, node in enumerate(nodes):
            bx = 72 + i * (box_w + gap)
            accent, bg_tint = ACCENTS.get(node["color"], ACCENTS["blue"])
            draw.rectangle([bx, by, bx + box_w, by + box_h], fill=bg_tint, outline="#1E293B", width=1)
            draw.rectangle([bx, by, bx + box_w, by + 4], fill=accent)

            # Logo real de la tecnología del nodo
            logo_key = node["tech"] or ["nginx", "redis", "postgresql"][i % 3]
            logo = get_tech_logo(logo_key, size=54)
            img.paste(logo, (bx + (box_w - 54) // 2, by + 24), logo)

            lbl = fit_line(f_lbl, node["label"], box_w - 22)
            lw, _ = text_size(f_lbl, lbl)
            draw.text((bx + (box_w - lw) // 2, by + 92), lbl, font=f_lbl, fill="#F8FAFC")

            if node["sub"]:
                sub = fit_line(f_sub, node["sub"], box_w - 22)
                sw, _ = text_size(f_sub, sub)
                draw.text((bx + (box_w - sw) // 2, by + 136), sub, font=f_sub, fill=accent)

            if i < count - 1:
                arr_lbl = str(arrows[i]) if i < len(arrows) else ""
                draw_flow_connector(draw, bx + box_w + 8, bx + box_w + gap - 8, by + box_h // 2 + 4, arr_lbl, f_arr)
    else:
        col_gap = 82
        row_gap = 24
        box_w = (1008 - 72 - col_gap) // 2
        box_h = (area_h - row_gap) // 2
        positions = [
            (72, area_top),
            (72 + box_w + col_gap, area_top),
            (72 + box_w + col_gap, area_top + box_h + row_gap),
            (72, area_top + box_h + row_gap),
        ]
        for i, node in enumerate(nodes):
            bx, by = positions[i]
            accent, bg_tint = ACCENTS.get(node["color"], ACCENTS["blue"])
            draw.rectangle([bx, by, bx + box_w, by + box_h], fill=bg_tint, outline="#1E293B", width=1)
            draw.rectangle([bx, by, bx + 4, by + box_h], fill=accent)

            logo_key = node["tech"] or ["nginx", "redis", "postgresql", "docker"][i % 4]
            logo = get_tech_logo(logo_key, size=42)
            img.paste(logo, (bx + 18, by + (box_h - 42) // 2), logo)

            lbl = fit_line(f_lbl, node["label"], box_w - 82)
            draw.text((bx + 72, by + 18), lbl, font=f_lbl, fill="#F8FAFC")
            if node["sub"]:
                sub = fit_line(f_sub, node["sub"], box_w - 82)
                draw.text((bx + 72, by + 58), sub, font=f_sub, fill=accent)

        draw_flow_connector(draw, 72 + box_w + 8, 72 + box_w + col_gap - 8, area_top + box_h // 2, str(arrows[0]) if arrows else "", f_arr)

    return bottom


def render_comparison(draw: ImageDraw.Draw, comp: Dict[str, Any], top: int, height: int) -> int:
    bottom = top + height
    bad_title = str(comp.get("bad_title") or "Sin Optimizar")
    good_title = str(comp.get("good_title") or "En Producción")
    bad_items = [str(x) for x in (comp.get("bad_items") or [])][:4]
    good_items = [str(x) for x in (comp.get("good_items") or [])][:4]

    mid = 540
    draw.line([mid, top + 6, mid, bottom - 6], fill="#1E293B", width=2)

    f_eyebrow = load_font(FONT_MONO_BOLD, 20)
    f_head = load_font(FONT_BOLD, 28)
    f_item = load_font(FONT_REGULAR, 26)

    draw.text((72, top), "✕  ANTES", font=f_eyebrow, fill="#F87171")
    draw.text((72, top + 30), fit_line(f_head, bad_title, 435), font=f_head, fill="#FECACA")
    draw.line([72, top + 72, mid - 28, top + 72], fill="#3F1D24", width=2)

    draw.text((mid + 28, top), "✓  DESPUÉS", font=f_eyebrow, fill="#34D399")
    draw.text((mid + 28, top + 30), fit_line(f_head, good_title, 435), font=f_head, fill="#A7F3D0")
    draw.line([mid + 28, top + 72, 1008, top + 72], fill="#13382E", width=2)

    y_row = top + 94
    rows = max(1, max(len(bad_items), len(good_items)))
    step_y = max(56, (bottom - y_row) // rows)

    for idx in range(rows):
        if idx < len(bad_items):
            lines = textwrap.wrap(bad_items[idx], width=31)[:2]
            draw.text((72, y_row), "—", font=f_item, fill="#F87171")
            for li, ltxt in enumerate(lines):
                draw.text((104, y_row + li * 31), ltxt, font=f_item, fill="#CBD5E1")
        if idx < len(good_items):
            lines = textwrap.wrap(good_items[idx], width=31)[:2]
            draw.text((mid + 28, y_row), "▸", font=f_item, fill="#34D399")
            for li, ltxt in enumerate(lines):
                draw.text((mid + 56, y_row + li * 31), ltxt, font=f_item, fill="#F8FAFC")
        y_row += step_y

    return bottom


def tokenize_code(line: str) -> List[Tuple[str, str]]:
    stripped = line.lstrip()
    if stripped.startswith("#") or stripped.startswith("//") or stripped.startswith("--"):
        return [(line, "#64748B")]

    tokens: List[Tuple[str, str]] = []
    pattern = re.compile(r'(".*?"|\'.*?\'|@[A-Za-z0-9_.]+|\b\d+(?:\.\d+)?\b|\b[A-Za-z_][A-Za-z0-9_]*\b|[^\sA-Za-z0-9_"\'@]+|\s+)')
    for match in pattern.finditer(line):
        tok = match.group(0)
        if tok.startswith('"') or tok.startswith("'"):
            tokens.append((tok, "#7DD3FC"))
        elif tok.startswith("@"):
            tokens.append((tok, "#FBBF24"))
        elif tok in KEYWORDS:
            tokens.append((tok, "#F472B6"))
        elif tok.isdigit() or re.match(r'^\d+\.\d+$', tok):
            tokens.append((tok, "#FBBF24"))
        elif tok.isupper() and len(tok) > 1:
            tokens.append((tok, "#FBBF24"))
        elif tok.isidentifier():
            tokens.append((tok, "#A7F3D0"))
        else:
            tokens.append((tok, "#CBD5E1"))
    return tokens


def wrap_code_lines(code: str) -> List[str]:
    wrapped: List[str] = []
    for raw_line in code.splitlines():
        if not raw_line.strip():
            wrapped.append("")
        else:
            wrapped.extend(textwrap.wrap(raw_line, width=45, replace_whitespace=False))
    return wrapped


def measure_code_height(code: str, max_h: int) -> Tuple[int, List[str], int, int]:
    wrapped_lines = wrap_code_lines(code)
    header_h = 50
    avail_h = max(140, max_h - (header_h + 24))
    max_lines = max(4, avail_h // 34)
    lines_to_draw = wrapped_lines[:max_lines]
    font_sz = 27 if len(lines_to_draw) <= 10 else 24
    line_step = 40 if font_sz == 27 else 34
    total_h = header_h + 24 + len(lines_to_draw) * line_step + 14
    return (total_h, lines_to_draw, font_sz, line_step)


def render_code_block(img: Image.Image, draw: ImageDraw.Draw, code: str, lang: str, top: int, max_h: int) -> int:
    total_h, lines_to_draw, font_sz, line_step = measure_code_height(code, max_h)
    actual_bottom = top + total_h
    header_h = 50

    draw.rectangle([72, top, 1008, actual_bottom], fill="#0C111D", outline="#1E293B", width=1)
    draw.rectangle([72, top, 1008, top + header_h], fill="#111827")
    draw.line([72, top + header_h, 1008, top + header_h], fill="#1E293B", width=1)

    draw.ellipse([96, top + 19, 110, top + 33], fill="#475569")
    draw.ellipse([120, top + 19, 134, top + 33], fill="#475569")
    draw.ellipse([144, top + 19, 158, top + 33], fill="#475569")

    # Logo del lenguaje en cabecera del editor
    lang_key = normalize_tech_key(lang)
    f_lang = load_font(FONT_MONO_BOLD, 20)
    badge = (lang or "CODE").upper()[:22]
    bw, _ = text_size(f_lang, badge)
    draw.text((984 - bw, top + 14), badge, font=f_lang, fill="#94A3B8")
    if lang_key:
        lang_logo = get_tech_logo(lang_key, size=26)
        img.paste(lang_logo, (984 - bw - 36, top + 12), lang_logo)

    f_code = load_font(FONT_MONO, font_sz)
    f_num = load_font(FONT_MONO, font_sz - 3)

    cy = top + header_h + 18
    gutter_x = 144
    draw.line([gutter_x, top + header_h + 8, gutter_x, actual_bottom - 12], fill="#172033", width=1)

    for idx, line in enumerate(lines_to_draw, start=1):
        draw.text((90, cy + 2), f"{idx:02d}", font=f_num, fill="#475569")
        cx = gutter_x + 18
        for tok, color in tokenize_code(line):
            if cx > 984:
                break
            draw.text((cx, cy), tok, font=f_code, fill=color)
            cx += text_size(f_code, tok)[0]
        cy += line_step

    return actual_bottom


def measure_bullets_height(bullets: List[str], item_gap: int = 24) -> int:
    items = [b.strip() for b in bullets if b and b.strip()][:3]
    if not items:
        return 0
    total = 0
    for i, item in enumerate(items):
        wrapped = textwrap.wrap(item, width=54)[:2]
        total += len(wrapped) * 36
        if i < len(items) - 1:
            total += item_gap
    return total


def render_editorial_points(draw: ImageDraw.Draw, bullets: List[str], top: int, item_gap: int = 24) -> int:
    items = [b.strip() for b in bullets if b and b.strip()][:3]
    if not items:
        return top

    f_idx = load_font(FONT_MONO_BOLD, 24)
    f_txt = load_font(FONT_REGULAR, 27)
    accents = ["#38BDF8", "#34D399", "#FBBF24"]

    max_x = 915 if top > 960 else 1008
    wrap_chars = 52 if max_x == 915 else 60

    cy = top
    for i, item in enumerate(items):
        accent = accents[i % 3]
        wrapped = textwrap.wrap(item, width=wrap_chars)[:2]
        block_h = len(wrapped) * 36

        draw.rectangle([72, cy + 4, 76, cy + block_h - 2], fill=accent)
        draw.text((94, cy + 2), f"0{i + 1}", font=f_idx, fill=accent)

        ty = cy
        for wline in wrapped:
            draw.text((144, ty), wline, font=f_txt, fill="#E2E8F0")
            ty += 36

        cy += block_h
        if i < len(items) - 1:
            mid_y = cy + item_gap // 2
            draw.line([72, mid_y, max_x, mid_y], fill="#151E2E", width=1)
            cy += item_gap

    return cy


def render_slide(scene: Scene, index: int, total: int, topic: str, out_img: Path):
    W, H = 1080, 1920
    img = Image.new("RGB", (W, H), "#080B12")
    draw = ImageDraw.Draw(img)
    draw_editorial_canvas(img, draw)

    f_brand = load_font(FONT_BOLD, 24)
    f_topic = load_font(FONT_REGULAR, 23)
    f_step = load_font(FONT_MONO_BOLD, 23)
    f_eyebrow = load_font(FONT_MONO_BOLD, 22)
    f_title = load_font(FONT_BOLD, 52)
    f_sub = load_font(FONT_REGULAR, 27)

    # 1. Cabecera superior
    brand_w, _ = text_size(f_brand, BRAND_NAME)
    sep_x = max(268, 96 + brand_w + 20)
    topic_x = sep_x + 18
    topic_max_w = max(200, 846 - topic_x)
    draw.rectangle([72, 94, 82, 104], fill="#38BDF8")
    draw.text((96, 86), BRAND_NAME, font=f_brand, fill="#F8FAFC")
    draw.line([sep_x, 86, sep_x, 114], fill="#334155", width=2)
    draw.text((topic_x, 87), fit_line(f_topic, topic, topic_max_w), font=f_topic, fill="#94A3B8")

    step_cur = f"{index:02d}"
    step_tot = f" / {total:02d}"
    w_cur, _ = text_size(f_step, step_cur)
    w_tot, _ = text_size(f_step, step_tot)
    x_step = 1008 - (w_cur + w_tot)
    draw.text((x_step, 87), step_cur, font=f_step, fill="#38BDF8")
    draw.text((x_step + w_cur, 87), step_tot, font=f_step, fill="#475569")

    draw.rectangle([72, 130, 1008, 134], fill="#151E2E")
    fill_w = int((1008 - 72) * (index / max(1, total)))
    draw.rectangle([72, 130, 72 + fill_w, 134], fill="#38BDF8")

    # 2. Título y subtítulo
    tag_text = (scene.tag or "ARQUITECTURA DE SOFTWARE").upper()
    draw.rectangle([72, 174, 104, 178], fill="#38BDF8")
    draw.text((118, 164), fit_line(f_eyebrow, tag_text, 880), font=f_eyebrow, fill="#38BDF8")

    title_lines = textwrap.wrap(scene.title, width=26)[:2]
    y_cursor = 204
    for line in title_lines:
        draw.text((72, y_cursor), line, font=f_title, fill="#FFFFFF")
        y_cursor += 60

    if scene.subtitle:
        sub_lines = textwrap.wrap(scene.subtitle, width=54)[:2]
        y_cursor += 4
        for sline in sub_lines:
            draw.text((72, y_cursor), sline, font=f_sub, fill="#94A3B8")
            y_cursor += 35

    y_cursor += 16
    draw.line([72, y_cursor, 1008, y_cursor], fill="#1E293B", width=1)

    # 3. Distribución vertical dinámica (cero espacios muertos grandes)
    work_top = y_cursor + 22
    safe_bottom = 1605

    has_diagram = bool(scene.diagram and scene.diagram.get("nodes"))
    has_comp = bool(scene.comparison and (scene.comparison.get("bad_items") or scene.comparison.get("good_items")))
    raw_code = (scene.code or "").strip()
    has_code = bool(raw_code)
    bullets = list(scene.bullets or [])
    if not bullets and not has_code and not has_diagram and not has_comp:
        bullets = textwrap.wrap(scene.narration, width=90)[:3]

    # Siempre incluir tira tecnológica (96px) + conclusión inferior (114px)
    tech_h = 96
    takeaway_h = 114
    vis_h = 270 if ((has_diagram or has_comp) and has_code) else (390 if (has_diagram or has_comp) else 0)
    code_max_h = 370 if ((has_diagram or has_comp) and has_code) else (470 if has_code else 0)
    code_h = measure_code_height(raw_code, code_max_h)[0] if has_code else 0
    bullets_h = measure_bullets_height(bullets, item_gap=24)

    active_blocks = 2 + (1 if vis_h else 0) + (1 if code_h else 0) + (1 if bullets_h else 0)
    used_h = tech_h + vis_h + code_h + bullets_h + takeaway_h
    avail_h = safe_bottom - work_top
    slack = max(0, avail_h - used_h)

    # Absorber holgura ampliando diagramas/comparativas y repartiendo aire equilibrado
    if vis_h > 0 and slack > 140:
        extra_vis = min(130, slack // 2)
        vis_h += extra_vis
        slack -= extra_vis

    if bullets_h > 0 and len(bullets) > 1 and slack > 120:
        extra_bullet_gap = min(22, slack // (len(bullets) + 1))
        bullets_h = measure_bullets_height(bullets, item_gap=24 + extra_bullet_gap)
        slack = max(0, avail_h - (tech_h + vis_h + code_h + bullets_h + takeaway_h))
    else:
        extra_bullet_gap = 0

    gap = min(46, max(22, slack // max(1, active_blocks - 1)))

    # Renderizar bloques encadenados sin huecos artificiales
    cy = render_tech_strip(img, draw, scene, topic, work_top)

    if has_comp:
        cy = render_comparison(draw, scene.comparison, cy + gap, vis_h)
    elif has_diagram:
        cy = render_diagram(img, draw, scene.diagram, cy + gap, vis_h)

    if has_code:
        cy = render_code_block(img, draw, raw_code, scene.code_lang or "CODE", cy + gap, code_max_h)

    if bullets:
        cy = render_editorial_points(draw, bullets, cy + gap, item_gap=24 + extra_bullet_gap)

    # 4. Conclusión inferior anclada dinámicamente al flujo (nunca con un hueco gigante encima)
    tk_top = min(safe_bottom - takeaway_h, cy + gap)
    takeaway_txt = (scene.takeaway or scene.narration).strip()
    draw.rectangle([72, tk_top, 915, tk_top + takeaway_h], fill="#0C1320")
    draw.rectangle([72, tk_top, 77, tk_top + takeaway_h], fill="#38BDF8")

    f_tk_lbl = load_font(FONT_MONO_BOLD, 20)
    f_tk_txt = load_font(FONT_REGULAR, 25)
    draw.text((96, tk_top + 12), "EN PRODUCCIÓN", font=f_tk_lbl, fill="#38BDF8")
    tk_lines = textwrap.wrap(takeaway_txt, width=56)[:2]
    ty = tk_top + 44
    for tl in tk_lines:
        draw.text((96, ty), tl, font=f_tk_txt, fill="#F1F5F9")
        ty += 31

    img.save(out_img, "PNG")


@app.post("/render")
async def render_video(req: RenderRequest):
    if not req.scenes:
        raise HTTPException(status_code=400, detail="La lista de escenas está vacía.")

    job_id = uuid.uuid4().hex[:12]
    work_dir = OUTPUT_DIR / f"tmp_{job_id}"
    work_dir.mkdir(parents=True, exist_ok=True)
    final_mp4 = OUTPUT_DIR / f"reel_{job_id}.mp4"

    try:
        segment_paths = []
        total = len(req.scenes)

        for idx, scene in enumerate(req.scenes, start=1):
            img_path = work_dir / f"slide_{idx:02d}.png"
            mp3_path = work_dir / f"audio_{idx:02d}.mp3"
            seg_path = work_dir / f"seg_{idx:02d}.mp4"

            render_slide(scene, idx, total, req.topic or "Ingeniería de Software", img_path)

            clean_narration = " ".join(scene.narration.split()).strip() or scene.title
            communicate = edge_tts.Communicate(clean_narration, req.voice)
            await communicate.save(str(mp3_path))

            audio_dur = get_duration(mp3_path) + 0.35

            run_cmd([
                "ffmpeg", "-y",
                "-loop", "1", "-i", str(img_path),
                "-i", str(mp3_path),
                "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage",
                "-r", "24", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k",
                "-t", f"{audio_dur:.2f}",
                str(seg_path)
            ])
            segment_paths.append(seg_path)

        concat_file = work_dir / "concat.txt"
        with open(concat_file, "w", encoding="utf-8") as f:
            for seg in segment_paths:
                f.write(f"file '{seg.resolve()}'\n")

        run_cmd([
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_file), "-c", "copy", str(final_mp4)
        ])

        duration = round(get_duration(final_mp4), 2)
        size_bytes = os.path.getsize(final_mp4)

        return {
            "status": "ok",
            "file_name": final_mp4.name,
            "file_path": str(final_mp4),
            "duration_seconds": duration,
            "file_size_bytes": size_bytes
        }
    except Exception as exc:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


@app.delete("/videos/{file_name}")
def delete_video(file_name: str):
    target = (OUTPUT_DIR / file_name).resolve()
    if target.parent != OUTPUT_DIR.resolve() or not target.exists():
        raise HTTPException(status_code=404, detail="Archivo no encontrado.")
    target.unlink()
    return {"deleted": file_name}
