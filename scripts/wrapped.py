#!/usr/bin/env python3
"""mi-wrapped: tu año programando en una tarjeta, a partir de tu historial de git.

Solo usa la biblioteca estándar de Python. Todo corre en tu computadora: no envía nada.
La tarjeta muestra únicamente totales: nunca nombres de proyectos, archivos, mensajes ni código.
"""
import argparse
import collections
import datetime as dt
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from string import Template

import story

SKILL_DIR = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", "node_modules", "vendor", ".venv", "venv", "dist", "build", "Library", "Pods", ".Trash"}

LANGS = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript", ".mjs": "JavaScript",
    ".cjs": "JavaScript", ".py": "Python", ".php": "PHP", ".java": "Java", ".kt": "Kotlin", ".swift": "Swift",
    ".dart": "Dart", ".go": "Go", ".rs": "Rust", ".rb": "Ruby", ".cs": "C#", ".c": "C/C++", ".cpp": "C/C++",
    ".h": "C/C++", ".vue": "Vue", ".svelte": "Svelte", ".astro": "Astro", ".html": "HTML", ".css": "CSS",
    ".scss": "CSS", ".sql": "SQL", ".sh": "Shell",
}
# Código generado o de terceros: no cuenta como líneas escritas por ti.
GENERATED = re.compile(
    r"(^|/)(node_modules|vendor|dist|build|\.next|coverage|Pods)/"
    r"|(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|composer\.lock)$"
    r"|\.(min\.js|min\.css|map)$"
)
# Un solo archivo con más líneas nuevas que esto en un commit suele ser importado o generado.
MAX_LINES_PER_FILE = 2000

FIX = re.compile(r"\b(fix\w*|hotfix|bugfix|bugs?|arregl\w*|corrig\w*|correg\w*|correcci[oó]n\w*|solucion\w*)\b", re.I)
AHORA_SI = re.compile(r"\bahora s[ií](?!\w)", re.I)

SECRETS = [
    ("Clave de AWS", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("Clave de Google", re.compile(r"AIza[0-9A-Za-z_\-]{35}")),
    ("Token de GitHub", re.compile(r"gh[pousr]_[A-Za-z0-9]{36}")),
    ("Clave de OpenAI o Anthropic", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_\-]{40,}")),
    ("Clave real de Stripe", re.compile(r"sk_live_[0-9A-Za-z]{24,}")),
    ("Token de Slack", re.compile(r"xox[baprs]-[0-9]{8,}-[A-Za-z0-9\-]{10,}")),
    ("Llave privada", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----")),
]
ENV_FILE = re.compile(r"(^|/)\.env(\.(local|prod|production|dev|development|staging))?$")

MONTHS = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
          "septiembre", "octubre", "noviembre", "diciembre"]
WEEKDAYS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


def git(repo, *args, stdin=None):
    result = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True,
                            text=True, errors="replace")
    return result.stdout if result.returncode == 0 else ""


def find_repos(roots, max_depth=6):
    repos = []
    for root in roots:
        root = Path(root).expanduser().resolve()
        base = len(root.parts)
        for current, dirs, files in os.walk(root):
            if ".git" in dirs or ".git" in files:
                repos.append(Path(current))
            deep = len(Path(current).parts) - base >= max_depth
            dirs[:] = [] if deep else [d for d in dirs if d not in SKIP_DIRS]
    return sorted(set(repos))


def log_args(year):
    # --since filtra por fecha de confirmación; el año exacto se filtra después por fecha de autor.
    return ["log", "--branches", "--remotes", "--no-merges", f"--since={year - 1}-12-01"]


def list_authors(repos, year):
    seen = collections.Counter()
    for repo in repos:
        for line in git(repo, *log_args(year), "--format=%aE\t%aN\t%aI").splitlines():
            email, name, when = line.split("\t", 2)
            if when.startswith(str(year)):
                seen[(email.lower(), name)] += 1
    return seen


def collect(repos, emails, year):
    commits, keys = [], set()
    for repo in repos:
        out = git(repo, *log_args(year), "--numstat", "--format=%x01%H%x02%aE%x02%aI%x02%s")
        for chunk in out.split("\x01")[1:]:
            header, _, body = chunk.partition("\n")
            sha, email, iso, subject = header.split("\x02", 3)
            if email.lower() not in emails:
                continue
            when = dt.datetime.fromisoformat(iso.replace("Z", "+00:00"))
            if when.year != year or (iso, subject) in keys:  # mismo commit en otra rama o copia
                continue
            keys.add((iso, subject))
            files = []
            for line in body.splitlines():
                parts = line.split("\t")
                if len(parts) == 3 and parts[0].isdigit():
                    files.append((int(parts[0]), int(parts[1]), parts[2]))
            commits.append({"sha": sha, "when": when, "subject": subject, "repo": repo, "files": files})
    return commits


