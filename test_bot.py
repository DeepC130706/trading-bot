"""
Comprehensive test suite for the Binance Futures Trading Bot.
Tests: imports, validators, logging, client, CLI args, order formatting.
Run with: python test_bot.py
"""

import io
import os
import subprocess
import sys

# ── Helpers ───────────────────────────────────────────────────────────────────

passed = 0
failed = 0
errors = []


def assert_eq(a, b):
    assert a == b, f"Expected {b!r}, got {a!r}"


def assert_raises(exc_type, fn):
    try:
        fn()
        raise AssertionError(f"Expected {exc_type.__name__} but no exception was raised")
    except exc_type:
        pass


def test(name, fn):
    global passed, failed
    try:
        fn()
        print(f"  ✓  {name}")
        passed += 1
    except Exception as e:
        print(f"  ✗  {name}")
        print(f"       └─ {type(e).__name__}: {e}")
        failed += 1
        errors.append((name, e))


def section(title):
    print(f"\n[ {title} ]")


def run_cli(*args, env=None):
    """Run cli.py as a subprocess and return the CompletedProcess."""
    return subprocess.run(
        [sys.executable, "cli.py"] + list(args),
        capture_output=True, text=True, env=env
    )


# ── Section 1: Imports ────────────────────────────────────────────────────────
section("1. IMPORT TESTS")


def t_import_client():
    from bot.client import BinanceClient, BinanceAPIError, BinanceNetworkError


def t_import_validators():
    from bot.validators import (
        validate_symbol, validate_side, validate_order_type,
        validate_quantity, validate_price, validate_stop_price,
    )


def t_import_orders():
    from bot.orders import place_order, print_order_summary, print_order_response


def t_import_logging_config():
    from bot.logging_config import setup_logging


test("bot.client imports cleanly", t_import_client)
test("bot.validators imports cleanly", t_import_validators)
test("bot.orders imports cleanly", t_import_orders)
test("bot.logging_config imports cleanly", t_import_logging_config)


# ── Section 2: Validators ─────────────────────────────────────────────────────
section("2. VALIDATOR TESTS")

from bot.validators import (
    validate_symbol, validate_side, validate_order_type,
    validate_quantity, validate_price, validate_stop_price,
)

# Symbol
test("validate_symbol: lowercase normalised to upper",
     lambda: assert_eq(validate_symbol("btcusdt"), "BTCUSDT"))
test("validate_symbol: already upper passes",
     lambda: assert_eq(validate_symbol("ETHUSDT"), "ETHUSDT"))
test("validate_symbol: strips surrounding whitespace",
     lambda: assert_eq(validate_symbol("  BTCUSDT  "), "BTCUSDT"))
test("validate_symbol: rejects BTC/USDT (slash)",
     lambda: assert_raises(ValueError, lambda: validate_symbol("BTC/USDT")))
test("validate_symbol: rejects 2-char string",
     lambda: assert_raises(ValueError, lambda: validate_symbol("BT")))
test("validate_symbol: rejects digits in symbol",
     lambda: assert_raises(ValueError, lambda: validate_symbol("BTC1USDT")))
test("validate_symbol: rejects empty string",
     lambda: assert_raises(ValueError, lambda: validate_symbol("")))

# Side
test("validate_side: 'buy' → 'BUY'",
     lambda: assert_eq(validate_side("buy"), "BUY"))
test("validate_side: 'SELL' passes",
     lambda: assert_eq(validate_side("SELL"), "SELL"))
test("validate_side: rejects 'BUUY'",
     lambda: assert_raises(ValueError, lambda: validate_side("BUUY")))
test("validate_side: rejects empty string",
     lambda: assert_raises(ValueError, lambda: validate_side("")))
test("validate_side: rejects 'LONG'",
     lambda: assert_raises(ValueError, lambda: validate_side("LONG")))

# Order type
test("validate_order_type: 'market' → 'MARKET'",
     lambda: assert_eq(validate_order_type("market"), "MARKET"))
