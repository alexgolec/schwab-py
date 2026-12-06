import asyncio
import json
import os

from schwab.auth import easy_client
from schwab.streaming import StreamClient

# Assumes you've already created a token. See the authentication page for
# more information.
client = easy_client(
        api_key=os.environ.get('SCHWAB_API_KEY', 'YOUR_API_KEY'),
        app_secret=os.environ.get('SCHWAB_APP_SECRET', 'YOUR_APP_SECRET'),
        callback_url=os.environ.get('SCHWAB_CALLBACK_URL',
                            'https://127.0.0.1:8182'),
        token_path=os.environ.get('SCHWAB_TOKEN_PATH', '/tmp/token.json'))
stream_client = StreamClient(client,
                             account_id=1234567890,
                             response_timeout=30)


async def read_stream():
    await stream_client.login()

    def print_message(message):
        print(json.dumps(message, indent=4))

    # Always add handlers before subscribing because many streams start
    # sending data immediately after success, and messages with no
    # handlers are dropped.
    stream_client.add_nasdaq_book_handler(print_message)
    await stream_client.nasdaq_book_subs(['GOOG'])

    while True:
        await stream_client.handle_message()


asyncio.run(read_stream())
