<p align="center">
  <a href="https://pivotek.mx"><img src="assets/pivotek-logo.svg" alt="PIVOTEK" width="200"></a>
</p>

<h1 align="center">boletin-alertas</h1>

<p align="center">
  <b>English</b> · <a href="README.es.md">Español</a>
</p>

<p align="center">
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-cfff45?labelColor=0a0c10">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-eceee6?labelColor=0a0c10">
  <img alt="Status: no sources enabled" src="https://img.shields.io/badge/sources-none%20enabled-ffb648?labelColor=0a0c10">
</p>

**boletin-alertas** tells you when one of **your own** case numbers (*número de expediente*)
shows up in a Mexican court bulletin (*Boletín Judicial*) or daily docket list (*lista de
acuerdos*). It runs on your computer or in your own private repository: there is no central
server, and this repository publishes code, not data.

> **Important notices**
>
> - This is not legal advice or tax advice.
> - It does not replace reading the official bulletin. A missed alert, a misprinted number or a
>   format change can make the tool miss a case.
> - The legally valid notice is the one served by the court under the applicable procedural law;
>   this alert is only a reminder.

## Status: no official sources enabled

Before any code was written, the terms of use, robots.txt and notices of both planned sources
were reviewed ([docs/terminos.md](docs/terminos.md), in Spanish):

| Source | Light | Why it is not fetched automatically |
|:--|:--|:--|
| Boletín Judicial, Mexico City Judiciary | AMBER | The daily PDF forbids copying or extracting text and every page reads "SOLO CONSULTA" (view only); the per-case search has a captcha |
| Listas de acuerdos, Federal Judiciary (PJF) | RED | The lookup has reCAPTCHA, and the Judicial Administration Body (OAJ) does not authorize third-party monitoring services |

So boletin-alertas **ships no connectors** to those sources. It works on a bulletin you provide
(text or PDF) and **honors PDF permissions**: if the document forbids text extraction, it stops
and asks you to read it yourself. It never bypasses captchas, passwords or restrictions.

## Install

Requires [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/BEG-lag/boletin-alertas
cd boletin-alertas
uv sync
```

## Usage

1. Copy the sample list and add your case numbers. `expedientes.toml` is in `.gitignore` so you
   do not commit it by mistake.

```bash
cp expedientes.ejemplo.toml expedientes.toml
```

```toml
[[expediente]]
numero = "1234/2026"            # required; accepts 0123/2026, 123/26, 1234/2026/001
organo = "Juzgado 3o Civil"      # optional: only counts under that court heading
alias = "Roma lease"             # optional: your own label, console and email only
```

2. Check that it parses:

```bash
uv run boletin-alertas validar --expedientes expedientes.toml
```

3. Search a bulletin you have as text, or as a PDF that allows text extraction:

```bash
uv run boletin-alertas revisar --boletin boletin.txt --expedientes expedientes.toml
```

`revisar` options:

| Option | What it does |
|:--|:--|
| `--boletin` | Path to a PDF or text file, `-` for stdin, or an `https://` URL |
| `--expedientes` | Your TOML list; if omitted, read from `BOLETIN_EXPEDIENTES` |
| `--fecha YYYY-MM-DD` | Bulletin date (default: today in Mexico City) |
| `--aviso consola\|correo\|issue` | Where to send alerts; repeatable |
| `--estado file.json` | Do not repeat alerts; stores SHA-256 fingerprints only |
| `--extracto` | Print the matching lines to your console |

Exit codes: `0` done (with or without matches), `2` input error, `3` the PDF forbids text
extraction or needs a password, `4` an alert failed.

`uv run boletin-alertas fuentes` lists the reviewed sources and their status.

### How numbers are matched

- Leading zeros are ignored: `0450/2025` is `450/2025`.
- Without a suffix in your list, any sub-file matches: `2194/2026` finds `2194/2026/001` and
  `2194/2026/002`. With a suffix, only that one.
- Separators `/` or `-`, with spaces and line breaks: `421- 2026- 02`, `2213-2022-00`.
- The year in the bulletin must have four digits, so dates like `11-12-2026` are not mistaken
  for case numbers.
- The court is taken from the last all-caps heading containing words such as SALA, JUZGADO or
  TRIBUNAL. It is a heuristic: check the bulletin if the layout changes.

## Alerts

- **Console:** printed output.
- **Email:** through your own SMTP server. Variables `BOLETIN_SMTP_HOST`, `BOLETIN_SMTP_PORT`
  (465 uses SSL; any other port uses STARTTLS), `BOLETIN_SMTP_USUARIO`, `BOLETIN_SMTP_CLAVE`,
  `BOLETIN_CORREO_PARA` and, optionally, `BOLETIN_CORREO_DE`.
- **Issue:** in `GITHUB_REPOSITORY` with `GITHUB_TOKEN`. **Refuses if the repository is public.**

No alert carries party names or bulletin text: only number, court, date and line.

## GitHub Actions in your private repository

[plantillas/alertas.yml](plantillas/alertas.yml) is a template for a **private** repository of
yours (a fork of a public repo cannot be private: use "Use this template" or import it). Your
list goes in the `BOLETIN_EXPEDIENTES` secret, not in the code. Until a source is approved, runs
are manual and ask for the bulletin URL.

## Privacy by design

- The repository holds no bulletins, real case lists or names. Tests use fictitious, anonymized
  bulletins (`tests/fixtures/`), and CI fails if anyone commits a PDF or an `expedientes.toml`.
- Bulletin text stays in memory and is never written to disk.
- The state file stores SHA-256 fingerprints only.
- The alias you give each case never appears in issues.

## Development

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

To add a source: first the terms review in `docs/terminos.md` and its approval, then the
connector in `src/boletin_alertas/fuentes/` with tests.

## Author

Made by **Benjamín Esponda García** ([PIVOTEK](https://pivotek.mx)). Code under the
[MIT license](LICENSE). Not affiliated with the Mexico City Judiciary or the Federal Judiciary.