def count_merges(repos, emails, year):
    seen = set()
    for repo in repos:
        out = git(repo, "log", "--branches", "--remotes", "--merges", f"--since={year - 1}-12-01",
                  "--format=%aE%x02%aI%x02%s")
        for line in out.splitlines():
            email, iso, subject = line.split("\x02", 2)
            if email.lower() in emails and iso.startswith(str(year)):
                seen.add((iso, subject))
    return len(seen)


def born_in(repo, year):
    """Un proyecto nació este año si su primer commit es de este año."""
    roots = git(repo, "log", "--all", "--max-parents=0", "--format=%aI").split()
    return bool(roots) and min(roots).startswith(str(year))


# Dependencia declarada -> nombre de la tecnología.
NPM_TECH = {
    "react": "React", "next": "Next.js", "react-native": "React Native", "@angular/core": "Angular", "vue": "Vue",
    "astro": "Astro", "svelte": "Svelte", "express": "Express", "@nestjs/core": "NestJS", "tailwindcss": "Tailwind",
    "electron": "Electron", "remotion": "Remotion", "knex": "Knex", "@prisma/client": "Prisma", "mongoose": "MongoDB",
    "mysql": "MySQL", "mysql2": "MySQL", "pg": "PostgreSQL", "firebase": "Firebase", "firebase-admin": "Firebase",
    "openai": "OpenAI", "@anthropic-ai/sdk": "Claude API", "socket.io": "Socket.IO", "typescript": "TypeScript",
}
PY_TECH = {"django": "Django", "fastapi": "FastAPI", "flask": "Flask"}
MANIFESTS = re.compile(r"(^|/)(package\.json|requirements[^/]*\.txt|pyproject\.toml|pubspec\.yaml|composer\.json|Dockerfile)$")


def detect_tech(repos):
    """En cuántos proyectos aparece cada tecnología, según sus archivos de dependencias."""
    found = collections.Counter()
    for repo in repos:
        tech = set()
        paths = [p for p in git(repo, "ls-files").splitlines() if MANIFESTS.search(p) and not GENERATED.search(p)]
        for path in sorted(paths, key=lambda p: p.count("/"))[:15]:
            name = path.rsplit("/", 1)[-1]
            if name == "Dockerfile":
                tech.add("Docker")
                continue
            try:
                text = (repo / path).read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if name in ("package.json", "composer.json"):
                try:
                    data = json.loads(text)
                    deps = {**data.get("dependencies", {}), **data.get("devDependencies", {}), **data.get("require", {})}
                except (ValueError, TypeError, AttributeError):
                    continue
                tech.update(label for dep, label in NPM_TECH.items() if dep in deps)
                if "laravel/framework" in deps:
                    tech.add("Laravel")
            elif name == "pubspec.yaml":
                if re.search(r"^\s+flutter:", text, re.M):
                    tech.add("Flutter")
            else:
                tech.update(label for dep, label in PY_TECH.items() if re.search(rf"^\s*[\"']?{dep}\b", text, re.M | re.I))
        found.update(tech)
    return found.most_common()


def longest_streak(days):
    best = run = 0
    previous = None
    for day in sorted(days):
        run = run + 1 if previous and (day - previous).days == 1 else 1
        best = max(best, run)
        previous = day
    return best


def profile(s):
    """Elige el rasgo más marcado. Cada puntaje es 'cuántas veces supera el umbral'."""
    options = [
        ("Lobo nocturno", s["night_share"] / 0.18,
         f"El {round(s['night_share'] * 100)} % de tus commits salieron entre las 22:00 y las 5:00."),
        ("Lobo madrugador", s["morning_share"] / 0.20,
         f"El {round(s['morning_share'] * 100)} % de tus commits salieron entre las 5:00 y las 9:00."),
        ("Lobo de fin de semana", s["weekend_share"] / 0.28,
         f"El {round(s['weekend_share'] * 100)} % de tus commits salieron un sábado o domingo."),
        ("Cazador de bugs", s["fix_share"] / 0.30,
         f"{s['fixes']} de tus commits fueron para arreglar algo."),
        ("Lobo multiproyecto", s["repos"] / 30,
         f"Metiste código en {s['repos']} proyectos distintos."),
        ("Lobo imparable", s["streak"] / 25,
         f"Encadenaste {s['streak']} días seguidos programando."),
    ]
    name, score, reason = max(options, key=lambda o: o[1])
    if score < 1:
        return "Lobo constante", f"Programaste {s['active_days']} días este año, sin hacer ruido."
    return name, reason


