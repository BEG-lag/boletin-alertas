<p align="center">
  <a href="https://pivotek.mx"><img src="assets/pivotek-logo.svg" alt="PIVOTEK" width="200"></a>
</p>

<h1 align="center">boletin-alertas</h1>

<p align="center">
  <b>English</b> · <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="https://github.com/BEG-lag/boletin-alertas/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/BEG-lag/boletin-alertas/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python 3.12+" src="https://img.shields.io/badge/python-3.12%2B-cfff45?labelColor=0a0c10">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-eceee6?labelColor=0a0c10">
  <img alt="No third-party data" src="https://img.shields.io/badge/third--party_data-none-7fd8ff?labelColor=0a0c10">
</p>

<!-- demo:start -->
<p align="center">
  <img src="assets/demo.gif" alt="Terminal recording: a local list with two example case numbers (1446/2026 with the alias 'Atracción, cliente A', and 1234/2026 for Juzgado 3o Civil); boletin-alertas searches the Supreme Court Plenary official list for the 8 December 2026 session and finds 1446/2026, citing the official PDF link and the date consulted; then gh shows the alert issue that the Actions template opened in a private test repository, with no party names and without the alias." width="100%">
</p>
<p align="center"><sub>Real recording made with <a href="assets/demo/demo.tape"><code>assets/demo/demo.tape</code></a> (VHS): example case list, no party data. <a href="assets/demo.mp4">MP4 version</a>.</sub></p>
<!-- demo:end -->

**boletin-alertas** tells you when one of **your own** case numbers (*número de expediente*)
shows up in a Mexican court publication. Each user runs it on their own computer or in their own
private repository: there is no central server, and this repository publishes code, not data.

> **Important notices**
>
> - This is not legal advice or tax advice.
> - It does not replace reading the official bulletin. A missed alert, a misprinted number or a
>   format change can make the tool miss a case.
> - The legally valid notice is the one served by the court under the applicable procedural law;
>   this alert is only a reminder.

## Sources

Before each connector was written, the source's terms of use, robots.txt and privacy notices were
reviewed. Details (in Spanish) are in [docs/terminos.md](docs/terminos.md).

| Source | Light | What boletin-alertas does |
|:--|:--|:--|
| Supreme Court (SCJN) Plenary official lists (session agenda and rulings) | GREEN | Searches recent lists for your cases: `revisar --fuente scjn` |
| Mexico City Judiciary *Boletín Judicial* | AMBER | Only tells you it is out, with the official link and your list to check by hand: `publicado --fuente cdmx`. It does not read the PDF, because the court forbids text extraction |
| Federal Judiciary (PJF) *listas de acuerdos* | RED | Nothing: the lookup has reCAPTCHA and the Judicial Administration Body (OAJ) does not authorize monitoring services |
| Federal Administrative Court (TFJA) *Boletín Jurisdiccional* | RED | Nothing: all three lookups require reCAPTCHA |

You can also search any bulletin you already have as text or PDF (`revisar --boletin`).
Fixed rules: **captchas, passwords and PDF permissions are never bypassed**. If a PDF forbids text
extraction, the tool stops and asks you to read it yourself.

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

3. Search the Supreme Court's recent official lists:

```bash
uv run boletin-alertas revisar --fuente scjn --expedientes expedientes.toml
```

4. Find out whether today's Mexico City *Boletín Judicial* is out:

```bash
uv run boletin-alertas publicado --fuente cdmx --expedientes expedientes.toml
```

5. Or search a bulletin you already have:

```bash
uv run boletin-alertas revisar --boletin boletin.txt --expedientes expedientes.toml
```

Options:

| Option | What it does |
|:--|:--|
| `--boletin` | Path to a PDF or text file, `-` for stdin, or an `https://` URL |
| `--fuente scjn` | Supreme Court Plenary official lists |
| `--expedientes` | Your TOML list; if omitted, read from `BOLETIN_EXPEDIENTES` |
| `--fecha YYYY-MM-DD` | Bulletin date, session date (SCJN) or publication date (CDMX) |
| `--dias N` | With `--fuente scjn`: lists uploaded in the last N days (7) |
| `--aviso consola\|correo\|issue` | Where to send alerts; repeatable |
| `--estado file.json` | Do not repeat alerts; stores SHA-256 fingerprints only |
| `--extracto` | Print the matching lines to your console |

Exit codes: `0` done (with or without matches), `2` input or source error, `3` the PDF forbids
text extraction or needs a password, `4` an alert failed.

`uv run boletin-alertas fuentes` lists the reviewed sources and their status.

### How numbers are matched

- Leading zeros are ignored: `0450/2025` is `450/2025`.
- Without a suffix in your list, any sub-file matches: `2194/2026` finds `2194/2026/001` and
  `2194/2026/002`. With a suffix, only that one.
- Separators `/` or `-`, with spaces and line breaks: `421- 2026- 02`, `2213-2022-00`.
- The year in the publication must have four digits, so dates like `11-12-2026` are not
  mistaken for case numbers.
- The court is taken from the last all-caps heading containing words such as SALA, JUZGADO,
  TRIBUNAL or PLENO. It is a heuristic: check the publication if the layout changes.

## Alerts

- **Console.**
- **Email:** through your own SMTP server. Variables `BOLETIN_SMTP_HOST`, `BOLETIN_SMTP_PORT`
  (465 uses SSL; any other port uses STARTTLS), `BOLETIN_SMTP_USUARIO`, `BOLETIN_SMTP_CLAVE`,
  `BOLETIN_CORREO_PARA` and, optionally, `BOLETIN_CORREO_DE`.
- **Issue:** in `GITHUB_REPOSITORY` with `GITHUB_TOKEN`. **Refuses if the repository is public.**

No alert carries party names or publication text: only number, court, date and line. SCJN alerts
cite the PDF link and the date it was consulted, as the Court's terms of use request.

## GitHub Actions in your private repository

[plantillas/alertas.yml](plantillas/alertas.yml) runs every weekday at 09:30 Mexico City time
and searches the SCJN lists for your cases. Use it in a **private** repository of yours (a fork of
a public repo cannot be private: use "Use this template" or import it). Your list goes in the
`BOLETIN_EXPEDIENTES` secret, not in the code.

The Mexico City bulletin notice **does not work from GitHub Actions**: that server answers 403 to
GitHub-hosted runners and boletin-alertas respects the block. Run it from your own computer, for
example with cron (weekdays, 08:00):

```cron
0 8 * * 1-5 cd ~/boletin-alertas && uv run boletin-alertas publicado --fuente cdmx --expedientes expedientes.toml --estado .boletin-alertas/estado.json --aviso correo
```

## Privacy by design

- The repository holds no bulletins, real case lists or names. Tests use fictitious, anonymized
  publications (`tests/fixtures/`), and CI fails if anyone commits a PDF or an
  `expedientes.toml`.
- Publication text stays in memory and is never written to disk.
- The state file stores SHA-256 fingerprints only.
- The alias you give each case never appears in issues.

## Development

```bash
uv run pytest
uv run ruff check . && uv run ruff format --check .
```

Tests never touch the network. A weekly live check ([live.yml](.github/workflows/live.yml)) only
reads the official listing pages to catch layout changes.

To add a source: first the terms review in `docs/terminos.md`, then the connector in
`src/boletin_alertas/fuentes/` with tests.

## Author

Made by **Benjamín Esponda García** ([PIVOTEK](https://pivotek.mx)). Code under the
[MIT license](LICENSE). Not affiliated with the Supreme Court of Mexico, the Mexico City
Judiciary, the Federal Judiciary or the TFJA.
