# Voltly — AI-Powered Smart Shopping

<div align="center">

**A modern, offline-first electrical shopping assistant built with Python and vanilla JavaScript.**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![JavaScript](https://img.shields.io/badge/JavaScript-ES2020+-F7DF1E?logo=javascript&logoColor=black)](https://developer.mozilla.org/docs/Web/JavaScript)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

[Live Demo](http://127.0.0.1:8080) · [Features](#features) · [Architecture](#architecture) · [Quick Start](#quick-start) · [Roadmap](#roadmap)

</div>

> **Hackathon prototype:** Voltly is an independent, fictional shopping experience inspired by electrical retail. It is not affiliated with, endorsed by, or connected to ekt.kz. Catalog data, prices, specifications, and stock levels are demo data. No real orders or payments are processed.

## Preview

<p align="center">
  <img src="docs/smartshop-preview.png" alt="Voltly smart shopping storefront" width="100%">
</p>

## Features

- **Conversational product discovery** — search cables, lighting, protection, sockets, installation supplies, and tools in English, Russian, or Kazakh.
- **Grounded demo catalog** — transparent, explainable ranking based on the local product inventory.
- **Specifications and alternatives** — inspect product details and find compatible-looking substitutes.
- **Confirm-first cart** — proposed cart changes remain pending until the user explicitly confirms.
- **Replay-safe confirmation** — random expiring tokens prevent missing, reused, or invalid cart confirmations.
- **Local SQLite cart** — persistent cart and pending-proposal state with no external database or cloud dependency.
- **Responsive storefront** — polished desktop and mobile experience using only HTML, CSS, and JavaScript.
- **Zero runtime dependencies** — Python standard library only; no API key, npm, Node.js, or framework required.

## Architecture

```mermaid
flowchart LR
    U[User] -->|Browse / chat / cart| B[Responsive Web UI]
    B -->|REST JSON| S[Threaded HTTP Server]
    S --> E[Search and Intent Engine]
    E -->|Ranked products| D[(products.json)]
    S -->|Session state| Q[(SQLite)]
    E -->|Cart proposal| C[Pending Consent]
    C -->|Explicit confirmation| S
    S -->|Confirmed mutation| Q
    Q -->|Cart data| B
```

| Component | Responsibility |
|---|---|
| `server.py` | Threaded HTTP server, REST endpoints, session validation, consent enforcement |
| `engine.py` | Multilingual intent handling, product ranking, quantities, alternatives, and stock answers |
| `web/` | Responsive storefront, catalog controls, chat experience, and cart interface |
| `data/products.json` | Editable fictional product catalog |
| `data/demo.sqlite3` | Local demo cart and expiring pending-confirmation state |
| `tests/test_app.py` | Catalog, cart, and confirmation regression coverage |

## API

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/products?q=&category=` | Search and filter the demo catalog |
| `GET` | `/api/stats` | Return aggregate demo statistics |
| `POST` | `/api/chat` | Analyze a message and prepare search or cart results |
| `POST` | `/api/confirm` | The only endpoint that confirms and mutates the cart |
| `POST` | `/api/cancel` | Cancel a pending cart proposal |
| `GET` | `/api/cart?session=` | Read a session cart |
| `POST` | `/api/cart/remove` | Remove one product |
| `POST` | `/api/cart/clear` | Clear the session cart |

## Quick Start

### Windows

```bat
cd EKT_SmartShop_MVP
py -3 server.py
```

Open **http://127.0.0.1:8000**.

Or double-click `START_WINDOWS.bat`.

### Custom port

```bat
set EKT_PORT=8080
py -3 server.py
```

Open **http://127.0.0.1:8080**.

### macOS / Linux

```bash
python3 server.py
```

Python 3.10 or newer is required.

## Demo Prompts

```text
I need a 20-meter electrical cable
Do you have CAB-104 in stock?
Show me alternatives to CAB-104
What are the specifications of BRK-301?
Add 20 meters of CAB-101 to my cart
Мне нужна розетка с защитой IP44
Маған кабель керек
```

## Tests

```bat
py -3 -m unittest discover -s tests -v
```

## Safety and Data Model

- No customer accounts or authentication are implemented.
- Session IDs are browser-local demo identifiers, not security credentials.
- Cart additions require an explicit server-side confirmation token.
- Pending proposals expire after 10 minutes.
- SQLite is local and not suitable for public Internet deployment.
- Product suitability should always be verified by a qualified professional.

## Roadmap

- [ ] Ground the engine with a permitted real catalog and city-aware stock API
- [ ] Integrate a retrieval-augmented language model with cited catalog evidence
- [ ] Add compatibility and electrical-safety validation
- [ ] Add authenticated, exactly-once cart and checkout workflows
- [ ] Add automated deployment, analytics, and evaluation suites

## License

Released under the [MIT License](LICENSE).
