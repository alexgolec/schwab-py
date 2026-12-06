import asyncio
import os

import httpx2

from schwab.auth import easy_client


async def main():
    c = easy_client(
            api_key=os.environ.get('SCHWAB_API_KEY', 'YOUR_API_KEY'),
            app_secret=os.environ.get('SCHWAB_APP_SECRET',
                                      'YOUR_APP_SECRET'),
            callback_url=os.environ.get('SCHWAB_CALLBACK_URL',
                            'https://127.0.0.1:8182'),
            token_path=os.environ.get('SCHWAB_TOKEN_PATH',
                                      '/tmp/token.json'),
            asyncio=True)

    resp = await c.get_price_history_every_day('AAPL')
    assert resp.status_code == httpx2.codes.OK
    history = resp.json()
    print('Fetched', len(history['candles']), 'daily candles for AAPL')


if __name__ == '__main__':
    asyncio.run(main())
