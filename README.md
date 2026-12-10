# mi-wrapped

Tu año programando en 6 imágenes, al estilo Spotify Wrapped, a partir de tu historial de git.

Es una skill para Claude Code, creada con [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) como cierre de la serie **Una Skill por Día** de [Lobo Cyber EC](https://lce-tech.com).

## Qué genera

Seis imágenes verticales (1080x1920), listas para TikTok, Instagram o LinkedIn:

1. Una galaxia con una estrella por cada día que programaste.
2. Tus commits, el mapa del año al estilo GitHub y tu mes más fuerte.
3. Tus proyectos, y cuántos nacieron este año.
4. Tu reloj: a qué hora programas y qué perfil eres.
5. Tus lenguajes y tecnologías.
6. Una tarjeta resumen.

## Instalación

```bash
git clone https://github.com/dannyusca/mi-wrapped ~/.claude/skills/mi-wrapped
```

Abre Claude Code y escribe:

```text
hazme mi wrapped
```

## Sin Claude

También funciona como un script normal. Primero mira con qué correos has firmado tus commits:

```bash
python3 ~/.claude/skills/mi-wrapped/scripts/wrapped.py --root ~/proyectos --list-authors
```

Después crea las imágenes (puedes repetir `--author`):

```bash
python3 ~/.claude/skills/mi-wrapped/scripts/wrapped.py --root ~/proyectos --author tu@correo.com --name "Tu Nombre"
```

## Requisitos

- Python 3.9 o superior y git. No instala dependencias.
- Chrome, Chromium o Edge para exportar los PNG. Sin ellos, obtienes las páginas HTML.

## Privacidad

- El script corre en tu computadora y no envía nada a internet.
- Si lo usas desde Claude Code, Claude lee el resumen que imprime el script.
- Las imágenes solo muestran totales: nunca nombres de proyectos, clientes, archivos ni mensajes.
- Si encuentra posibles claves en tu historial, te lo dice en la terminal (nunca muestra su valor) y no aparece en las imágenes.

## Límites

- Solo cuenta los repositorios que tienes clonados.
- La búsqueda de claves reconoce patrones comunes; no reemplaza una auditoría.
- Las líneas de código excluyen dependencias, archivos generados y cambios de más de 2.000 líneas en un solo archivo.

## Licencia

MIT. Mira [LICENSE](LICENSE).
