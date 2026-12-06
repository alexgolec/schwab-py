import os

import httpx2

from schwab.auth import easy_client

c = easy_client(
        api_key=os.environ.get('SCHWAB_API_KEY', 'YOUR_API_KEY'),
        app_secret=os.environ.get('SCHWAB_APP_SECRET', 'YOUR_APP_SECRET'),
        callback_url=os.environ.get('SCHWAB_CALLBACK_URL',
                                    'https://127.0.0.1:8182'),
        token_path=os.environ.get('SCHWAB_TOKEN_PATH', '/tmp/token.json'))

# docs-sample-start
r = c.get_instruments(
        'GOOG', projection=c.Instrument.Projection.FUNDAMENTAL)
assert r.status_code == httpx2.codes.OK, r.raise_for_status()
print(r.json()['instruments'][0]['exchange'])  # Outputs NASDAQ
# docs-sample-end
