# Binance Futures Testnet Trading Bot

A clean, production-quality Python CLI application for placing orders on the
[Binance Futures Testnet](https://testnet.binancefuture.com) (USDT-M).

---

## Features

- **Market & Limit orders** (BUY / SELL) — core requirement
- **Stop-Market orders** — bonus order type
- **Clean CLI** via `argparse` with descriptive help text and examples
- **Layered architecture**: client → orders → validators → CLI
- **Structured logging** to a rotating log file (`logs/trading_bot.log`) + console
- **Robust error handling**: validates all inputs before hitting the API, and handles API/network failures gracefully
- **Credential management**: via `.env` file, environment variables, or CLI flags

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API wrapper (auth, signing, requests)
│   ├── orders.py          # Order placement logic + pretty-print helpers
│   ├── validators.py      # Input validation (symbol, side, type, qty, price)
│   └── logging_config.py  # Rotating file + console logging setup
├── logs/
│   └── trading_bot.log    # Sample log file (auto-created on first run)
├── cli.py                 # CLI entry point (argparse)
├── .env.example           # Credential template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading-bot
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up Binance Futures Testnet credentials

1. Register at [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Generate API Key + Secret from the testnet dashboard
3. Copy `.env.example` to `.env` and add your credentials:

```bash
cp .env.example .env
```

```ini
# .env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> **Security:** `.env` is listed in `.gitignore` and will never be committed.

---

## How to Run

### Check connectivity

```bash
python cli.py ping
```

```
  ✓ Connected to Binance Testnet — Server time: 1720618800123 ms
```

---

### Place a Market BUY order

```bash
python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

```
=======================================================
          ORDER REQUEST SUMMARY
=======================================================
  Symbol     : BTCUSDT
  Side       : BUY
  Order Type : MARKET
  Quantity   : 0.01
=======================================================

-------------------------------------------------------
          ORDER RESPONSE
-------------------------------------------------------
  Order ID      : 4381920
  Client OID    : web_ZkfQ7nBjp2mS0Aez6
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Quantity      : 0.01
  Executed Qty  : 0.01
  Avg Price     : 57842.5
  Time in Force : GTC
-------------------------------------------------------

  ✓ Order placed successfully! Status: FILLED
```

---

### Place a Limit SELL order

```bash
python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 60000
```

---

### Place a Stop-Market order (bonus type)

```bash
python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 54000
```

---

### View account balance

```bash
python cli.py account
```

---

### Increase console log verbosity (for debugging)

```bash
python cli.py --log-level DEBUG place --symbol ETHUSDT --side BUY --type MARKET --quantity 0.1
```

> By default, only `WARNING` and above is shown on the console.  
> The log file (`logs/trading_bot.log`) always captures `DEBUG` and above.

---

### Pass credentials via flags (instead of .env)

```bash
python cli.py --api-key YOUR_KEY --api-secret YOUR_SECRET place \
  --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01
```

---

## Full CLI Reference

```
usage: trading_bot [-h] [--log-level {DEBUG,INFO,WARNING,ERROR}]
                   [--api-key API_KEY] [--api-secret API_SECRET]
                   {place,account,ping} ...

Subcommands:
  place       Place a futures order
  account     Display account balance summary
  ping        Check connectivity to Binance Testnet

place arguments:
  --symbol    Trading pair symbol (e.g. BTCUSDT)         [required]
  --side      BUY or SELL                                 [required]
  --type      MARKET, LIMIT, or STOP_MARKET               [required]
  --quantity  Order quantity in base asset                [required]
  --price     Limit price (required for LIMIT orders)
  --stop-price Stop trigger price (required for STOP_MARKET)
  --reduce-only Only reduce an existing position
```

---

## Logging

All API activity is automatically logged to `logs/trading_bot.log`:

- **DEBUG**: full request params and raw response bodies
- **INFO**: successful order placements, connectivity events
- **WARNING**: unexpected order statuses
- **ERROR**: API errors (with error code + message), network failures, validation failures

Log files rotate automatically at 5 MB (3 backup files kept).

---

## Error Handling

| Scenario | Behaviour |
|---|---|
| Missing required flag (e.g. `--price` for LIMIT) | Validation error printed; exit code 1 |
| Invalid symbol format | Descriptive error before any API call |
| API error (e.g. insufficient margin) | Error code + message shown; logged |
| Network timeout / connection refused | Friendly network error message; logged |
| Missing credentials | Clear instructions on how to provide them |

---

## Assumptions

- The bot targets **Binance USDT-M Futures Testnet** only (`https://testnet.binancefuture.com`).  
  Changing to mainnet requires only swapping the `BASE_URL` in `client.py`.
- **Hedge mode** is not supported; all orders use `positionSide=BOTH` (one-way mode, Binance default).
- Quantity precision is passed as-is from the CLI. Binance will reject orders that violate lot size filters — check [Testnet Exchange Info](https://testnet.binancefuture.com/fapi/v1/exchangeInfo) for per-symbol rules.
- `python-binance` library is intentionally **not** used; all API communication is via direct `requests` calls for full transparency and portability.

---

## Dependencies

| Package | Purpose |
|---|---|
| `requests` | HTTP client for REST API calls |
| `python-dotenv` | Load `.env` credentials automatically |

Install with:
```bash
pip install -r requirements.txt
```

---

## License

MIT
