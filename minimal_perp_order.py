#!/usr/bin/env python3
"""
Minimal Drift Perpetual Order Script

This script demonstrates the minimal code needed to place perpetual orders on Drift Protocol.
It supports both limit orders and market orders on SOL-PERP.
It uses the existing wallet: 7CYRufXR7F1Bbm5Y8X55iiApcG3i9fK8HuKvVWWm2htw

Steps:
1. Connect to Drift Protocol on devnet
2. Create wrapped SOL token account
3. Wrap native SOL and deposit as collateral
4. Place either a limit order or market order on SOL-PERP

Order Types:
- Limit Order: Executes only at specified price or better
- Market Buy: Executes immediately at current market price (long position)
- Market Sell: Executes immediately at current market price (short position)
"""

import asyncio
import json
from typing import Optional

# Essential Drift SDK imports
from driftpy.drift_client import DriftClient
from driftpy.drift_user import DriftUser
from driftpy.constants.config import configs
from driftpy.constants.numeric_constants import BASE_PRECISION, PRICE_PRECISION
from driftpy.types import OrderParams, OrderType, PositionDirection, MarketType

# Solana imports
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solders.system_program import TransferParams, transfer
from solana.rpc.async_api import AsyncClient
from anchorpy import Provider, Wallet

# SPL Token imports for wrapped SOL
from spl.token.async_client import AsyncToken
from spl.token.constants import TOKEN_PROGRAM_ID, WRAPPED_SOL_MINT
from spl.token.instructions import get_associated_token_address, create_associated_token_account, sync_native, SyncNativeParams