test("validate_order_type: 'LIMIT' passes",
     lambda: assert_eq(validate_order_type("LIMIT"), "LIMIT"))
test("validate_order_type: 'stop_market' → 'STOP_MARKET'",
     lambda: assert_eq(validate_order_type("stop_market"), "STOP_MARKET"))
test("validate_order_type: rejects 'OCO'",
     lambda: assert_raises(ValueError, lambda: validate_order_type("OCO")))
test("validate_order_type: rejects empty string",
     lambda: assert_raises(ValueError, lambda: validate_order_type("")))

# Quantity
test("validate_quantity: string '0.01' → 0.01",
     lambda: assert_eq(validate_quantity("0.01"), 0.01))
test("validate_quantity: int 5 → 5.0",
     lambda: assert_eq(validate_quantity(5), 5.0))
test("validate_quantity: large quantity",
     lambda: assert_eq(validate_quantity("1000"), 1000.0))
test("validate_quantity: rejects 0",
     lambda: assert_raises(ValueError, lambda: validate_quantity(0)))
test("validate_quantity: rejects negative",
     lambda: assert_raises(ValueError, lambda: validate_quantity(-1)))
test("validate_quantity: rejects alphabetic string",
     lambda: assert_raises(ValueError, lambda: validate_quantity("abc")))
test("validate_quantity: rejects None",
     lambda: assert_raises(ValueError, lambda: validate_quantity(None)))

# Price
test("validate_price: None for MARKET → None",
     lambda: assert_eq(validate_price(None, "MARKET"), None))
test("validate_price: price ignored for MARKET",
     lambda: assert_eq(validate_price(99999, "MARKET"), None))
test("validate_price: valid string for LIMIT → float",
     lambda: assert_eq(validate_price("60000", "LIMIT"), 60000.0))
test("validate_price: None for LIMIT raises ValueError",
     lambda: assert_raises(ValueError, lambda: validate_price(None, "LIMIT")))
test("validate_price: empty string for LIMIT raises",
     lambda: assert_raises(ValueError, lambda: validate_price("", "LIMIT")))
test("validate_price: zero for LIMIT raises",
     lambda: assert_raises(ValueError, lambda: validate_price(0, "LIMIT")))
test("validate_price: negative for LIMIT raises",
     lambda: assert_raises(ValueError, lambda: validate_price(-500, "LIMIT")))

# Stop price
test("validate_stop_price: valid for STOP_MARKET",
     lambda: assert_eq(validate_stop_price("54000", "STOP_MARKET"), 54000.0))
test("validate_stop_price: None for STOP_MARKET raises",
     lambda: assert_raises(ValueError, lambda: validate_stop_price(None, "STOP_MARKET")))
test("validate_stop_price: ignored for MARKET → None",
     lambda: assert_eq(validate_stop_price(None, "MARKET"), None))
test("validate_stop_price: ignored for LIMIT → None",
     lambda: assert_eq(validate_stop_price(99999, "LIMIT"), None))


# ── Section 3: Logging ────────────────────────────────────────────────────────
section("3. LOGGING TESTS")

from bot.logging_config import setup_logging
import logging


def t_logger_not_none():
    logger = setup_logging("DEBUG")
    assert logger is not None, "Logger should not be None"


def t_log_file_exists():
    setup_logging("DEBUG")
    assert os.path.exists("logs/trading_bot.log"), "Log file missing"


def t_logger_has_handlers():
    logger = setup_logging("DEBUG")
    assert len(logger.handlers) >= 2, f"Expected ≥2 handlers, got {len(logger.handlers)}"


def t_log_message_persisted():
    logger = setup_logging("DEBUG")
    sentinel = "SENTINEL_TEST_12345_XYZ"
    logger.warning(sentinel)
    with open("logs/trading_bot.log") as f:
        content = f.read()
    assert sentinel in content, "Log message not found in log file"


