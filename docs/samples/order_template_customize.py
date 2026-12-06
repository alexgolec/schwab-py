import os

import httpx2

from schwab.auth import easy_client

c = easy_client(
        api_key=os.environ.get('SCHWAB_API_KEY', 'YOUR_API_KEY'),
        app_secret=os.environ.get('SCHWAB_APP_SECRET', 'YOUR_APP_SECRET'),
        callback_url=os.environ.get('SCHWAB_CALLBACK_URL',
                                    'https://127.0.0.1:8182'),
        token_path=os.environ.get('SCHWAB_TOKEN_PATH', '/tmp/token.json'))

account_hash = c.get_account_numbers().json()[0]['hashValue']

# docs-sample-start
from schwab.orders.common import Duration, Session
from schwab.orders.equities import equity_buy_limit

order = (equity_buy_limit('GOOG', 1, '1250.00')
         .set_duration(Duration.GOOD_TILL_CANCEL)
         .set_session(Session.SEAMLESS))

# Validate the order with Schwab without placing it. When you're ready
# to trade for real, use place_order instead — same arguments, but the
# order goes live.
resp = c.preview_order(account_hash, order)
assert resp.status_code == httpx2.codes.OK
# docs-sample-end

print('Order preview accepted')
