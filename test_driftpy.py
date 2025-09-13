#!/usr/bin/env python3
"""
Simple test script to verify DriftPy installation and basic imports.
"""

def test_imports():
    """Test that all required DriftPy modules can be imported."""
    try:
        # Core DriftPy imports
        from driftpy.drift_client import DriftClient
        from driftpy.drift_user import DriftUser
        from driftpy.constants.numeric_constants import BASE_PRECISION, AMM_RESERVE_PRECISION
        
        # Dependencies
        from anchorpy import Provider, Wallet
        from solana.rpc.async_api import AsyncClient
        
        print("✅ All imports successful!")
        print(f"BASE_PRECISION: {BASE_PRECISION}")
        print(f"AMM_RESERVE_PRECISION: {AMM_RESERVE_PRECISION}")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False


def show_example_usage():
    """Show example usage from the documentation."""
    print("\n📖 Example usage (from documentation):")
    example_code = '''
from solana.keypair import Keypair
from driftpy.drift_client import DriftClient
from driftpy.drift_user import DriftUser
from driftpy.constants.numeric_constants import BASE_PRECISION, AMM_RESERVE_PRECISION

from anchorpy import Provider, Wallet
from solana.rpc.async_api import AsyncClient

# Load keypair from file
KEYPATH = '../your-keypair-secret.json'
with open(KEYPATH, 'r') as f:
    secret = json.load(f)
kp = Keypair.from_secret_key(bytes(secret))

# Create clearing house for mainnet
ENV = 'mainnet'
config = configs[ENV]
wallet = Wallet(kp)
connection = AsyncClient(config.default_http)
provider = Provider(connection, wallet)

drift_client = DriftClient.from_config(config, provider)
drift_user = DriftUser(drift_client)

# Open a 10 SOL long position
sig = await drift_client.open_position(
    PositionDirection.LONG(), # long
    int(10 * BASE_PRECISION), # 10 in base precision
    0, # sol market index
)
'''
    print(example_code)


if __name__ == "__main__":
    print("🧪 Testing DriftPy installation...")
    
    if test_imports():
        show_example_usage()
        print("\n✅ DriftPy is successfully installed and ready to use!")
        print("📝 Note: You may see version compatibility warnings, but the library should work correctly.")
    else:
        print("\n❌ DriftPy installation has issues. Please check the error messages above.")