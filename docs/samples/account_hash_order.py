import os

import httpx2

from schwab.auth import easy_client
from schwab.orders.equities import equity_buy_market

c = easy_client(
        api_key=os.environ.get('SCHWAB_API_KEY', 'YOUR_API_KEY'),
        app_secret=os.environ.get('SCHWAB_APP_SECRET', 'YOUR_APP_SECRET'),
        callback_url=os.environ.get('SCHWAB_CALLBACK_URL',
                            'https://127.0.0.1:8182'),
        token_path=os.environ.get('SCHWAB_TOKEN_PATH', '/tmp/token.json'))

resp = c.get_account_numbers()
assert resp.status_code == httpx2.codes.OK

# The response has the following structure. If you have multiple linked
# accounts, you'll need to inspect this object to find the hash you want:
# [
#    {
#        "accountNumber": "123456789",
#        "hashValue": "123ABCXYZ"
#    }
# ]
account_hash = resp.json()[0]['hashValue']

# Validate the order with Schwab without placing it. When you're ready
# to trade for real, use place_order instead — same arguments, but the
# order goes live.
resp = c.preview_order(account_hash, equity_buy_market('AAPL', 1))
assert resp.status_code == httpx2.codes.OK
print('Order preview accepted for account hash', account_hash)
