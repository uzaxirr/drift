# Drift SDK - Perpetual Orders Guide

This guide explains how to place perpetual orders using the Drift Python SDK. The Drift Protocol allows trading perpetual futures on various assets like SOL, BTC, ETH, and more.

## Quick Start

1. **Install DriftPy**: Already installed in your virtual environment
2. **Activate environment**: `source venv/bin/activate`
3. **Update keypair path** in `place_perp_order_example.py`
4. **Run examples**: `python place_perp_order_example.py`

## Core Concepts

### OrderParams Structure

Every perp order requires an `OrderParams` object with these key fields:

```python
from driftpy.types import OrderParams, OrderType, PositionDirection, MarketType

order_params = OrderParams(
    order_type=OrderType.Market(),           # Market, Limit, TriggerMarket, TriggerLimit
    market_index=0,                          # 0=SOL, 1=BTC, 2=ETH, etc.
    direction=PositionDirection.Long(),      # Long (buy) or Short (sell)
    base_asset_amount=1000000000,            # Amount in base precision (10^9)
    price=150000000,                         # Price in price precision (10^6), 0 for market orders
    market_type=MarketType.Perp(),           # Always Perp() for perpetual orders
    reduce_only=False,                       # True to only close existing positions
    post_only=PostOnlyParams.NONE(),         # Maker order preferences
)
```

### Precision Conversions

Drift uses fixed-point precision for amounts and prices:

- **BASE_PRECISION**: `10^9` (1,000,000,000) for base asset amounts
- **PRICE_PRECISION**: `10^6` (1,000,000) for prices

```python
# Convert human-readable to SDK format
amount_sdk = int(1.5 * BASE_PRECISION)      # 1.5 SOL → 1500000000
price_sdk = int(150.0 * PRICE_PRECISION)    # $150 → 150000000

# Convert SDK format to human-readable
amount_human = amount_sdk / BASE_PRECISION   # 1500000000 → 1.5 SOL
price_human = price_sdk / PRICE_PRECISION    # 150000000 → $150.0
```

## Order Types

### 1. Market Orders
Execute immediately at current market price.

```python
# Market Buy (Long)
order_params = OrderParams(
    order_type=OrderType.Market(),
    market_index=0,  # SOL-PERP
    direction=PositionDirection.Long(),
    base_asset_amount=int(1.0 * BASE_PRECISION),  # 1 SOL
    price=0,  # 0 = market price
    market_type=MarketType.Perp(),
)

tx_sig = await drift_client.place_perp_order(order_params)
```

### 2. Limit Orders
Execute only at specified price or better.

```python
# Limit Buy Order
order_params = OrderParams(
    order_type=OrderType.Limit(),
    market_index=0,  # SOL-PERP
    direction=PositionDirection.Long(),
    base_asset_amount=int(0.5 * BASE_PRECISION),  # 0.5 SOL
    price=int(100.0 * PRICE_PRECISION),           # $100 limit price
    market_type=MarketType.Perp(),
)
```

### 3. Post-Only Orders (Maker Orders)
Guaranteed to add liquidity to the order book.

```python
order_params = OrderParams(
    order_type=OrderType.Limit(),
    market_index=0,
    direction=PositionDirection.Long(),
    base_asset_amount=int(0.5 * BASE_PRECISION),
    price=int(99.0 * PRICE_PRECISION),
    market_type=MarketType.Perp(),
    post_only=PostOnlyParams.MustPostOnly(),  # Will fail if would execute immediately
)
```

### 4. Trigger Orders (Stop Loss / Take Profit)
Execute when a trigger condition is met.

```python
# Stop Loss for Long Position
order_params = OrderParams(
    order_type=OrderType.TriggerMarket(),
    market_index=0,
    direction=PositionDirection.Short(),              # Close long = sell
    base_asset_amount=int(1.0 * BASE_PRECISION),
    trigger_price=int(90.0 * PRICE_PRECISION),       # Trigger at $90
    trigger_condition=OrderTriggerCondition.Below(), # Trigger when price goes below
    market_type=MarketType.Perp(),
    reduce_only=True,  # Only close existing position
)
```

## Market Indexes

