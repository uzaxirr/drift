"""
Drift SDK Perpetual Order Examples

This script demonstrates how to place different types of perpetual orders using the Drift Python SDK.
It includes examples for market orders, limit orders, and trigger orders on various perp markets.

Requirements:
- DriftPy installed (pip install driftpy)
- Solana keypair file (for signing transactions)
- SOL for transaction fees
"""

import json
import asyncio
from typing import Optional

# Core Drift SDK imports
from driftpy.drift_client import DriftClient
from driftpy.drift_user import DriftUser
from driftpy.constants.config import configs
from driftpy.constants.numeric_constants import (
    BASE_PRECISION,  # 10^9 - for base asset amounts
    PRICE_PRECISION, # 10^6 - for prices
)

# Solana imports
from solders.keypair import Keypair
from solana.rpc.async_api import AsyncClient
from anchorpy import Provider, Wallet

# Order parameter imports
from driftpy.types import (
    OrderParams,
    OrderType,
    PositionDirection,
    MarketType,
    PostOnlyParams,
    OrderTriggerCondition,
)


class DriftOrderExamples:
    """
    Examples for placing perpetual orders on Drift Protocol
    """

    def __init__(self, keypair_path: str, env: str = "devnet"):
        """
        Initialize the Drift client

        Args:
            keypair_path: Path to your Solana keypair JSON file
            env: Environment ('devnet' or 'mainnet')
        """
        self.env = env
        self.keypair_path = keypair_path
        self.drift_client: Optional[DriftClient] = None
        self.drift_user: Optional[DriftUser] = None

    async def initialize(self):
        """Initialize the Drift client and user"""
        # Load keypair from file
        with open(self.keypair_path, 'r') as f:
            secret = json.load(f)
        keypair = Keypair.from_bytes(secret)

        # Get config for the specified environment
        config = configs[self.env]

        # Setup connection and provider
        connection = AsyncClient(config.default_http)
        wallet = Wallet(keypair)
        provider = Provider(connection, wallet)

        # Initialize Drift client
        self.drift_client = DriftClient(
            connection=connection,
            wallet=wallet,
            env=self.env,
        )
        await self.drift_client.subscribe()

        # Get user account public key
        user_public_key = self.drift_client.get_user_account_public_key()
        self.drift_user = DriftUser(self.drift_client, user_public_key)
        await self.drift_user.subscribe()

        print(f"✅ Drift client initialized for {self.env}")
        print(f"📍 Wallet: {wallet.payer.pubkey()}")

    async def close(self):
        """Clean up connections"""
        try:
            if self.drift_user:
                await self.drift_user.unsubscribe()
        except Exception as e:
            print(f"⚠️ Warning during drift_user cleanup: {e}")
        
        try:
            if self.drift_client:
                await self.drift_client.unsubscribe()
        except Exception as e:
            print(f"⚠️ Warning during drift_client cleanup: {e}")

    # Helper functions for conversions
    def to_base_precision(self, amount: float) -> int:
        """Convert human-readable amount to base precision (10^9)"""
        return int(amount * BASE_PRECISION)

    def to_price_precision(self, price: float) -> int:
        """Convert human-readable price to price precision (10^6)"""
        return int(price * PRICE_PRECISION)

    def from_base_precision(self, amount: int) -> float:
        """Convert base precision amount to human-readable"""
        return amount / BASE_PRECISION

    def from_price_precision(self, price: int) -> float:
        """Convert price precision to human-readable"""
        return price / PRICE_PRECISION

    # Market Order Examples
    async def place_market_buy_order(self, market_index: int, size: float):
        """
        Place a market buy order (long position)

        Args:
            market_index: Market to trade (0=SOL, 1=BTC, 2=ETH, etc.)
            size: Size in base asset units (e.g., 1.0 for 1 SOL)
        """
        order_params = OrderParams(
            order_type=OrderType.Market(),
            market_index=market_index,
            direction=PositionDirection.Long(),  # Buy = Long
            base_asset_amount=self.to_base_precision(size),
            market_type=MarketType.Perp(),
            # Market orders typically don't need price, but you can set max acceptable price
            price=0,  # 0 = market price
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Market buy order placed! Size: {size}, Market: {market_index}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing market buy order: {e}")
            return None

    async def place_market_sell_order(self, market_index: int, size: float):
        """
        Place a market sell order (short position)

        Args:
            market_index: Market to trade (0=SOL, 1=BTC, 2=ETH, etc.)
            size: Size in base asset units (e.g., 1.0 for 1 SOL)
        """
        order_params = OrderParams(
            order_type=OrderType.Market(),
            market_index=market_index,
            direction=PositionDirection.Short(),  # Sell = Short
            base_asset_amount=self.to_base_precision(size),
            market_type=MarketType.Perp(),
            price=0,  # 0 = market price
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Market sell order placed! Size: {size}, Market: {market_index}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing market sell order: {e}")
            return None

    # Limit Order Examples
    async def place_limit_buy_order(self, market_index: int, size: float, price: float):
        """
        Place a limit buy order

        Args:
            market_index: Market to trade
            size: Size in base asset units
            price: Limit price
        """
        order_params = OrderParams(
            order_type=OrderType.Limit(),
            market_index=market_index,
            direction=PositionDirection.Long(),
            base_asset_amount=self.to_base_precision(size),
            price=self.to_price_precision(price),
            market_type=MarketType.Perp(),
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Limit buy order placed! Size: {size} @ ${price}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing limit buy order: {e}")
            return None

    async def place_limit_sell_order(self, market_index: int, size: float, price: float):
        """
        Place a limit sell order

        Args:
            market_index: Market to trade
            size: Size in base asset units
            price: Limit price
        """
        order_params = OrderParams(
            order_type=OrderType.Limit(),
            market_index=market_index,
            direction=PositionDirection.Short(),
            base_asset_amount=self.to_base_precision(size),
            price=self.to_price_precision(price),
            market_type=MarketType.Perp(),
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Limit sell order placed! Size: {size} @ ${price}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing limit sell order: {e}")
            return None

    # Post-Only Orders (Maker Orders)
    async def place_post_only_order(self, market_index: int, size: float, price: float, is_buy: bool = True):
        """
        Place a post-only order (guaranteed to be a maker order)

        Args:
            market_index: Market to trade
            size: Size in base asset units
            price: Limit price
            is_buy: True for buy, False for sell
        """
        order_params = OrderParams(
            order_type=OrderType.Limit(),
            market_index=market_index,
            direction=PositionDirection.Long() if is_buy else PositionDirection.Short(),
            base_asset_amount=self.to_base_precision(size),
            price=self.to_price_precision(price),
            market_type=MarketType.Perp(),
            post_only=PostOnlyParams.MustPostOnly(),  # Must be maker order
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            direction = "buy" if is_buy else "sell"
            print(f"✅ Post-only {direction} order placed! Size: {size} @ ${price}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing post-only order: {e}")
            return None

    # Trigger Orders (Stop Loss / Take Profit)
    async def place_stop_loss_order(self, market_index: int, size: float, trigger_price: float, is_long_position: bool):
        """
        Place a stop loss order (trigger market order)

        Args:
            market_index: Market to trade
            size: Size to close
            trigger_price: Price that triggers the order
            is_long_position: True if closing a long position (sell), False if closing short (buy)
        """
        # For stop loss:
        # - Long position: trigger BELOW current price (sell when price drops)
        # - Short position: trigger ABOVE current price (buy when price rises)
        trigger_condition = (
            OrderTriggerCondition.Below() if is_long_position
            else OrderTriggerCondition.Above()
        )

        order_params = OrderParams(
            order_type=OrderType.TriggerMarket(),
            market_index=market_index,
            direction=PositionDirection.Short() if is_long_position else PositionDirection.Long(),
            base_asset_amount=self.to_base_precision(size),
            trigger_price=self.to_price_precision(trigger_price),
            trigger_condition=trigger_condition,
            market_type=MarketType.Perp(),
            reduce_only=True,  # Only close existing position
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            position_type = "long" if is_long_position else "short"
            print(f"✅ Stop loss order placed! Closing {position_type} position of {size} when price hits ${trigger_price}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing stop loss order: {e}")
            return None

    async def place_take_profit_order(self, market_index: int, size: float, trigger_price: float, is_long_position: bool):
        """
        Place a take profit order (trigger market order)

        Args:
            market_index: Market to trade
            size: Size to close
            trigger_price: Price that triggers the order
            is_long_position: True if closing a long position (sell), False if closing short (buy)
        """
        # For take profit:
        # - Long position: trigger ABOVE current price (sell when price rises)
        # - Short position: trigger BELOW current price (buy when price drops)
        trigger_condition = (
            OrderTriggerCondition.Above() if is_long_position
            else OrderTriggerCondition.Below()
        )

        order_params = OrderParams(
            order_type=OrderType.TriggerMarket(),
            market_index=market_index,
            direction=PositionDirection.Short() if is_long_position else PositionDirection.Long(),
            base_asset_amount=self.to_base_precision(size),
            trigger_price=self.to_price_precision(trigger_price),
            trigger_condition=trigger_condition,
            market_type=MarketType.Perp(),
            reduce_only=True,  # Only close existing position
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            position_type = "long" if is_long_position else "short"
            print(f"✅ Take profit order placed! Closing {position_type} position of {size} when price hits ${trigger_price}")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig
        except Exception as e:
            print(f"❌ Error placing take profit order: {e}")
            return None

    # Collateral management
    async def check_sol_balance(self):
        """Check native SOL balance"""
        try:
            balance = await self.drift_client.connection.get_balance(self.drift_client.wallet.payer.pubkey())
            sol_balance = balance.value / 1e9  # Convert lamports to SOL
            print(f"💰 Native SOL Balance: {sol_balance:.4f} SOL")
            return sol_balance
        except Exception as e:
            print(f"❌ Error checking SOL balance: {e}")
            return 0

    async def deposit_collateral(self, amount: float, spot_market_index: int = 1):
        """
        Deposit collateral to Drift account
        
        Args:
            amount: Amount to deposit (in human-readable units)
            spot_market_index: Spot market index (1=USDC, 0=SOL, etc.)
        """
        try:
            amount_precision = self.to_base_precision(amount)
            
            print(f"🏦 Attempting to deposit {amount} collateral (market index {spot_market_index})...")
            
            # Check available balance first
            if spot_market_index == 1:  # SOL
                sol_balance = await self.check_sol_balance()
                if sol_balance < amount:
                    print(f"❌ Insufficient SOL balance. Have {sol_balance:.4f}, need {amount}")
                    return None
                    
            # Try different deposit approaches
            try:
                # Method 1: Let SDK determine token account
                tx_sig = await self.drift_client.deposit(
                    amount=amount_precision,
                    spot_market_index=spot_market_index,
                    user_token_account=None,
                )
                print(f"✅ Deposit successful! Amount: {amount}")
                print(f"📋 Transaction: {tx_sig}")
                return tx_sig
                
            except Exception as deposit_error:
                print(f"❌ Deposit failed: {deposit_error}")
                
                # Method 2: Try to initialize user first
                print("🔧 Attempting to initialize user account...")
                try:
                    init_tx = await self.drift_client.initialize_user()
                    print(f"✅ User initialized: {init_tx}")
                    
                    # Retry deposit
                    tx_sig = await self.drift_client.deposit(
                        amount=amount_precision,
                        spot_market_index=spot_market_index,
                        user_token_account=None,
                    )
                    print(f"✅ Deposit successful after init! Amount: {amount}")
                    print(f"📋 Transaction: {tx_sig}")
                    return tx_sig
                    
                except Exception as init_error:
                    print(f"❌ Initialization failed: {init_error}")
                    return None
            
        except Exception as e:
            print(f"❌ Error in deposit flow: {e}")
            return None

    def get_user_account_info(self):
        """Get detailed user account information"""
        try:
            user_account = self.drift_user.get_user_account()
            print("\n💰 Account Info:")
            print(f"  Authority: {user_account.authority}")
            print(f"  Total Collateral: {self.from_base_precision(user_account.total_collateral) if hasattr(user_account, 'total_collateral') else 'N/A'}")
            print(f"  Free Collateral: {self.from_base_precision(user_account.free_collateral) if hasattr(user_account, 'free_collateral') else 'N/A'}")
            
            # Show spot positions (collateral)
            if hasattr(user_account, 'spot_positions'):
                print(f"  Spot Positions (Collateral):")
                for i, pos in enumerate(user_account.spot_positions):
                    if hasattr(pos, 'scaled_balance') and pos.scaled_balance != 0:
                        balance = self.from_base_precision(pos.scaled_balance)
                        print(f"    Market {pos.market_index if hasattr(pos, 'market_index') else i}: {balance:.6f}")
            
        except Exception as e:
            print(f"❌ Error getting account info: {e}")

    # User information helpers
    def get_user_positions(self):
        """Get current user positions"""
        try:
            user_account = self.drift_user.get_user_account()
            positions = user_account.perp_positions
            print("\n📊 Current Positions:")
            for i, pos in enumerate(positions):
                if pos.base_asset_amount != 0:
                    size = self.from_base_precision(abs(pos.base_asset_amount))
                    direction = "Long" if pos.base_asset_amount > 0 else "Short"
                    print(f"  Market {pos.market_index}: {direction} {size:.4f}")
        except Exception as e:
            print(f"❌ Error getting positions: {e}")

    def get_user_orders(self):
        """Get current open orders"""
        try:
            orders = self.drift_user.get_open_orders()
            print(f"\n📋 Open Orders: {len(orders)}")
            for order in orders:
                size = self.from_base_precision(order.base_asset_amount)
                price = self.from_price_precision(order.price) if order.price > 0 else "Market"
                direction = "Buy" if order.direction.__class__.__name__ == "Long" else "Sell"
                order_type = order.order_type.__class__.__name__
                print(f"  {order_type} {direction} {size:.4f} @ {price} (Market {order.market_index})")
        except Exception as e:
            print(f"❌ Error getting orders: {e}")


async def main():
    """
    Example usage of the DriftOrderExamples class
    """
    # Configuration
    KEYPAIR_PATH = "/Users/uzair/Work/drift/test_keypair.json"  # Generated keypair
    ENV = "devnet"  # or "mainnet"

    # Market indexes (these are the same for devnet and mainnet)
    SOL_MARKET = 0
    BTC_MARKET = 1
    ETH_MARKET = 2

    print("🚀 Starting Drift Perp Order Examples")

    try:
        # Initialize the examples class
        examples = DriftOrderExamples(KEYPAIR_PATH, ENV)
        await examples.initialize()

        # Show current account info and positions
        examples.get_user_account_info()
        examples.get_user_positions()
        examples.get_user_orders()

        print(f"\n🚀 Attempting complete trading flow:")
        print(f"   1. Deposit collateral")
        print(f"   2. Place limit buy order")
        
        # Step 1: Try to deposit collateral (SOL first, then USDC)
        deposit_success = False
        
        # Check SOL balance first
        sol_balance = await examples.check_sol_balance()
        
        # Try SOL deposit (market index 1 - wrapped SOL)
        print(f"\n📥 Step 1a: Attempting SOL deposit...")
        deposit_result = await examples.deposit_collateral(0.1, spot_market_index=1)
        if deposit_result:
            deposit_success = True
        else:
            # Try USDC deposit (market index 0)
            print(f"\n📥 Step 1b: Attempting USDC deposit...")
            deposit_result = await examples.deposit_collateral(1.0, spot_market_index=0)
            if deposit_result:
                deposit_success = True
        
        if deposit_success:
            print(f"\n✅ Collateral deposited successfully!")
            
            # Show updated account info
            examples.get_user_account_info()
            
            # Step 2: Place a small limit buy order
            print(f"\n📈 Step 2: Placing limit buy order...")
            await examples.place_limit_buy_order(SOL_MARKET, 0.01, 50.0)  # Very small order, low price
            
            # Show final state
            examples.get_user_positions()
            examples.get_user_orders()
            
        else:
            print(f"\n❌ Could not deposit collateral. Manual examples available:")
            print(f"   Uncomment orders in main() to test individual functions")

        print(f"\n✅ Trading flow demonstration completed!")

    except FileNotFoundError:
        print(f"❌ Keypair file not found: {KEYPAIR_PATH}")
        print("Please update KEYPAIR_PATH with your actual keypair file location")
    except Exception as e:
        print(f"❌ Error: {e}")
    finally:
        # Clean up
        if 'examples' in locals():
            await examples.close()


if __name__ == "__main__":
    print("=" * 60)
    print("🌊 DRIFT PROTOCOL - PERPETUAL ORDER EXAMPLES")
    print("=" * 60)
    print()

    # Important notes
    print("⚠️  IMPORTANT NOTES:")
    print("   1. Update KEYPAIR_PATH in main() function")
    print("   2. Ensure you have SOL for transaction fees")
    print("   3. Start with small amounts on devnet")
    print("   4. Understand each order type before using")
    print()

    # Market index reference
    print("📊 MARKET INDEXES:")
    print("   0 = SOL-PERP")
    print("   1 = BTC-PERP")
    print("   2 = ETH-PERP")
    print("   (See driftpy/constants/perp_markets.py for full list)")
    print()

    asyncio.run(main())