def build_stats(commits, year):
    days = collections.Counter(c["when"].date() for c in commits)
    hours = collections.Counter(c["when"].hour for c in commits)
    weekdays = collections.Counter(c["when"].weekday() for c in commits)
    months = collections.Counter(c["when"].month for c in commits)
    added = deleted = 0
    langs = collections.Counter()
    for c in commits:
        for plus, minus, path in c["files"]:
            ext = os.path.splitext(path)[1].lower()
            if ext not in LANGS or GENERATED.search(path) or plus > MAX_LINES_PER_FILE:
                continue
            added += plus
            deleted += minus
            langs[LANGS[ext]] += plus
    total = len(commits)
    best_day, best_count = days.most_common(1)[0]
    fixes = sum(1 for c in commits if FIX.search(c["subject"]))
    s = {
        "year": year,
        "commits": total,
        "repos": len({c["repo"] for c in commits}),
        "active_days": len(days),
        "streak": longest_streak(days),
        "lines_added": added,
        "lines_deleted": deleted,
        "languages": langs.most_common(),
        "hours": [hours.get(h, 0) for h in range(24)],
        "peak_hour": hours.most_common(1)[0][0],
        "top_weekday": WEEKDAYS[weekdays.most_common(1)[0][0]],
        "top_month": MONTHS[months.most_common(1)[0][0] - 1],
        "best_day": best_day.isoformat(),
        "best_day_commits": best_count,
        "night_share": sum(n for h, n in hours.items() if h >= 22 or h < 5) / total,
        "morning_share": sum(n for h, n in hours.items() if 5 <= h < 9) / total,
        "weekend_share": (weekdays.get(5, 0) + weekdays.get(6, 0)) / total,
        "fixes": fixes,
        "fix_share": fixes / total,
        "ahora_si": sum(1 for c in commits if AHORA_SI.search(c["subject"])),
        "days": {d.isoformat(): n for d, n in sorted(days.items())},
    }
    per_repo = collections.Counter(c["repo"] for c in commits)
    # Sin nombres: solo el tamaño de cada proyecto y si nació este año.
    s["projects"] = [{"commits": n, "new": born_in(repo, year)} for repo, n in per_repo.most_common()]
    s["new_repos"] = sum(p["new"] for p in s["projects"])
    s["months"] = [months.get(m, 0) for m in range(1, 13)]
    s["tech"] = detect_tech(list(per_repo))
    s["profile"], s["profile_reason"] = profile(s)
    return s


def scan_secrets(commits):
    """Busca claves en las líneas que TÚ agregaste. Nunca guarda ni imprime el valor encontrado."""
    findings = {}
    by_repo = collections.defaultdict(list)
    for c in commits:
        by_repo[c["repo"]].append(c["sha"])
    for repo, shas in by_repo.items():
        out = git(repo, "log", "--no-walk", "--stdin", "-p", "--unified=0", "--no-color",
                  "--format=%x01%h", stdin="\n".join(shas) + "\n")
        sha = path = ""
        for line in out.split("\n"):
            if line.startswith("\x01"):
                sha = line[1:]
            elif line.startswith("+++ "):
                path = line[6:] if line.startswith("+++ b/") else ""
                if path and ENV_FILE.search(path):
                    findings.setdefault(("env", repo, path), ("Archivo .env subido", repo, sha, path))
            elif line.startswith("+") and path and len(line) < 4000 and not GENERATED.search(path):
                for label, pattern in SECRETS:
                    match = pattern.search(line)
                    if not match or "EXAMPLE" in match.group(0):
                        continue
                    seed = f"{repo}:{path}" if label == "Llave privada" else match.group(0)
                    key = (label, hashlib.sha256(seed.encode()).hexdigest())
                    findings.setdefault(key, (label, repo, sha, path))
    return list(findings.values())


def number(n):
    return f"{n:,}".replace(",", ".")