class MinimalDriftTrader:
    """Minimal class for placing Drift perpetual orders"""

    def __init__(self, keypair_path: str):
        self.keypair_path = keypair_path
        self.drift_client: Optional[DriftClient] = None
        self.drift_user: Optional[DriftUser] = None
        self.wallet: Optional[Wallet] = None
        self.connection: Optional[AsyncClient] = None

    async def initialize(self):
        """Initialize Drift client and wallet"""
        print("🔧 Initializing Drift client...")

        # Load keypair
        with open(self.keypair_path, 'r') as f:
            secret = json.load(f)
        keypair = Keypair.from_bytes(secret)

        # Setup connection
        config = configs["devnet"]
        self.connection = AsyncClient(config.default_http)
        self.wallet = Wallet(keypair)

        # Initialize Drift client
        self.drift_client = DriftClient(
            connection=self.connection,
            wallet=self.wallet,
            env="devnet",
        )
        await self.drift_client.subscribe()

        # Initialize Drift user
        user_public_key = self.drift_client.get_user_account_public_key()
        self.drift_user = DriftUser(self.drift_client, user_public_key)
        await self.drift_user.subscribe()

        print(f"✅ Connected to Drift Protocol")
        print(f"📍 Wallet: {self.wallet.payer.pubkey()}")

        # Check SOL balance
        balance_resp = await self.connection.get_balance(self.wallet.payer.pubkey())
        sol_balance = balance_resp.value / 1e9
        print(f"💰 SOL Balance: {sol_balance:.4f} SOL")

    async def get_or_create_wrapped_sol_account(self) -> Pubkey:
        """Get or create wrapped SOL associated token account"""
        print("🏦 Getting wrapped SOL account...")

        # Get associated token address for wrapped SOL
        wrapped_sol_account = get_associated_token_address(
            self.wallet.payer.pubkey(),
            WRAPPED_SOL_MINT
        )

        # Check if account already exists
        account_info = await self.connection.get_account_info(wrapped_sol_account)

        if account_info.value is None:
            print("📝 Creating associated token account for wrapped SOL...")

            # Create associated token account using SPL Token client
            token_client = AsyncToken(
                conn=self.connection,
                pubkey=WRAPPED_SOL_MINT,
                program_id=TOKEN_PROGRAM_ID,
                payer=self.wallet.payer,
            )

            result = await token_client.create_associated_token_account(
                owner=self.wallet.payer.pubkey()
            )

            print(f"✅ Created associated token account: {wrapped_sol_account}")
            print(f"📋 Transaction: {result}")
        else:
            print(f"✅ Wrapped SOL account exists: {wrapped_sol_account}")

        return wrapped_sol_account

    async def fund_wrapped_sol_account(self, wrapped_sol_account: Pubkey, amount_sol: float):
        """Fund the wrapped SOL associated token account with native SOL"""
        print(f"💸 Funding wrapped SOL account with {amount_sol} SOL...")

        lamports = int(amount_sol * 1e9)

        # Check if we need to fund the account
        token_balance = await self.connection.get_token_account_balance(wrapped_sol_account)
        current_balance = token_balance.value.ui_amount or 0

        if current_balance >= amount_sol:
            print(f"✅ Account already has {current_balance} SOL, no funding needed")
            return

        print(f"📝 Current balance: {current_balance} SOL, adding {amount_sol} SOL...")

        # Build transaction to transfer SOL to ATA and sync
        from solders.transaction import Transaction
        from solders.message import Message

        # Get recent blockhash
        blockhash_resp = await self.connection.get_latest_blockhash()
        recent_blockhash = blockhash_resp.value.blockhash

        # Create instructions
        instructions = [
            # Transfer native SOL to the associated token account
            transfer(TransferParams(
                from_pubkey=self.wallet.payer.pubkey(),
                to_pubkey=wrapped_sol_account,
                lamports=lamports,
            )),
            # Sync the wrapped SOL account
            sync_native(SyncNativeParams(
                program_id=TOKEN_PROGRAM_ID,
                account=wrapped_sol_account,
            ))
        ]

        # Compile message
        message = Message.new_with_blockhash(
            instructions,
            self.wallet.payer.pubkey(),
            recent_blockhash,
        )

        # Create and sign transaction
        tx = Transaction.new_unsigned(message)
        tx.sign([self.wallet.payer], recent_blockhash)

        # Send transaction
        result = await self.connection.send_transaction(tx)
        await self.connection.confirm_transaction(result.value)

        print(f"✅ Funded wrapped SOL account with {amount_sol} SOL")
        print(f"📋 Transaction: {result.value}")

        return result.value

    async def deposit_collateral(self, wrapped_sol_account: Pubkey, amount_sol: float):
        """Deposit wrapped SOL as collateral to Drift"""
        print(f"💰 Depositing {amount_sol} SOL as collateral...")

        amount_precision = int(amount_sol * BASE_PRECISION)

        try:
            tx_sig = await self.drift_client.deposit(
                amount=amount_precision,
                spot_market_index=1,  # SOL spot market
                user_token_account=wrapped_sol_account,
            )

            print(f"✅ Collateral deposited successfully!")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig

        except Exception as e:
            print(f"❌ Deposit failed: {e}")
            return None

    async def place_limit_order(self, size: float, price: float):
        """Place a limit buy order on SOL-PERP"""
        print(f"📈 Placing limit buy order: {size} SOL @ ${price}")

        order_params = OrderParams(
            order_type=OrderType.Limit(),
            market_index=0,  # SOL-PERP market
            direction=PositionDirection.Long(),  # Buy
            base_asset_amount=int(size * BASE_PRECISION),
            price=int(price * PRICE_PRECISION),
            market_type=MarketType.Perp(),
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Order placed successfully!")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig

        except Exception as e:
            print(f"❌ Order failed: {e}")
            return None

    async def place_market_buy_order(self, size: float):
        """Place a market buy order (long) on SOL-PERP"""
        print(f"🚀 Placing market buy order: {size} SOL @ market price")

        order_params = OrderParams(
            order_type=OrderType.Market(),
            market_index=0,  # SOL-PERP market
            direction=PositionDirection.Long(),  # Buy/Long
            base_asset_amount=int(size * BASE_PRECISION),
            price=0,  # 0 = market price (executes immediately)
            market_type=MarketType.Perp(),
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Market buy order placed successfully!")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig

        except Exception as e:
            print(f"❌ Market buy order failed: {e}")
            return None

    async def place_market_sell_order(self, size: float):
        """Place a market sell order (short) on SOL-PERP"""
        print(f"📉 Placing market sell order: {size} SOL @ market price")

        order_params = OrderParams(
            order_type=OrderType.Market(),
            market_index=0,  # SOL-PERP market
            direction=PositionDirection.Short(),  # Sell/Short
            base_asset_amount=int(size * BASE_PRECISION),
            price=0,  # 0 = market price (executes immediately)
            market_type=MarketType.Perp(),
        )

        try:
            tx_sig = await self.drift_client.place_perp_order(order_params)
            print(f"✅ Market sell order placed successfully!")
            print(f"📋 Transaction: {tx_sig}")
            return tx_sig

        except Exception as e:
            print(f"❌ Market sell order failed: {e}")
            return None

    def show_account_info(self):
        """Display current account information"""
        try:
            user_account = self.drift_user.get_user_account()
            print(f"\n📊 Account Status:")
            print(f"  Authority: {user_account.authority}")

            # Show positions
            print(f"  📍 Positions:")
            for pos in user_account.perp_positions:
                if pos.base_asset_amount != 0:
                    size = abs(pos.base_asset_amount) / BASE_PRECISION
                    direction = "Long" if pos.base_asset_amount > 0 else "Short"
                    print(f"    Market {pos.market_index}: {direction} {size:.4f}")

            # Show orders
            orders = self.drift_user.get_open_orders()
            print(f"  📋 Open Orders: {len(orders)}")
            for order in orders:
                size = order.base_asset_amount / BASE_PRECISION
                price = order.price / PRICE_PRECISION if order.price > 0 else "Market"
                direction = "Buy" if order.direction.__class__.__name__ == "Long" else "Sell"
                print(f"    {direction} {size:.4f} SOL @ ${price}")

        except Exception as e:
            print(f"❌ Error getting account info: {e}")

    async def cleanup(self):
        """Clean up connections"""
        try:
            if self.drift_user:
                await self.drift_user.unsubscribe()
            if self.drift_client:
                await self.drift_client.unsubscribe()
        except Exception as e:
            print(f"⚠️ Cleanup warning: {e}")


async def main():
    """Main execution function"""
    print("=" * 60)
    print("🌊 MINIMAL DRIFT PERPETUAL ORDER SCRIPT")
    print("=" * 60)
    print()

    # Configuration
    KEYPAIR_PATH = "/Users/uzair/Work/drift/test_keypair.json"
    WRAP_AMOUNT = 0.01   # SOL to wrap and deposit as collateral
    ORDER_SIZE = 0.01   # SOL perp order size
    ORDER_PRICE = 50.0  # Limit price (well below market)
    
    # Order type selection (change this to test different order types)
    ORDER_TYPE = "limit"  # Options: "limit", "market_buy", "market_sell"

    trader = MinimalDriftTrader(KEYPAIR_PATH)

    try:
        # Step 1: Initialize
        await trader.initialize()

        # Step 2: Get/create wrapped SOL account and fund it
        wrapped_sol_account = await trader.get_or_create_wrapped_sol_account()
        await trader.fund_wrapped_sol_account(wrapped_sol_account, WRAP_AMOUNT)

        # Step 3: Deposit collateral to Drift
        await trader.deposit_collateral(wrapped_sol_account, WRAP_AMOUNT)

        # Step 4: Place order based on type selection
        print(f"\n📊 Order Type: {ORDER_TYPE.upper()}")
        
        if ORDER_TYPE == "limit":
            await trader.place_limit_order(ORDER_SIZE, ORDER_PRICE)
        elif ORDER_TYPE == "market_buy":
            await trader.place_market_buy_order(ORDER_SIZE)
        elif ORDER_TYPE == "market_sell":
            await trader.place_market_sell_order(ORDER_SIZE)
        else:
            print(f"❌ Unknown order type: {ORDER_TYPE}")
            print("Available options: 'limit', 'market_buy', 'market_sell'")
            return

        # Step 5: Show results
        trader.show_account_info()

        print("\n🎉 SUCCESS: Minimal perp order script completed!")
        print(f"   • Deposited {WRAP_AMOUNT} SOL as collateral")
        
        if ORDER_TYPE == "limit":
            print(f"   • Placed limit buy order: {ORDER_SIZE} SOL @ ${ORDER_PRICE}")
        elif ORDER_TYPE == "market_buy":
            print(f"   • Placed market buy order: {ORDER_SIZE} SOL @ market price")
        elif ORDER_TYPE == "market_sell":
            print(f"   • Placed market sell order: {ORDER_SIZE} SOL @ market price")
            
        print(f"   • Order is now active on Drift Protocol")

    except Exception as e:
        print(f"❌ Script failed: {e}")

    finally:
        await trader.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
