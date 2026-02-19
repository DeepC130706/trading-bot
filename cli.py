"""
CLI entry point for the Binance Futures Testnet Trading Bot.
Uses argparse for argument parsing with comprehensive validation and help text.

Supported commands:
    place   — place a MARKET, LIMIT, or STOP_MARKET order
    account — display account balance summary
    ping    — check connectivity to Binance Testnet
"""

from __future__ import annotations

import argparse
import logging
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceAPIError, BinanceClient, BinanceNetworkError
from bot.logging_config import setup_logging
from bot.orders import place_order
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

load_dotenv()  # load .env if present


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet Trading Bot",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Market BUY
  python cli.py place --symbol BTCUSDT --side BUY --type MARKET --quantity 0.01

  # Limit SELL
  python cli.py place --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.01 --price 95000

  # Stop-Market SELL (bonus order type)
  python cli.py place --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.01 --stop-price 90000

  # Account balance
  python cli.py account

  # Connectivity check
  python cli.py ping
""",
    )

    parser.add_argument(
        "--log-level",
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Console log verbosity (file always logs DEBUG). Default: WARNING",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Binance API key (or set BINANCE_API_KEY env var / .env file)",
    )
    parser.add_argument(
        "--api-secret",
        default=None,
        help="Binance API secret (or set BINANCE_API_SECRET env var / .env file)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # --- place sub-command ---
    place_parser = subparsers.add_parser("place", help="Place a futures order")
    place_parser.add_argument(
        "--symbol", required=True, help="Trading pair symbol, e.g. BTCUSDT"
    )
    place_parser.add_argument(
        "--side",
        required=True,
        type=str.upper,
        choices=["BUY", "SELL"],
        help="Order side: BUY or SELL (case-insensitive)",
    )
    place_parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        type=str.upper,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        help="Order type: MARKET, LIMIT, or STOP_MARKET (case-insensitive)",
    )
    place_parser.add_argument(
        "--quantity", required=True, type=float, help="Order quantity in base asset"
    )
    place_parser.add_argument(
        "--price",
        type=float,
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    place_parser.add_argument(
        "--stop-price",
        type=float,
        default=None,
        dest="stop_price",
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    place_parser.add_argument(
        "--reduce-only",
        action="store_true",
        default=False,
        help="If set, order only reduces an existing position",
    )

    # --- account sub-command ---
    subparsers.add_parser("account", help="Display account balance summary")

    # --- ping sub-command ---
    subparsers.add_parser("ping", help="Check connectivity to Binance Testnet")

    return parser


# ---------------------------------------------------------------------------
# Command handlers
# ---------------------------------------------------------------------------

def cmd_place(client: BinanceClient, args: argparse.Namespace) -> None:
    """Validate inputs then place the order."""
    logger = logging.getLogger("trading_bot.cli")

    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)
        stop_price = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        logger.error("Validation error: %s", exc)
        print(f"\n  ✗ Input Error: {exc}\n")
        sys.exit(1)

    try:
        place_order(
            client=client,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            reduce_only=args.reduce_only,
        )
    except (BinanceAPIError, BinanceNetworkError):
        sys.exit(1)
    except ValueError as exc:
        print(f"\n  ✗ Parameter Error: {exc}\n")
        sys.exit(1)


def cmd_account(client: BinanceClient) -> None:
    """Fetch and display account balances."""
    logger = logging.getLogger("trading_bot.cli")
    try:
        info = client.get_account_info()
    except (BinanceAPIError, BinanceNetworkError) as exc:
        logger.error("Failed to fetch account info: %s", exc)
        print(f"\n  ✗ Error: {exc}\n")
        sys.exit(1)

    print("\n" + "=" * 55)
    print("          ACCOUNT SUMMARY")
    print("=" * 55)
    print(f"  Total Wallet Balance  : {info.get('totalWalletBalance', 'N/A')} USDT")
    print(f"  Available Balance     : {info.get('availableBalance', 'N/A')} USDT")
    print(f"  Total Unrealised PnL  : {info.get('totalUnrealizedProfit', 'N/A')} USDT")
    print(f"  Total Margin Balance  : {info.get('totalMarginBalance', 'N/A')} USDT")
    print("=" * 55)

    assets = [a for a in info.get("assets", []) if float(a.get("walletBalance", 0)) > 0]
    if assets:
        print("\n  Non-zero asset balances:")
        for asset in assets:
            print(f"    {asset['asset']}: {asset['walletBalance']}")
    print()


def cmd_ping(client: BinanceClient) -> None:
    """Test connectivity and print server time."""
    try:
        server_time = client.get_server_time()
        print(f"\n  ✓ Connected to Binance Testnet — Server time: {server_time} ms\n")
    except (BinanceAPIError, BinanceNetworkError) as exc:
        print(f"\n  ✗ Connection failed: {exc}\n")
        sys.exit(1)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # Setup logging before anything else
    setup_logging(level=args.log_level)
    logger = logging.getLogger("trading_bot.cli")
    logger.debug("CLI args: %s", args)

    # Resolve credentials: CLI args > env vars > .env file
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print(
            "\n  ✗ API credentials missing.\n"
            "  Provide via --api-key / --api-secret flags,\n"
            "  or set BINANCE_API_KEY / BINANCE_API_SECRET environment variables,\n"
            "  or create a .env file in the project root.\n"
        )
        sys.exit(1)

    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
    except ValueError as exc:
        print(f"\n  ✗ Client initialisation error: {exc}\n")
        sys.exit(1)

    if args.command == "place":
        cmd_place(client, args)
    elif args.command == "account":
        cmd_account(client)
    elif args.command == "ping":
        cmd_ping(client)
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
