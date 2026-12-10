---
name: mi-wrapped
description: Crea una historia de 6 imágenes (1080x1920, lista para TikTok, Instagram o LinkedIn) que resume el año programando de una persona a partir de su historial de git local, al estilo Spotify Wrapped. Usa esta skill cuando pidan "mi wrapped", "mi año en código", "git wrapped", "resumen de mis commits", "cuánto programé este año", "my coding wrapped" o una imagen de sus estadísticas de programación para compartir, aunque no digan la palabra wrapped.
---

# mi-wrapped

Convierte el historial de git de la persona en una historia para compartir: portada con una estrella por cada día programado, total de commits, proyectos, su reloj, sus tecnologías y una tarjeta resumen. El script `scripts/wrapped.py` hace todas las cuentas en su computadora; tu trabajo es elegir bien los datos de entrada, mostrar el resultado y cuidar su privacidad.

## Pasos

1. **Dónde están los proyectos.** Usa la carpeta que indique la persona. Si no dice ninguna, propón la carpeta donde guarda sus repositorios (por ejemplo `~/Documents` o `~/projects`) y confirma antes de recorrerla.

2. **Con qué correos firma.** Casi todo el mundo tiene más de uno (personal, trabajo, el `noreply` de GitHub) y con uno solo el resultado sale muy por debajo de la realidad.

   ```bash
   python3 <skill>/scripts/wrapped.py --root <carpeta> --list-authors
   ```

   Muestra los que parezcan suyos y pregunta cuáles contar. No cuentes los de otras personas.

3. **Crear las imágenes.**

   ```bash
   python3 <skill>/scripts/wrapped.py --root <carpeta> \
     --author correo1 --author correo2 --name "Su Nombre" --out ./mi-wrapped
   ```

   Opciones: `--year 2025` para otro año, `--serie "texto"` para la etiqueta dorada de arriba, `--footer "texto"` para el pie, `--skip-secrets` para no revisar claves.

4. **Mostrar el resultado.** Enseña las imágenes en orden (`1-portada.png` a `6-resumen.png`) y destaca dos o tres datos con humor y en pocas líneas. Si no se pudieron crear los PNG, indica que abra cada `.html` y tome una captura.

5. **El reporte privado.** El script también busca claves y archivos `.env` en lo que la persona subió. Si encuentra algo, cuéntaselo aparte de las imágenes: qué tipo es, en qué proyecto y commit, y que debe cambiar la clave porque borrarla del código no la borra del historial. Pueden ser falsos positivos (claves de ejemplo o claves públicas de apps móviles), así que preséntalos como "posibles".

## Cuidados

- **Las cifras salen del script.** No las recalcules, redondees hacia arriba ni inventes datos que no entrega: la persona va a publicarlas con su nombre.
- **Las imágenes solo llevan totales.** No les agregues nombres de proyectos, clientes, archivos ni mensajes de commits. Mucha gente trabaja con código privado y la imagen termina en redes.
- **Nunca muestres el valor de una clave**, ni siquiera parcialmente.
- **Solo su historial.** Si piden el resumen de otra persona usando sus repositorios, explica que la skill está pensada para resumir el trabajo propio.

## Límites

- Cuenta solo los repositorios que están clonados en la computadora. Si hace tiempo que no los actualiza, un `git fetch` en cada uno antes puede sumar commits.
- Las tecnologías salen de los archivos de dependencias (`package.json`, `requirements.txt`, `pubspec.yaml`, `composer.json`, `Dockerfile`).
- Cuenta commits, no pull requests ni revisiones de código. Si el equipo junta commits al mezclar (squash), el total baja.
- Las líneas de código excluyen dependencias, archivos generados y cambios de más de 2.000 líneas en un solo archivo.