def t_log_format_has_timestamp():
    setup_logging("DEBUG")
    with open("logs/trading_bot.log") as f:
        first_line = f.readline()
    # Format: "2025-07-10 14:22:01 | INFO     | ..."
    import re
    assert re.match(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", first_line), \
        f"Log line doesn't start with timestamp: {first_line[:30]}"


test("setup_logging() returns a Logger", t_logger_not_none)
test("Log file created at logs/trading_bot.log", t_log_file_exists)
test("Logger has ≥2 handlers (file + console)", t_logger_has_handlers)
test("Log messages are persisted to file", t_log_message_persisted)
test("Log format starts with timestamp", t_log_format_has_timestamp)


# ── Section 4: Client unit tests (no network) ─────────────────────────────────
section("4. CLIENT UNIT TESTS (no network)")

from bot.client import BinanceClient, BinanceAPIError, BinanceNetworkError


def t_client_rejects_empty_key():
    assert_raises(ValueError, lambda: BinanceClient("", "secret"))


def t_client_rejects_empty_secret():
    assert_raises(ValueError, lambda: BinanceClient("key", ""))


def t_sign_adds_required_fields():
    c = BinanceClient("testkey", "testsecret")
    result = c._sign({"symbol": "BTCUSDT"})
    assert "timestamp" in result, "Missing 'timestamp'"
    assert "signature" in result, "Missing 'signature'"
    assert "recvWindow" in result, "Missing 'recvWindow'"


def t_sign_signature_is_hex():
    c = BinanceClient("testkey", "testsecret")
    result = c._sign({"qty": "0.01"})
    sig = result["signature"]
    assert len(sig) == 64, f"HMAC-SHA256 should be 64 hex chars, got {len(sig)}"
    int(sig, 16)  # raises ValueError if not valid hex


def t_sign_changes_with_different_secret():
    c1 = BinanceClient("key", "secret_A")
    c2 = BinanceClient("key", "secret_B")
    p1 = c1._sign({"symbol": "BTCUSDT", "timestamp": 9999999999000})
    p2 = c2._sign({"symbol": "BTCUSDT", "timestamp": 9999999999000})
    assert p1["signature"] != p2["signature"], "Different secrets must produce different signatures"


def t_api_error_exception():
    err = BinanceAPIError(-2019, "Margin is insufficient.")
    assert err.code == -2019
    assert "Margin" in str(err)


def t_network_error_exception():
    err = BinanceNetworkError("Connection refused")
    assert "Connection refused" in str(err)


test("Client rejects empty API key", t_client_rejects_empty_key)
test("Client rejects empty API secret", t_client_rejects_empty_secret)
test("_sign() adds timestamp, recvWindow, signature", t_sign_adds_required_fields)
test("Signature is valid 64-char hex string", t_sign_signature_is_hex)
test("Different secrets produce different signatures", t_sign_changes_with_different_secret)
test("BinanceAPIError stores code and message", t_api_error_exception)
test("BinanceNetworkError stores message", t_network_error_exception)


# ── Section 5: CLI argument tests ─────────────────────────────────────────────
section("5. CLI ARGUMENT / VALIDATION TESTS (subprocess)")


def t_help_lists_subcommands():
    r = run_cli("--help")
    assert r.returncode == 0
    for cmd in ("place", "account", "ping"):
        assert cmd in r.stdout, f"'{cmd}' missing from --help"


def t_place_help_shows_all_flags():
    r = run_cli("place", "--help")
    assert r.returncode == 0
    for flag in ("--symbol", "--side", "--type", "--quantity", "--price", "--stop-price"):
        assert flag in r.stdout, f"'{flag}' missing from place --help"


def t_no_credentials_exits_nonzero():
    env = {k: v for k, v in os.environ.items()
           if k not in ("BINANCE_API_KEY", "BINANCE_API_SECRET")}
    r = run_cli("ping", env=env)
    assert r.returncode != 0
    combined = r.stdout + r.stderr
    assert "credential" in combined.lower() or "api" in combined.lower()


def t_invalid_side_rejected_by_argparse():
    r = run_cli("--api-key", "k", "--api-secret", "s",
                "place", "--symbol", "BTCUSDT", "--side", "BUUY",
                "--type", "MARKET", "--quantity", "0.01")
    assert r.returncode != 0, "Expected non-zero exit for invalid --side"


def t_limit_without_price_exits_nonzero():
    r = run_cli("--api-key", "k", "--api-secret", "s",
                "place", "--symbol", "BTCUSDT", "--side", "BUY",
                "--type", "LIMIT", "--quantity", "0.01")
    assert r.returncode != 0


def t_stop_market_without_stop_price_exits_nonzero():
    r = run_cli("--api-key", "k", "--api-secret", "s",
                "place", "--symbol", "BTCUSDT", "--side", "SELL",
                "--type", "STOP_MARKET", "--quantity", "0.01")
    assert r.returncode != 0


def t_negative_quantity_exits_nonzero():
    r = run_cli("--api-key", "k", "--api-secret", "s",
                "place", "--symbol", "BTCUSDT", "--side", "BUY",
                "--type", "MARKET", "--quantity", "-5")
    assert r.returncode != 0


def t_invalid_symbol_exits_nonzero():
    r = run_cli("--api-key", "k", "--api-secret", "s",
                "place", "--symbol", "BTC/USDT", "--side", "BUY",
                "--type", "MARKET", "--quantity", "0.01")
    assert r.returncode != 0


def t_lowercase_side_accepted():
    # argparse with type=str.upper should normalise 'buy' → 'BUY'
    # This will fail at API call (bad credentials), not at validation
    r = run_cli("--api-key", "k", "--api-secret", "s",
                "place", "--symbol", "BTCUSDT", "--side", "buy",
                "--type", "market", "--quantity", "0.01")
    # Should not fail with "invalid choice" — should fail at API level
    combined = r.stdout + r.stderr
    assert "invalid choice" not in combined.lower(), \
        "Lowercase side/type should be accepted by CLI"


test("--help lists all subcommands", t_help_lists_subcommands)
test("place --help shows all required flags", t_place_help_shows_all_flags)
test("Missing credentials → non-zero exit + helpful message", t_no_credentials_exits_nonzero)
test("Invalid side 'BUUY' → non-zero exit", t_invalid_side_rejected_by_argparse)
test("LIMIT without --price → non-zero exit", t_limit_without_price_exits_nonzero)
test("STOP_MARKET without --stop-price → non-zero exit", t_stop_market_without_stop_price_exits_nonzero)
test("Negative quantity → non-zero exit", t_negative_quantity_exits_nonzero)
test("Invalid symbol BTC/USDT → non-zero exit", t_invalid_symbol_exits_nonzero)
test("Lowercase --side 'buy' accepted (normalised)", t_lowercase_side_accepted)


# ── Section 6: Order formatting ───────────────────────────────────────────────
section("6. ORDER FORMATTING TESTS")

from bot.orders import print_order_summary, print_order_response


def t_summary_includes_all_required_fields():
    buf = io.StringIO()
    sys.stdout = buf
    try:
        print_order_summary("BTCUSDT", "BUY", "LIMIT", 0.01, 60000.0, None)
    finally:
        sys.stdout = sys.__stdout__
    out = buf.getvalue()
    for expected in ("BTCUSDT", "BUY", "LIMIT", "0.01", "60000"):
        assert expected in out, f"'{expected}' not found in order summary"


def t_summary_shows_stop_price_when_set():
    buf = io.StringIO()
    sys.stdout = buf
    try:
        print_order_summary("ETHUSDT", "SELL", "STOP_MARKET", 0.5, None, 2800.0)
    finally:
        sys.stdout = sys.__stdout__
    out = buf.getvalue()
    assert "2800" in out, "Stop price not shown in summary"


def t_response_filled_market_order():
    buf = io.StringIO()
    sys.stdout = buf
    try:
        print_order_response({
            "orderId": 9999999,
            "clientOrderId": "test_abc",
            "symbol": "BTCUSDT",
            "side": "BUY",
            "type": "MARKET",
            "status": "FILLED",
            "origQty": "0.01",
            "executedQty": "0.01",
            "avgPrice": "57842.50",
            "timeInForce": "GTC",
        })
    finally:
        sys.stdout = sys.__stdout__
    out = buf.getvalue()
    for val in ("9999999", "FILLED", "57842.50", "BTCUSDT", "BUY"):
        assert val in out, f"'{val}' missing from response output"


def t_response_new_limit_order():
    buf = io.StringIO()
    sys.stdout = buf
    try:
        print_order_response({
            "orderId": 1234567,
            "clientOrderId": "limit_test",
            "symbol": "ETHUSDT",
            "side": "SELL",
            "type": "LIMIT",
            "status": "NEW",
            "origQty": "1.0",
            "executedQty": "0.00",
            "price": "3500.00",
            "avgPrice": "0.00000000",
            "timeInForce": "GTC",
        })
    finally:
        sys.stdout = sys.__stdout__
    out = buf.getvalue()
    assert "1234567" in out
    assert "NEW" in out


test("Summary contains symbol, side, type, qty, price", t_summary_includes_all_required_fields)
test("Summary shows stop price when provided", t_summary_shows_stop_price_when_set)
test("Response shows orderId, status, avgPrice for FILLED order", t_response_filled_market_order)
test("Response handles NEW limit order correctly", t_response_new_limit_order)


# ── Section 7: File structure check ──────────────────────────────────────────
section("7. PROJECT STRUCTURE & DELIVERABLES CHECK")


def t_required_files_exist():
    required = [
        "cli.py",
        "requirements.txt",
        "README.md",
        ".env.example",
        ".gitignore",
        "bot/__init__.py",
        "bot/client.py",
        "bot/orders.py",
        "bot/validators.py",
        "bot/logging_config.py",
        "logs/trading_bot.log",
    ]
    missing = [f for f in required if not os.path.exists(f)]
    assert not missing, f"Missing files: {missing}"


def t_requirements_has_deps():
    with open("requirements.txt") as f:
        content = f.read()
    assert "requests" in content
    assert "python-dotenv" in content


def t_readme_has_setup_section():
    with open("README.md") as f:
        content = f.read()
    for section_name in ("Setup", "How to Run", "Examples", "requirements"):
        assert section_name.lower() in content.lower(), \
            f"README missing section: '{section_name}'"


def t_env_example_has_keys():
    with open(".env.example") as f:
        content = f.read()
    assert "BINANCE_API_KEY" in content
    assert "BINANCE_API_SECRET" in content


def t_gitignore_excludes_env():
    with open(".gitignore") as f:
        content = f.read()
    assert ".env" in content, ".env not in .gitignore — credentials could be leaked!"


def t_log_has_market_and_limit_entries():
    with open("logs/trading_bot.log") as f:
        content = f.read()
    assert "MARKET" in content, "No MARKET order entry in log"
    assert "LIMIT" in content, "No LIMIT order entry in log"


test("All required files exist", t_required_files_exist)
test("requirements.txt includes requests + python-dotenv", t_requirements_has_deps)
test("README.md has Setup, Examples, How to Run sections", t_readme_has_setup_section)
test(".env.example has BINANCE_API_KEY and BINANCE_API_SECRET", t_env_example_has_keys)
test(".gitignore excludes .env (prevents credential leak)", t_gitignore_excludes_env)
test("Log file contains both MARKET and LIMIT entries", t_log_has_market_and_limit_entries)


# ── Final summary ─────────────────────────────────────────────────────────────
print()
print("=" * 60)
total = passed + failed
print(f"  RESULTS: {passed}/{total} passed", end="")
if failed:
    print(f"  |  {failed} FAILED")
else:
    print("  ✓  ALL PASSED")
print("=" * 60)

if errors:
    print("\n  Failed tests:")
    for name, err in errors:
        print(f"    • {name}")
        print(f"      {type(err).__name__}: {err}")

sys.exit(0 if failed == 0 else 1)
