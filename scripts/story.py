"""Las pantallas tipo historia de mi-wrapped (1080x1920).

Cada función arma el HTML de una pantalla. Solo usan totales: ningún nombre de proyecto.
"""
import datetime as dt
import html
import math

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre"]
GOLD, CREAM, BLUE, DEEP = "#D6AF36", "#FFE9A8", "#8FA9D1", "#3E5580"
# Los tonos del mapa de contribuciones, de menos a más commits.
LEVELS = ["rgba(214,175,54,.38)", "rgba(214,175,54,.60)", "rgba(214,175,54,.84)", "#FFE9A8"]
TOTAL_SCREENS = 6

# Dónde caen los dos brillos del fondo en cada pantalla (dorado y azul).
THEMES = {
    "cover": ("50% 48%", "0% 100%"),
    "commits": ("90% 12%", "0% 90%"),
    "projects": ("50% 52%", "100% 100%"),
    "clock": ("12% 18%", "80% 80%"),
    "arsenal": ("85% 85%", "0% 10%"),
    "install": ("50% 30%", "50% 100%"),
}

CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
html, body { width: 1080px; height: 1920px; overflow: hidden; background: #0A101D; }
body { font-family: 'Avenir Next', Avenir, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif; color: #FAF8F5;
  font-variant-numeric: lining-nums tabular-nums; }
main { position: relative; width: 1080px; height: 1920px; padding: 62px 84px 0; display: flex; flex-direction: column;
  align-items: center; text-align: center; }
.progress { display: flex; gap: 10px; width: 100%; }
.progress i { flex: 1; height: 7px; border-radius: 4px; background: rgba(250,248,245,.18); }
.progress i.on { background: #FAF8F5; }
.serie { margin-top: 40px; background: linear-gradient(135deg, #FFE9A8, #D6AF36); color: #0A101D; border-radius: 100px;
  padding: 13px 34px 12px; font-size: 28px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; }
.kicker { margin-top: 50px; font-size: 46px; color: #9DB4D6; }
.serif { font-family: Didot, 'Bodoni 72', 'Playfair Display', Georgia, serif; font-weight: 400; }
.gradient { background: linear-gradient(180deg, #FFF6DA 10%, #D6AF36 90%); -webkit-background-clip: text;
  background-clip: text; color: transparent; }
.giant { font-size: 330px; line-height: 1; letter-spacing: -.02em; }
.unit { font-size: 62px; font-weight: 600; margin-top: 4px; }
.title { font-size: 112px; line-height: 1.15; font-style: italic; margin-top: 6px; white-space: nowrap; padding: 0 8px; }
.fact { font-size: 46px; line-height: 1.38; }
.fact b { color: #FFE9A8; font-weight: 700; }
.small { font-size: 31px; line-height: 1.5; color: #9DB4D6; }
footer { position: absolute; left: 84px; right: 84px; bottom: 58px; display: flex; justify-content: space-between;
  font-size: 27px; color: #9DB4D6; }
.legend { display: flex; gap: 46px; margin-top: 22px; font-size: 30px; color: #9DB4D6; }
.legend span { display: flex; align-items: center; gap: 14px; }
.legend em { width: 22px; height: 22px; border-radius: 50%; }
.scale { display: flex; align-items: center; justify-content: flex-end; gap: 9px; width: 912px; margin-top: 18px;
  font-size: 23px; color: #7F93B5; }
.scale em { width: 23px; height: 23px; border-radius: 5px; }
.rows { width: 100%; margin-top: 52px; text-align: left; }
.lang { margin-bottom: 38px; }
.lang div { display: flex; justify-content: space-between; align-items: baseline; font-size: 46px; font-weight: 600; }
.lang small { font-size: 52px; color: #FFE9A8; }
.lang p { height: 20px; margin-top: 12px; border-radius: 10px; background: rgba(157,180,214,.14); overflow: hidden; }
.lang p i { display: block; height: 100%; border-radius: 10px; }
.label { margin-top: 34px; font-size: 24px; font-weight: 600; letter-spacing: .3em; text-transform: uppercase; color: #D6AF36; }
.chips { display: flex; flex-wrap: wrap; justify-content: center; gap: 20px; margin-top: 34px; }
.chip { border: 1.5px solid rgba(157,180,214,.45); border-radius: 100px; padding: 15px 30px 14px; font-size: 37px; font-weight: 600; }
.chip small { margin-left: 12px; font-size: 30px; color: #9DB4D6; font-weight: 500; }
.chip.top { border-color: #D6AF36; background: rgba(214,175,54,.17); }
.chip.top small { color: #FFE9A8; }
"""


def number(n):
    return f"{n:,}".replace(",", ".")


def page(index, name, footer, serie, theme, body):
    glow = THEMES[theme]
    progress = "".join(f'<i class="{"on" if i <= index else ""}"></i>' for i in range(TOTAL_SCREENS))
    background = (f"radial-gradient(900px 800px at {glow[0]}, rgba(214,175,54,.2), transparent 68%),"
                  f"radial-gradient(1000px 900px at {glow[1]}, rgba(52,86,140,.5), transparent 68%), #0A101D")
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{CSS}</style></head><body>'
            f'<main style="background:{background}">'
            f'<div class="progress">{progress}</div><div class="serie">{html.escape(serie)}</div>{body}'
            f'<footer><span>{html.escape(name)}</span><span>{html.escape(footer)}</span></footer></main></body></html>')


def galaxy(days):
    """Una estrella por día programado, en espiral y en orden: más commits, estrella más grande."""
    items = sorted(days.items())
    total, top = len(items), max(days.values())
    ranked = sorted(days.values())
    low, high = ranked[int(total * 0.35)], ranked[int(total * 0.75)]
    cx, cy, radius = 456, 440, 420
    spacing = radius / math.sqrt(total + 0.6)
    stars = []
    for i, (_, n) in enumerate(items):
        distance, angle = spacing * math.sqrt(i + 0.6), i * 2.399963
        x, y = cx + distance * math.cos(angle), cy + distance * math.sin(angle)
        size = min(40, spacing * (0.26 + 0.46 * math.sqrt(n / top)))
        color = CREAM if n > high else GOLD if n > low else BLUE
        stars.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size * 2.1:.1f}" fill="{color}" opacity=".11"/>'
                     f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size:.1f}" fill="{color}"/>')
    return f'<svg width="912" height="880" viewBox="0 0 912 880">{"".join(stars)}</svg>'


def cover(s):
    total = s["active_days"]
    stars = "estrella" if total == 1 else "estrellas"
    return (f'<div class="kicker">Tu año en código</div>'
            f'<div class="giant serif gradient" style="font-size:300px">{s["year"]}</div>'
            f'<div style="margin-top:10px">{galaxy(s["days"])}</div>'
            f'<p class="fact" style="margin-top:6px"><b>{total} {stars}.</b><br>Una por cada día que programaste.</p>')


def contribution_map(s, today, best_month):
    """El mapa de contribuciones al estilo GitHub, en dos semestres para que se vea grande."""
    year = s["year"]
    ranked = sorted(s["days"].values())
    cuts = [ranked[int(len(ranked) * q)] for q in (0.25, 0.5, 0.75)]
    pitch, size = 912 / 27, 28
    parts = []
    for half, (start, end) in enumerate(((1, dt.date(year, 6, 30)), (7, dt.date(year, 12, 31)))):
        first = dt.date(year, start, 1)
        offset = (first.weekday() + 1) % 7  # las semanas empiezan en domingo, como en GitHub
        top = half * 292
        day = first
        while day <= end:
            col = ((day - first).days + offset) // 7
            x, y = col * pitch, top + 40 + ((day.weekday() + 1) % 7) * pitch
            n = s["days"].get(day.isoformat(), 0)
            if n:
                fill = LEVELS[sum(n > c for c in cuts)]
            else:
                fill = "rgba(250,248,245,0.025)" if day > today else "rgba(157,180,214,0.13)"
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="6" fill="{fill}"/>')
            if day.day == 1:
                best = day.month == best_month
                parts.append(f'<text x="{x:.1f}" y="{top + 24}" font-size="25" font-weight="{800 if best else 500}" '
                             f'fill="{CREAM if best else "#7F93B5"}">{MONTHS[day.month - 1][:3]}</text>')
                if best:
                    parts.append(f'<rect x="{x:.1f}" y="{top + 31}" width="38" height="4" rx="2" fill="{GOLD}"/>')
            day += dt.timedelta(days=1)
    scale = "".join(f'<em style="background:{c}"></em>' for c in ["rgba(157,180,214,0.13)"] + LEVELS)
    return (f'<svg width="912" height="570" viewBox="0 0 912 570">{"".join(parts)}</svg>'
            f'<div class="scale">Menos {scale} Más</div>')


def commits_screen(s, today):
    current = today.year == s["year"]
    elapsed = (today - dt.date(s["year"], 1, 1)).days + 1 if current else 365
    hours = elapsed * 24 / s["commits"]
    if hours < 1:
        rhythm = f"más de {int(1 / hours)} por hora"
    elif hours < 48:
        rhythm = "uno cada hora" if round(hours) == 1 else f"uno cada {round(hours)} horas"
    else:
        rhythm = f"uno cada {round(hours / 24)} días"
    best = s["months"].index(max(s["months"]))
    size = 290 if s["commits"] < 10000 else 240
    return (f'<div class="kicker" style="margin-top:34px">Este año hiciste</div>'
            f'<div class="giant serif gradient" style="font-size:{size}px">{number(s["commits"])}</div>'
            f'<div class="unit" style="margin-top:-8px">{"commit" if s["commits"] == 1 else "commits"}</div>'
            f'<p class="fact" style="margin-top:16px">En promedio, <b>{rhythm}</b>.</p>'
            f'<div style="margin-top:44px;text-align:left">{contribution_map(s, today, best + 1)}</div>'
            f'<p class="fact" style="margin-top:40px"><b>{MONTHS[best].capitalize()}</b> fue tu mes más fuerte.</p>'
            f'<p class="small" style="margin-top:16px">{number(s["lines_added"])} líneas de código agregadas'
            f' · {number(s["merges"])} merges</p>')


def pack(projects):
    """Coloca un círculo por proyecto sin que se encimen, del más grande al más pequeño."""
    weights = [p["commits"] + 4 for p in projects]
    scale = math.sqrt(0.5 * 390 ** 2 / sum(weights))
    placed = []
    for project, weight in zip(projects, weights):
        r, t = scale * math.sqrt(weight), 0.0
        while True:
            x, y = 2.2 * t * math.cos(t), 2.2 * t * math.sin(t) * 0.92
            if all((x - px) ** 2 + (y - py) ** 2 >= (r + pr + 6) ** 2 for px, py, pr, _ in placed):
                break
            t += 0.12
        placed.append((x, y, r, project["new"]))
    return placed


def bubbles(projects):
    circles = pack(projects)
    left, right = min(x - r for x, _, r, _ in circles), max(x + r for x, _, r, _ in circles)
    up, down = min(y - r for _, y, r, _ in circles), max(y + r for _, y, r, _ in circles)
    zoom = min(880 / (right - left), 800 / (down - up))
    body = []
    for x, y, r, new in circles:
        cx, cy = 456 + (x - (left + right) / 2) * zoom, 420 + (y - (up + down) / 2) * zoom
        fill = "url(#new)" if new else "url(#old)"
        body.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r * zoom:.1f}" fill="{fill}"/>')
    return (f'<svg width="912" height="840" viewBox="0 0 912 840"><defs>'
            f'<radialGradient id="new" cx=".35" cy=".3" r=".85"><stop offset="0" stop-color="#FFF3C8"/>'
            f'<stop offset="1" stop-color="#B8901F"/></radialGradient>'
            f'<radialGradient id="old" cx=".35" cy=".3" r=".85"><stop offset="0" stop-color="#7C96C4"/>'
            f'<stop offset="1" stop-color="#2C4068"/></radialGradient>'
            f'</defs>{"".join(body)}</svg>')


def projects_screen(s):
    total, new = s["repos"], s["new_repos"]
    born = ("Ninguno nació este año: puro mantenimiento." if not new
            else "<b>1 nació este año.</b>" if new == 1 else f"<b>{new} nacieron este año.</b>")
    kicker = "Todo lo hiciste en" if total == 1 else "Y no fue en uno solo"
    return (f'<div class="kicker">{kicker}</div>'
            f'<div class="giant serif gradient" style="font-size:300px">{total}</div>'
            f'<div class="unit">{"proyecto" if total == 1 else "proyectos"}</div>'
            f'<div style="margin-top:20px">{bubbles(s["projects"])}</div>'
            f'<p class="fact" style="margin-top:14px">{born}</p>'
            f'<div class="legend"><span><em style="background:{GOLD}"></em>nuevos en {s["year"]}</span>'
            f'<span><em style="background:#5A74A6"></em>ya existían</span></div>')


def clock(s, center_big, center_small):
    top = max(s["hours"]) or 1
    parts = []
    for hour, n in enumerate(s["hours"]):
        angle = hour / 24 * 2 * math.pi - math.pi / 2
        inner, outer = 206, 206 + 12 + 208 * n / top
        night = hour >= 22 or hour < 5
        parts.append(f'<line x1="{456 + inner * math.cos(angle):.1f}" y1="{456 + inner * math.sin(angle):.1f}" '
                     f'x2="{456 + outer * math.cos(angle):.1f}" y2="{456 + outer * math.sin(angle):.1f}" '
                     f'stroke="{GOLD if night else DEEP}" stroke-width="38" stroke-linecap="round"/>')
    for text, x, y in (("00h", 456, 312), ("06h", 612, 465), ("12h", 456, 622), ("18h", 300, 465)):
        parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" font-size="24" fill="#7F93B5">{text}</text>')
    parts.append(f'<text x="456" y="476" text-anchor="middle" font-size="108" fill="{CREAM}" '
                 f'font-family="Didot, Georgia, serif">{center_big}</text>')
    parts.append(f'<text x="456" y="530" text-anchor="middle" font-size="32" fill="#FAF8F5">{center_small}</text>')
    return f'<svg width="912" height="912" viewBox="0 0 912 912">{"".join(parts)}</svg>'


def clock_screen(s):
    peak = s["peak_hour"]
    favorite = "la medianoche" if peak == 0 else "el mediodía" if peak == 12 else f"las {peak}:00"
    if s["profile"] == "Lobo nocturno":
        kicker, big, small = "Mientras otros dormían", f'{round(s["night_share"] * 100)}%', "de noche"
    else:
        kicker, big, small = "Tu reloj dice que eres", f"{peak}h", "tu hora pico"
    size = 112 if len(s["profile"]) <= 18 else 90
    return (f'<div class="kicker">{kicker}</div>'
            f'<div class="title serif gradient" style="font-size:{size}px">{s["profile"]}</div>'
            f'<div style="margin-top:34px">{clock(s, big, small)}</div>'
            f'<p class="fact" style="margin-top:34px">Tu hora favorita: <b>{favorite}</b>.</p>'
            f'<p class="small" style="margin-top:26px">{html.escape(s["profile_reason"])}</p>')


def arsenal_screen(s):
    total = sum(n for _, n in s["languages"]) or 1
    top = s["languages"][:4]
    colors = [f"linear-gradient(90deg,{GOLD},{CREAM})", CREAM, BLUE, "#5A74A6"]
    rows = "".join(
        f'<div class="lang"><div><span>{html.escape(name)}</span>'
        f'<small class="serif">{max(1, round(n / total * 100))}%</small></div>'
        f'<p><i style="width:{n / top[0][1] * 100:.1f}%;background:{colors[i]}"></i></p></div>'
        for i, (name, n) in enumerate(top)
    )
    tech = [(name, n) for name, n in s["tech"] if name != "TypeScript"][:10]
    chips = "".join(f'<span class="chip{" top" if i < 3 else ""}">{html.escape(name)}<small>{n}</small></span>'
                    for i, (name, n) in enumerate(tech))
    extra = (f'<div class="label">Tecnologías</div><div class="chips">{chips}</div>'
             f'<p class="small" style="margin-top:34px">El número es en cuántos proyectos aparece.</p>') if tech else ""
    return (f'<div class="kicker">Lo construiste con</div>'
            f'<div class="title serif gradient">Tu arsenal</div>'
            f'<div class="rows">{rows}</div>{extra}')


def slides(s, name, footer, serie, today):
    screens = [
        ("1-portada", "cover", cover(s)),
        ("2-commits", "commits", commits_screen(s, today)),
        ("3-proyectos", "projects", projects_screen(s)),
        ("4-reloj", "clock", clock_screen(s)),
        ("5-arsenal", "arsenal", arsenal_screen(s)),
    ]
    return [(slug, page(i, name, footer, serie, theme, body)) for i, (slug, theme, body) in enumerate(screens)]