Available perpetual markets (same for devnet and mainnet):

| Index | Symbol | Asset |
|-------|--------|-------|
| 0 | SOL-PERP | Solana |
| 1 | BTC-PERP | Bitcoin |
| 2 | ETH-PERP | Ethereum |
| 3 | APT-PERP | Aptos |
| 4 | 1MBONK-PERP | Bonk |
| ... | ... | ... |

*See `driftpy/constants/perp_markets.py` for the complete list*

## Environment Setup

### Devnet (Recommended for Testing)
```python
from driftpy.constants.config import configs

config = configs["devnet"]
connection = AsyncClient(config.default_http)  # https://api.devnet.solana.com
```

### Mainnet
```python
config = configs["mainnet"]
connection = AsyncClient(config.default_http)  # Your RPC endpoint
```

## Complete Example

Here's a complete example placing a limit buy order:

```python
import json
import asyncio
from solana.keypair import Keypair
from solana.rpc.async_api import AsyncClient
from anchorpy import Provider, Wallet
from driftpy.drift_client import DriftClient
from driftpy.constants.config import configs
from driftpy.constants.numeric_constants import BASE_PRECISION, PRICE_PRECISION
from driftpy.types import OrderParams, OrderType, PositionDirection, MarketType

async def place_limit_order():
    # Load keypair
    with open("path/to/keypair.json", 'r') as f:
        secret = json.load(f)
    keypair = Keypair.from_secret_key(bytes(secret))
    
    # Setup connection
    config = configs["devnet"]
    connection = AsyncClient(config.default_http)
    provider = Provider(connection, Wallet(keypair))
    
    # Initialize Drift client
    drift_client = DriftClient.from_config(config, provider)
    await drift_client.subscribe()
    
    try:
        # Create order parameters
        order_params = OrderParams(
            order_type=OrderType.Limit(),
            market_index=0,  # SOL-PERP
            direction=PositionDirection.Long(),
            base_asset_amount=int(0.1 * BASE_PRECISION),  # 0.1 SOL
            price=int(100.0 * PRICE_PRECISION),           # $100
            market_type=MarketType.Perp(),
        )
        
        # Place the order
        tx_sig = await drift_client.place_perp_order(order_params)
        print(f"Order placed! Transaction: {tx_sig}")
        
    finally:
        await drift_client.unsubscribe()

# Run the example
asyncio.run(place_limit_order())
```

## Important Notes

### Safety First
- **Always test on devnet first**
- **Start with small amounts**
- **Double-check market indexes**
- **Verify price precision conversions**

### Order Flags
- `reduce_only=True`: Only closes existing positions, won't open new ones
- `post_only=PostOnlyParams.MustPostOnly()`: Forces maker order (adds liquidity)
- `immediate_or_cancel`: Cancel if not filled immediately (via bit_flags)

### Error Handling
Always wrap order placement in try-catch blocks:

```python
try:
    tx_sig = await drift_client.place_perp_order(order_params)
    print(f"✅ Order placed: {tx_sig}")
except Exception as e:
    print(f"❌ Order failed: {e}")
    # Handle error appropriately
```

### Position Management
- **Long positions**: `PositionDirection.Long()` (buy/bullish)
- **Short positions**: `PositionDirection.Short()` (sell/bearish)
- **Close long**: Place Short order with `reduce_only=True`
- **Close short**: Place Long order with `reduce_only=True`

## Troubleshooting

### Common Issues

1. **"Insufficient funds"**: Ensure you have enough collateral deposited
2. **"Market index not found"**: Verify the market index is correct for your environment
3. **"Price too far from oracle"**: Limit price may be too far from current market price
4. **"Post-only order would execute"**: Your post-only order would match immediately

### Getting Help
- Check the example file: `place_perp_order_example.py`
- Drift Discord: [discord.gg/drift](https://discord.gg/drift)
- Drift Documentation: [docs.drift.trade](https://docs.drift.trade)

## Next Steps

1. Run the example script to see all order types in action
2. Check your positions with `drift_user.get_user_position()`
3. Monitor open orders with `drift_user.get_open_orders()`
4. Explore more advanced features like oracle orders and auction mechanisms