def heatmap(s, today):
    year = s["year"]
    first = dt.date(year, 1, 1)
    counts = sorted(s["days"].values())
    cuts = [counts[int(len(counts) * q)] for q in (0.25, 0.5, 0.75)]
    pitch, size = 17.2, 13.6
    cells, labels, month_seen = [], [], set()
    day = first
    while day.year == year:
        col = ((day - first).days + first.weekday()) // 7
        x, y = col * pitch, day.weekday() * pitch + 34
        n = s["days"].get(day.isoformat(), 0)
        if n:
            level = sum(n > c for c in cuts)
            fill = story.LEVELS[level]
        else:
            fill = "rgba(250,248,245,0.025)" if day > today else "rgba(157,180,214,0.13)"
        cells.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" rx="3.2" fill="{fill}"/>')
        if day.day <= 7 and day.month not in month_seen:
            month_seen.add(day.month)
            labels.append(f'<text x="{x:.1f}" y="18">{MONTHS[day.month - 1][:3]}</text>')
        day += dt.timedelta(days=1)
    return (f'<svg viewBox="0 0 912 156" width="912" height="156">'
            f'<g fill="#7F93B5" font-size="18">{"".join(labels)}</g>{"".join(cells)}</svg>')


def hour_bars(s):
    top = max(s["hours"]) or 1
    return "".join(
        f'<i class="{"peak" if h == s["peak_hour"] else ""}" style="height:{max(5, round(n / top * 118))}px"></i>'
        for h, n in enumerate(s["hours"])
    )


def language_blocks(s):
    total = sum(n for _, n in s["languages"])
    if not total:
        return '<span style="width:100%;background:rgba(157,180,214,.25)"></span>', "<b>Sin código contado</b>"
    top = s["languages"][:3]
    rest = total - sum(n for _, n in top)
    if rest / total >= 0.01:
        top = top + [("Otros", rest)]
    colors = ["#D6AF36", "#E9DDBA", "#8FA9D1", "#3E5580"]
    bar = "".join(f'<span style="width:{n / total * 100:.2f}%;background:{colors[i]}"></span>'
                  for i, (_, n) in enumerate(top))
    legend = "".join(f'<b><em style="background:{colors[i]}"></em>{html.escape(name)} '
                     f'<small>{max(1, round(n / total * 100))} %</small></b>'
                     for i, (name, n) in enumerate(top))
    return bar, legend


def render(s, name, footer, serie, today, clean_history):
    bar, legend = language_blocks(s)
    best = dt.date.fromisoformat(s["best_day"])
    if s["ahora_si"] >= 2:
        extra = f"Y escribiste «ahora sí» {s['ahora_si']} veces."
    else:
        extra = f"Tu día más intenso: {best.day} de {MONTHS[best.month - 1]}, con {s['best_day_commits']} commits."
    until = f"1 de enero al {today.day} de {MONTHS[today.month - 1]}" if today.year == s["year"] else "Todo el año"
    template = Template((SKILL_DIR / "assets" / "card.html").read_text(encoding="utf-8"))
    return template.substitute(
        year=s["year"], name=html.escape(name), period=until, serie=html.escape(serie),
        commits=number(s["commits"]), lines=number(s["lines_added"]), merges=number(s["merges"]),
        heatmap=heatmap(s, today),
        active_days=s["active_days"], streak=s["streak"], repos=s["repos"],
        days_label="día programando" if s["active_days"] == 1 else "días programando",
        streak_label="día seguido, tu récord" if s["streak"] == 1 else "días seguidos, tu récord",
        repos_label=("proyecto" if s["repos"] == 1 else "proyectos") + (f", {s['new_repos']} nuevos" if s["new_repos"] > 1 else ""),
        hour_bars=hour_bars(s), peak_hour=f"{s['peak_hour']:02d}:00",
        lang_bar=bar, lang_legend=legend,
        profile=s["profile"], reason=html.escape(s["profile_reason"]), extra=html.escape(extra),
        badge='<span class="badge">Sin claves detectadas</span>' if clean_history else "",
        footer=html.escape(footer),
    )


def find_chrome():
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    for binary in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(binary):
            return shutil.which(binary)
    return None


def export_png(html_path, png_path):
    chrome = find_chrome()
    if not chrome:
        return False
    png_path.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as profile_dir:
        try:
            subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                 f"--user-data-dir={profile_dir}", "--force-device-scale-factor=1",
                 "--window-size=1080,1920", f"--screenshot={png_path}", html_path.resolve().as_uri()],
                capture_output=True, timeout=60,
            )
        except subprocess.TimeoutExpired:
            pass
    return png_path.exists()


