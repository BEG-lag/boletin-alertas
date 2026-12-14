<p align="center">
  <a href="https://pivotek.mx"><img src="assets/pivotek-logo.svg" alt="PIVOTEK" width="200"></a>
</p>

<h1 align="center">boletin-alertas</h1>

<p align="center">
  <a href="README.md">English</a> · <b>Español</b>
</p>

<p align="center">
  <a href="https://github.com/BEG-lag/boletin-alertas/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/BEG-lag/boletin-alertas/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-cfff45?labelColor=0a0c10">
  <img alt="Licencia: MIT" src="https://img.shields.io/badge/licencia-MIT-eceee6?labelColor=0a0c10">
  <img alt="Sin datos de terceros" src="https://img.shields.io/badge/datos_de_terceros-ninguno-7fd8ff?labelColor=0a0c10">
</p>

<!-- demo:start -->
<p align="center">
  <img src="assets/demo.gif" alt="Grabación de terminal: una lista local con dos expedientes de ejemplo (1446/2026 con el alias 'Atracción, cliente A', y 1234/2026 del Juzgado 3o Civil); boletin-alertas busca en la lista oficial del Pleno de la SCJN para la sesión del 8 de diciembre de 2026 y encuentra el 1446/2026, con la liga al PDF oficial y la fecha de consulta; después gh muestra el issue de aviso que abrió la plantilla de Actions en un repositorio privado de prueba, sin nombres de partes ni el alias." width="100%">
</p>
<p align="center"><sub>Grabación real hecha con <a href="assets/demo/demo.tape"><code>assets/demo/demo.tape</code></a> (VHS): lista de ejemplo, sin datos de partes. <a href="assets/demo.mp4">Versión MP4</a>.</sub></p>
<!-- demo:end -->

**boletin-alertas** te avisa cuando uno de **tus** expedientes aparece en una publicación
judicial. Cada quien la corre en su computadora o en su propio repositorio privado: no hay
servidor central, y este repositorio publica código, no datos.

> **Avisos importantes**
>
> - No constituye opinión legal ni asesoría fiscal.
> - No sustituye la revisión del boletín oficial. Un aviso perdido, un número mal impreso o un
>   cambio de formato pueden hacer que la herramienta no encuentre un expediente.
> - La notificación válida es la que hace el tribunal, en los términos de la ley procesal
>   aplicable; este aviso es sólo un recordatorio.

## Fuentes

Antes de escribir cada conector se revisaron los términos de uso, el robots.txt y los avisos de
privacidad de la fuente. El detalle está en [docs/terminos.md](docs/terminos.md).

| Fuente | Semáforo | Qué hace boletin-alertas |
|:--|:--|:--|
| Listas oficiales del Pleno de la SCJN (para sesión y con resolutivos) | VERDE | Busca tus expedientes en las listas recientes: `revisar --fuente scjn` |
| Boletín Judicial del Poder Judicial de la CDMX | AMARILLO | Sólo te avisa que salió, con la liga oficial y tu lista para revisar a mano: `publicado --fuente cdmx`. No lee el PDF porque el tribunal prohíbe extraer su texto |
| Listas de acuerdos del Poder Judicial de la Federación | ROJO | Nada: la consulta tiene reCAPTCHA y el OAJ no autoriza servicios de monitoreo |
| Boletín Jurisdiccional del TFJA | ROJO | Nada: las tres consultas piden reCAPTCHA |

Además puedes buscar en cualquier boletín que tú tengas en texto o PDF (`revisar --boletin`).
Reglas fijas: **nunca se saltan captchas, contraseñas ni permisos de PDF**. Si un PDF prohíbe
extraer texto, la herramienta se detiene y te pide revisarlo a mano.

## Instalación

