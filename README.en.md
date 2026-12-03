# Datacool

[Français](README.md) · **English** · [Español](README.es.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Português](README.pt.md)

Datacool lets you work with an outside AI (ChatGPT, Claude, Mistral…) on confidential documents without handing it the names, contact details, numbers and amounts they contain.

It runs on your machine or on your server. It replaces each piece of sensitive information with a token and keeps the mapping encrypted on your side. When the AI's answer comes back, it puts the real values back in place of the tokens.

```
Before    Meeting on 12 March with Claire Moreau (Nova Industrie), IBAN FR76 3000 6000 0112 3456 7890 189.
Sent      Meeting on 12 March with [[PER_3F9A1C2B]] ([[ORG_81D04E77]]), IBAN [[REF_C02B5A19]].
Answer    [[PER_3F9A1C2B]] must approve the amendment before the end of the month.
Restored  Claire Moreau must approve the amendment before the end of the month.
```

Tokens stay the same from one document to the next within a project, so the AI can follow who does what without knowing who they are.

> Reversible pseudonymisation is not anonymisation. Datacool reduces what leaves your environment; it does not guarantee GDPR compliance and does not catch everything (see [Limitations](#limitations)).

## Two products

| | What for | Where | Get started |
|---|---|---|---|
| **Datacool Studio** | Documents: PDF, Word, spreadsheets, scans. You drop them in, review the reference list, export the protected version, then restore the answer. | On your Mac or your server | [Install locally (Mac)](#install-locally-mac) |
| **Datacool for Chrome** | Conversations in Claude, ChatGPT and Gemini, and any input field of a site you turn it on for. Each message is reviewed in a side panel before it leaves, and the answer shows up there with the real names. | In your browser | [`extension/README.en.md`](extension/README.en.md) · [Chrome Web Store](https://chromewebstore.google.com/detail/datacool/aifidncabofihmhkdohnjdcdcmpjbgbg) |

Both use the same token format and the same detection rules. The extension's engine, **Datacool Lite** ([`lite/`](lite/README.md)), is a dependency-free TypeScript library that other applications can build in.

The rest of this document covers Studio; the extension has its own [README](extension/README.en.md). Both interfaces are available in French, English, Spanish, German, Italian and Portuguese, following the browser's language.

## How it works (Studio)

1. Import of PDF (text or scanned), DOCX, TXT, Markdown, images, CSV, XLSX and JSON. The format is recognised from the file's content, whatever its extension, and every file is encrypted as soon as it arrives.
2. Detection, by several engines that complement each other: rules and validators (IBAN, SIREN, e-mails, phone numbers…), the GLiNER model run locally for names of people and organisations, a dictionary specific to the project, then propagation of already known values.
3. Building the reference list: each person, organisation or number becomes an entity with a unique token. Likely variants ("C. Moreau", "Moreau" alone) are suggested for linking, and you decide.
4. Controlled export. A second pass reads each pseudonymised file again and holds back any that still contains a suspicious value. If the detection engine is unavailable, nothing leaves.
5. Restoration: you paste the AI's answer and the project's tokens are replaced by the real values, locally. Unknown or altered tokens are flagged.

For spreadsheets, per-column rules choose the transformation: token, fake value, amount range, date shift, removal or kept as is.

Everything goes through an HTTP API (`/api/v1`). The web interface is just one client of it, so another application can call Datacool as a private service.

## Stack

| Layer | Choice |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, SQLite, Alembic migrations |
| Detection | GLiNER `gliner_multi-v2.1` (local, offline), in-house rules and validators |
| OCR | Apple Vision on Mac, Tesseract in a container |
| Encryption | AES-256-GCM (`cryptography` library), one key per project, protected by a master key kept in the macOS keychain or in a secret file |
| Interface | React, Vite, Tailwind, served by the API on the same port |
| Tooling | uv (Python), npm (interface), pytest |
| Server deployment | Docker, Caddy (HTTPS) |

No call to an outside LLM, no telemetry, no font or script loaded from the Internet.

## Install locally (Mac)

Requirements: an Apple Silicon Mac with 8 GB of memory, [uv](https://docs.astral.sh/uv/) and Node.js.

```bash
brew install uv node
```

```bash
scripts/install-mac.sh
```

```bash
scripts/start-mac.sh
```

The installation downloads Python 3.12, the dependencies and the GLiNER model (about 1.2 GB). After that, Datacool works without the Internet.

Open http://127.0.0.1:8765. The interactive API documentation is at http://127.0.0.1:8765/api/v1/docs. Datacool only listens on 127.0.0.1.

The GLiNER model (about 2.6 GB in memory) is loaded only at the first detection and unloaded after 15 minutes without use; the next detection then waits about 10 s.

On first start, a master key is created in the macOS keychain (service `fr.datacool.app`). **Without it, projects cannot be read.** Data lives in `~/Library/Application Support/Datacool/`.

Details and troubleshooting: [`docs/INSTALL_MAC.md`](docs/INSTALL_MAC.md). Server installation (Linux, Docker): [`docs/INSTALL_SERVER.md`](docs/INSTALL_SERVER.md). These guides are in French.

### Try it with the fictitious corpus

The repository contains a set of made-up documents (the Nova Industrie company: contract, meeting notes, CRM export, scanned lease…) with deliberate traps, described in `demo/nova/TRAPS.md`.

```bash
cd backend && uv run datacool demo load ../demo/nova
```

Then open the project in the interface, run the processing, review the reference list and export.

### Develop

```bash
cd backend && uv sync --group demo --extra ner
```

```bash
cd backend && DATACOOL_MODE=mac uv run --extra ner datacool serve
```

To work on the interface with hot reload, run Vite in a second terminal (http://127.0.0.1:5173, the API is reached through Vite's proxy). The server must then accept that origin: add `DATACOOL_ALLOWED_ORIGINS='["http://127.0.0.1:5173"]'` to the previous command.

```bash
cd frontend && npm ci && npm run dev
```

Tests (no outgoing network access):

```bash
cd backend && uv run pytest
```

`uv run datacool --help` lists the rest: backups, key rotation, service accounts, models, performance measurements.

## Limitations

- Detection is imperfect: on our fictitious sets, it finds 83 to 97% of protected mentions depending on the set (`docs/BENCHMARK.md`). What no engine detects goes out in clear text: review the reference list before exporting.
- A job title, a place or a number left in clear can be enough to recognise someone (indirect identification).
- Losing the master key makes the data unrecoverable. Backing it up and rotating it are manual procedures.
- Not yet checked in real conditions: installation on a fresh Mac, amd64 image, deployment on Scaleway.
- Chrome extension: it protects text only (a file attached with the site's button goes as is). Without its detection model, a name missing from the dictionary and with no recognisable form goes out in clear.

Full list: [`docs/LIMITATIONS.md`](docs/LIMITATIONS.md). Progress by phase: [`ROADMAP.md`](ROADMAP.md).

## Documentation

The documents below are in French.

| File | Content |
|---|---|
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Modules, data model, API |
| [`SECURITY.md`](SECURITY.md), [`THREAT_MODEL.md`](THREAT_MODEL.md) | Security measures, threat model |
| [`docs/API_CONTRACTS.md`](docs/API_CONTRACTS.md), [`docs/openapi-v1.json`](docs/openapi-v1.json) | API v1 contracts |
| [`docs/BENCHMARK.md`](docs/BENCHMARK.md) | Detection and performance measurements |
| [`docs/DEPLOY_SCALEWAY.md`](docs/DEPLOY_SCALEWAY.md) | Deployment as a private service |
| [`docs/DEPENDENCIES.md`](docs/DEPENDENCIES.md) | Dependencies and licences |
| [`docs/adr/`](docs/adr/) | Architecture decisions |
| [`extension/README.en.md`](extension/README.en.md) | Chrome extension: installation, use, tests (in English) |
| [`lite/README.md`](lite/README.md) | Datacool Lite, the TypeScript engine |
| [`PRODUCT_SPEC.md`](PRODUCT_SPEC.md), [`UX_SPEC.md`](UX_SPEC.md) | Product specification, UX decisions |
| [`TEST_PLAN.md`](TEST_PLAN.md) | What the tests cover |

## Licence

Apache 2.0, see [`LICENSE`](LICENSE) and [`NOTICE`](NOTICE). The GLiNER model, downloaded at installation, has its own licence (Apache 2.0).