def main():
    p = argparse.ArgumentParser(description="Tu año programando en una tarjeta.")
    p.add_argument("--root", action="append", help="Carpeta donde buscar repositorios (repetible).")
    p.add_argument("--author", action="append", help="Tu correo en git (repetible).")
    p.add_argument("--year", type=int, default=dt.date.today().year)
    p.add_argument("--name", help="Nombre que aparece en la tarjeta.")
    p.add_argument("--footer", default="Hecho con mi-wrapped", help="Texto del pie.")
    p.add_argument("--serie", default="mi-wrapped", help="Etiqueta destacada, por ejemplo: Skill #30.")
    p.add_argument("--out", help="Carpeta de salida.")
    p.add_argument("--list-authors", action="store_true", help="Muestra los correos encontrados y termina.")
    p.add_argument("--skip-secrets", action="store_true")
    args = p.parse_args()

    if not shutil.which("git"):
        sys.exit("No encuentro git en este equipo.")
    roots = args.root or ["."]
    repos = find_repos(roots)
    if not repos:
        sys.exit(f"No encontré repositorios git en: {', '.join(roots)}")

    if args.list_authors:
        authors = list_authors(repos, args.year)
        print(f"{len(repos)} repositorios. Autores con commits en {args.year}:")
        for (email, name), n in authors.most_common(30):
            print(f"  {n:6d}  {email}  ({name})")
        return

    emails = {e.lower() for e in args.author or []}
    if not emails:
        configured = {git(r, "config", "user.email").strip().lower() for r in repos}
        emails = {e for e in configured if e}
    if not emails:
        sys.exit("No sé cuál es tu correo. Usa --author tu@correo.com")

    commits = collect(repos, emails, args.year)
    if not commits:
        sys.exit(f"No hay commits de {', '.join(sorted(emails))} en {args.year}. "
                 "Prueba --list-authors para ver con qué correos firmaste.")

    stats = build_stats(commits, args.year)
    stats["merges"] = count_merges(repos, emails, args.year)
    findings = [] if args.skip_secrets else scan_secrets(commits)
    clean = not args.skip_secrets and not findings
    name = args.name or git(repos[0], "config", "user.name").strip() or "Mi año en código"

    out = Path(args.out or f"mi-wrapped-{args.year}").expanduser()
    out.mkdir(parents=True, exist_ok=True)
    today = dt.date.today()
    pages = story.slides(stats, name, args.footer, args.serie, today)
    pages.append(("6-resumen", render(stats, name, args.footer, args.serie, today, clean)))
    (out / "datos.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    images = []
    for slug, markup in pages:
        html_path, png_path = out / f"{slug}.html", out / f"{slug}.png"
        html_path.write_text(markup, encoding="utf-8")
        images.append(png_path if export_png(html_path, png_path) else html_path)
    has_png = images[-1].suffix == ".png"

    print(f"Repositorios revisados: {len(repos)} · con commits tuyos: {stats['repos']}")
    for key in ("commits", "active_days", "streak", "lines_added", "peak_hour", "top_weekday",
                "top_month", "best_day", "best_day_commits", "fixes", "ahora_si"):
        print(f"  {key}: {stats[key]}")
    print(f"  lenguajes: {', '.join(f'{n} {v}' for n, v in stats['languages'][:5])}")
    print(f"  proyectos nuevos: {stats['new_repos']} · merges: {stats['merges']}")
    print(f"  tecnologías: {', '.join(f'{n} {v}' for n, v in stats['tech'][:12])}")
    print(f"  perfil: {stats['profile']} — {stats['profile_reason']}")
    print("\nImágenes:")
    for image in images:
        print(f"  {image}")
    if not has_png:
        print("No encontré Chrome para crear los PNG: abre cada HTML y toma una captura.")

    if findings:
        print(f"\nREPORTE PRIVADO (no aparece en la tarjeta): {len(findings)} posibles secretos en tu historial.")
        counts = collections.Counter(f[0] for f in findings)
        for label, n in counts.most_common():
            print(f"  {n} × {label}")
        for label, repo, sha, path in findings[:25]:
            print(f"  - {label} · {repo.name} · commit {sha} · {path}")
        print("Si alguno es real, cámbialo (rótalo): borrarlo del código no lo borra del historial.")
    elif not args.skip_secrets:
        print("\nNo detecté claves con los patrones conocidos (no es una auditoría completa).")


if __name__ == "__main__":
    main()