Requiere [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/BEG-lag/boletin-alertas
cd boletin-alertas
uv sync
```

## Uso

1. Copia la lista de ejemplo y pon tus expedientes. `expedientes.toml` está en `.gitignore`
   para que no lo subas por error.

```bash
cp expedientes.ejemplo.toml expedientes.toml
```

```toml
[[expediente]]
numero = "1234/2026"            # obligatorio; acepta 0123/2026, 123/26, 1234/2026/001
organo = "Juzgado 3o Civil"      # opcional: sólo cuenta si aparece bajo ese encabezado
alias = "Arrendamiento Roma"     # opcional: tu etiqueta, sólo en consola y correo
```

2. Revisa que se lea bien:

```bash
uv run boletin-alertas validar --expedientes expedientes.toml
```

3. Busca en las listas oficiales recientes de la SCJN:

```bash
uv run boletin-alertas revisar --fuente scjn --expedientes expedientes.toml
```

4. Entérate de que ya salió el Boletín Judicial de la CDMX de hoy:

```bash
uv run boletin-alertas publicado --fuente cdmx --expedientes expedientes.toml
```

5. O busca en un boletín que ya tengas:

```bash
uv run boletin-alertas revisar --boletin boletin.txt --expedientes expedientes.toml
```

Opciones:

| Opción | Qué hace |
|:--|:--|
| `--boletin` | Ruta a un PDF o texto, `-` para entrada estándar, o una URL `https://` |
| `--fuente scjn` | Listas oficiales del Pleno de la SCJN |
| `--expedientes` | Tu lista TOML; si falta, se lee la variable `BOLETIN_EXPEDIENTES` |
| `--fecha AAAA-MM-DD` | Fecha del boletín, de la sesión (SCJN) o de la publicación (CDMX) |
| `--dias N` | Con `--fuente scjn`: listas subidas en los últimos N días (7) |
| `--aviso consola\|correo\|issue` | Dónde avisar; se puede repetir |
| `--estado archivo.json` | No repite avisos; guarda sólo huellas SHA-256 |
| `--extracto` | Muestra en tu consola las líneas donde aparece cada expediente |

Códigos de salida: `0` terminó (con o sin coincidencias), `2` error de entrada o de la fuente,
`3` el PDF prohíbe extraer texto o pide contraseña, `4` falló un aviso.

`uv run boletin-alertas fuentes` muestra las fuentes revisadas y su semáforo.

### Cómo se reconocen los números

- Sin ceros a la izquierda: `0450/2025` es `450/2025`.
- Sin sufijo en tu lista, cuenta cualquier cuaderno o toca: `2194/2026` encuentra
  `2194/2026/001` y `2194/2026/002`. Con sufijo, sólo ese.
- Separadores `/` o `-`, con espacios y saltos de línea: `421- 2026- 02`, `2213-2022-00`.
- El año debe tener cuatro cifras en la publicación, para no confundir fechas como `11-12-2026`.
- El órgano se toma del último encabezado en mayúsculas con palabras como SALA, JUZGADO,
  TRIBUNAL o PLENO. Es una heurística: revisa la publicación si el formato cambia.

## Avisos

- **Consola.**
- **Correo:** con tu propio servidor SMTP. Variables `BOLETIN_SMTP_HOST`, `BOLETIN_SMTP_PORT`
  (465 usa SSL; otro puerto usa STARTTLS), `BOLETIN_SMTP_USUARIO`, `BOLETIN_SMTP_CLAVE`,
  `BOLETIN_CORREO_PARA` y, opcional, `BOLETIN_CORREO_DE`.
- **Issue:** en `GITHUB_REPOSITORY` con `GITHUB_TOKEN`. **Se niega si el repositorio es público.**

Ningún aviso lleva nombres de las partes ni texto de la publicación: sólo número, órgano, fecha y
línea. Los avisos de la SCJN citan la liga al PDF y la fecha de consulta, como piden sus términos
de uso.

## GitHub Actions en tu repositorio privado

[plantillas/alertas.yml](plantillas/alertas.yml) corre cada día hábil a las 09:30 de la Ciudad
de México y busca tus expedientes en la SCJN. Úsala en un repositorio **privado** tuyo (un fork de
un repo público no puede ser privado: usa "Use this template" o impórtalo). La lista va como
secreto `BOLETIN_EXPEDIENTES`, no en el código.

El aviso del Boletín de la CDMX **no funciona desde GitHub Actions**: su servidor responde 403 a
esas máquinas y boletin-alertas respeta el bloqueo. Córrelo desde tu computadora, por ejemplo con
cron (lunes a viernes, 08:00):

```cron
0 8 * * 1-5 cd ~/boletin-alertas && uv run boletin-alertas publicado --fuente cdmx --expedientes expedientes.toml --estado .boletin-alertas/estado.json --aviso correo
```

## Privacidad por diseño

- El repositorio no contiene boletines, listas reales ni nombres. Las pruebas usan publicaciones
  inventadas y anonimizadas (`tests/fixtures/`), y la CI falla si alguien sube un PDF o un
  `expedientes.toml`.
- El texto de las publicaciones se queda en memoria; nunca se escribe a disco.
- El archivo de estado guarda sólo huellas SHA-256.
- El alias que pones a cada expediente no sale en los issues.

## Desarrollo

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

Las pruebas no usan la red. Una revisión semanal en vivo ([live.yml](.github/workflows/live.yml))
sólo lee los listados oficiales para notar cambios de formato.

Para agregar una fuente: primero la revisión de términos en `docs/terminos.md`, luego el
conector en `src/boletin_alertas/fuentes/` con sus pruebas.

## Autor

Hecho por **Benjamín Esponda García** ([PIVOTEK](https://pivotek.mx)). Código bajo la
[licencia MIT](LICENSE). No afiliado a la Suprema Corte de Justicia de la Nación, al Poder
Judicial de la Ciudad de México, al Poder Judicial de la Federación ni al TFJA.
