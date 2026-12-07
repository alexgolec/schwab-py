import datetime

import conftest
import pytest

import schwab


_Fields = schwab.client.Client.Quote.Fields


_EPOCH_2020_MS = int(datetime.datetime(
    2020, 1, 1, tzinfo=datetime.timezone.utc).timestamp() * 1000)


def _sections(entry):
    return {k for k, v in entry.items() if isinstance(v, dict)}


def _now_ms():
    return int(datetime.datetime.now(
        datetime.timezone.utc).timestamp() * 1000)


def _check_time(ts):
    assert isinstance(ts, int)
    assert ts == 0 or _EPOCH_2020_MS <= ts <= _now_ms()


def _check_price(price, positive=False):
    assert isinstance(price, (int, float))
    if positive:
        assert price > 0
    else:
        assert price >= 0


def _check_size(size):
    assert isinstance(size, int)
    assert size >= 0


################################################################################
# Shared protocol contract

def test_batch_partial_success(live_client):
    resp = live_client.get_quotes(['AAPL', 'NOT_A_SYMBOL'])

    assert resp.status_code == 200
    quotes = resp.json()
    assert 'AAPL' in quotes
    assert 'NOT_A_SYMBOL' in quotes['errors']['invalidSymbols']


def test_unsupported_symbol_types(live_client):
    # Bond CUSIP, preferred stock, crypto: rejected per-symbol
    symbols = ['912810TM6', 'BAC.PR.B', 'BTC/USD']
    resp = live_client.get_quotes(symbols)

    assert resp.status_code == 200
    quotes = resp.json()
    for symbol in symbols:
        assert symbol not in quotes or quotes[symbol] is None
        assert symbol in quotes['errors']['invalidSymbols']


def test_get_quote_slash_symbol_wrong_instrument(live_client):
    # The symbol is embedded in the URL path, so '/ES' loses its
    # leading slash and resolves to ticker 'ES' — Eversource Energy,
    # an unrelated EQUITY. Enshrines the docstring warning: use
    # get_quotes for any symbol containing '/'.
    resp = live_client.get_quote('/ES')

    assert resp.status_code == 200
    entry = resp.json()['ES']
    assert entry['assetMainType'] == 'EQUITY'


################################################################################
# Equity


def _check_equity_quote_entry(symbol, entry):
    assert entry['symbol'] == symbol
    assert entry['assetMainType'] == 'EQUITY'

    quote = entry['quote']

    for price_key in ('bidPrice', 'askPrice', 'mark',
                      'highPrice', 'lowPrice'):
        _check_price(quote[price_key])

    for price_key in ('lastPrice', 'closePrice'):
        _check_price(quote[price_key], positive=True)

    for time_key in ('bidTime', 'askTime', 'quoteTime', 'tradeTime'):
        _check_time(quote[time_key])

    for size_key in ('bidSize', 'askSize', 'lastSize', 'totalVolume'):
        _check_size(quote[size_key])

    assert quote['lowPrice'] <= quote['highPrice']
    assert quote['52WeekLow'] <= quote['52WeekHigh']


def _check_equity_reference(entry):
    reference = entry['reference']
    cusip = reference['cusip']
    assert isinstance(cusip, str)
    assert len(cusip) == 9
    assert cusip.isalnum()
    assert reference['exchange']
    assert reference['exchangeName']


def test_get_equity_quote(live_client):
    resp = live_client.get_quote('AAPL')

    assert resp.status_code == 200
    quotes = resp.json()
    assert 'AAPL' in quotes
    _check_equity_quote_entry('AAPL', quotes['AAPL'])
    _check_equity_reference(quotes['AAPL'])


def test_get_equity_quotes_multiple_symbols(live_client):
    resp = live_client.get_quotes(['AAPL', 'MSFT'])

    assert resp.status_code == 200
    quotes = resp.json()
    for symbol in ('AAPL', 'MSFT'):
        assert symbol in quotes
        _check_equity_quote_entry(symbol, quotes[symbol])


def test_get_equity_quotes_string_input(live_client):
    resp = live_client.get_quotes('AAPL')

    assert resp.status_code == 200
    quotes = resp.json()
    assert 'AAPL' in quotes
    _check_equity_quote_entry('AAPL', quotes['AAPL'])


def test_get_equity_quote_fields_filter(live_client):
    resp = live_client.get_quote(
            'AAPL', fields=[schwab.client.Client.Quote.Fields.QUOTE])

    assert resp.status_code == 200
    entry = resp.json()['AAPL']
    assert 'quote' in entry
    assert 'fundamental' not in entry
    assert 'extended' not in entry


def test_get_equity_quotes_fields_fundamental(live_client):
    resp = live_client.get_quotes(
            ['AAPL'],
            fields=[schwab.client.Client.Quote.Fields.FUNDAMENTAL])

    assert resp.status_code == 200
    entry = resp.json()['AAPL']
    assert 'fundamental' in entry
    assert 'quote' not in entry
    assert 'reference' not in entry

    fundamental = entry['fundamental']
    assert isinstance(fundamental['peRatio'], (int, float))
    assert isinstance(fundamental['divYield'], (int, float))


def test_get_equity_quotes_fields_extended(live_client):
    resp = live_client.get_quotes(
            ['AAPL'],
            fields=[schwab.client.Client.Quote.Fields.EXTENDED])

    assert resp.status_code == 200
    entry = resp.json()['AAPL']
    assert 'extended' in entry
    assert 'quote' not in entry
    assert 'reference' not in entry

    extended = entry['extended']
    for price_key in ('bidPrice', 'askPrice', 'lastPrice', 'mark'):
        _check_price(extended[price_key])
    for time_key in ('quoteTime', 'tradeTime'):
        _check_time(extended[time_key])
    for size_key in ('bidSize', 'askSize', 'lastSize', 'totalVolume'):
        _check_size(extended[size_key])


def test_get_equity_quote_regular_section(live_client):
    resp = live_client.get_quote('AAPL')

    assert resp.status_code == 200
    regular = resp.json()['AAPL']['regular']
    _check_price(regular['regularMarketLastPrice'], positive=True)
    assert isinstance(
            regular['regularMarketNetChange'], (int, float))
    assert isinstance(regular['regularMarketPercentChange'], (int, float))
    _check_size(regular['regularMarketLastSize'])
    _check_time(regular['regularMarketTradeTime'])


def test_get_equity_quotes_fields_and_indicative(live_client):
    resp = live_client.get_quotes(
            ['AAPL'],
            fields=[schwab.client.Client.Quote.Fields.QUOTE],
            indicative=True)

    assert resp.status_code == 200
    entry = resp.json()['AAPL']
    assert 'quote' in entry


def test_get_equity_quote_invalid_symbol(live_client):
    resp = live_client.get_quote('NOT_A_SYMBOL')

    assert resp.status_code == 404



@pytest.mark.parametrize('field,expected', [
    (_Fields.QUOTE, set(['quote'])),
    (_Fields.FUNDAMENTAL, set(['fundamental'])),
    (_Fields.EXTENDED, set(['extended'])),
    (_Fields.REFERENCE, set(['reference'])),
    (_Fields.REGULAR, set(['regular'])),
    (_Fields.ALL, set(['extended', 'fundamental', 'quote', 'reference', 'regular']))
])
def test_equity_fields_matrix(live_client, field, expected):
    resp = live_client.get_quotes(['AAPL'], fields=[field])
    assert resp.status_code == 200
    entry = resp.json()['AAPL']
    assert _sections(entry) == expected


################################################################################
# Index

def test_index_quote_format(live_client):
    resp = live_client.get_quotes(['$SPX', '$VIX', '$DJI'])

    assert resp.status_code == 200
    quotes = resp.json()
    for symbol in ('$SPX', '$VIX', '$DJI'):
        entry = quotes[symbol]
        assert entry['assetMainType'] == 'INDEX'

        # Indices have no book and no extended/regular sections
        assert 'extended' not in entry
        assert 'regular' not in entry

        quote = entry['quote']
        assert 'bidPrice' not in quote
        assert 'askPrice' not in quote
        _check_price(quote['lastPrice'], positive=True)
        _check_price(quote['closePrice'], positive=True)
        _check_time(quote['tradeTime'])


def test_index_via_get_quote(live_client):
    # '$' survives URL-path encoding, unlike '/'
    resp = live_client.get_quote('$SPX')

    assert resp.status_code == 200
    entry = resp.json()['$SPX']
    assert entry['assetMainType'] == 'INDEX'



@pytest.mark.parametrize('field,expected', [
    (_Fields.QUOTE, set(['quote'])),
    (_Fields.FUNDAMENTAL, set(['fundamental'])),
    (_Fields.EXTENDED, set()),
    (_Fields.REFERENCE, set(['reference'])),
    (_Fields.REGULAR, set()),
    (_Fields.ALL, set(['fundamental', 'quote', 'reference']))
])
def test_index_fields_matrix(live_client, field, expected):
    resp = live_client.get_quotes(['$SPX'], fields=[field])
    assert resp.status_code == 200
    entry = resp.json()['$SPX']
    assert _sections(entry) == expected


################################################################################
# Futures

def test_futures_root_auto_resolution(live_client):
    resp = live_client.get_quotes(['/ES'])

    assert resp.status_code == 200
    quotes = resp.json()
    assert len(quotes) == 1

    # The root resolves to the active contract, e.g. '/ESZ26': month
    # code + two-digit year suffix on the requested root.
    resolved = next(iter(quotes.keys()))
    assert resolved != '/ES'
    assert resolved.startswith('/ES')
    import re
    assert re.fullmatch(r'/ES[A-Z]\d{2}', resolved)
    assert quotes[resolved]['assetMainType'] == 'FUTURE'


def test_futures_quote_format(live_client):
    resp = live_client.get_quotes(['/ES'])

    assert resp.status_code == 200
    entry = next(iter(resp.json().values()))

    # Futures return only quote + reference
    assert 'extended' not in entry
    assert 'fundamental' not in entry
    assert 'regular' not in entry

    quote = entry['quote']
    _check_price(quote['mark'], positive=True)
    _check_price(quote['lastPrice'])
    _check_size(quote['openInterest'])
    assert isinstance(quote['futurePercentChange'], (int, float))
    assert isinstance(quote['quotedInSession'], bool)
    _check_time(quote['quoteTime'])
    _check_time(quote['settleTime'])



@pytest.mark.parametrize('field,expected', [
    (_Fields.QUOTE, set(['quote'])),
    (_Fields.FUNDAMENTAL, set()),
    (_Fields.EXTENDED, set()),
    (_Fields.REFERENCE, set(['reference'])),
    (_Fields.REGULAR, set()),
    (_Fields.ALL, set(['quote', 'reference']))
])
def test_futures_fields_matrix(live_client, field, expected):
    resp = live_client.get_quotes(['/ES'], fields=[field])
    assert resp.status_code == 200
    entry = next(iter(resp.json().values()))
    assert _sections(entry) == expected


################################################################################
# Forex

def _forex_quote(live_client):
    resp = live_client.get_quotes(['EUR/USD'])
    assert resp.status_code == 200
    return resp.json()['EUR/USD']


def _forex_book_is_live(entry):
    '''Schwab's FOREX market-hours product is a stub — it reports
    isOpen false with empty sessionHours for every date — so session
    state cannot come from it. The quote book itself is the ground
    truth: a live book has nonzero prices and timestamps, a closed
    book is all zeroes.'''
    quote = entry['quote']
    return quote['bidPrice'] != 0 or quote['quoteTime'] != 0


def test_forex_quote_format_market_open(live_client):
    '''While the forex book is live the EUR/USD quote is populated:
    bid/ask are positive, timestamps are real epoch-millis. Session
    state comes from the quote content itself (the FOREX
    market-hours product is an uninformative stub); skips when the
    book is closed, where test_forex_quote_format_market_closed
    applies instead.'''
    entry = _forex_quote(live_client)
    if not _forex_book_is_live(entry):
        pytest.skip('forex book is closed; the closed-book contract '
                    'is covered by '
                    'test_forex_quote_format_market_closed')

    assert entry['assetMainType'] == 'FOREX'

    assert 'extended' not in entry
    assert 'fundamental' not in entry
    assert 'regular' not in entry

    quote = entry['quote']
    _check_price(quote['bidPrice'], positive=True)
    _check_price(quote['askPrice'], positive=True)
    _check_price(quote['closePrice'], positive=True)
    _check_price(quote['tick'])
    _check_price(quote['tickAmount'])
    _check_time(quote['quoteTime'])
    assert quote['quoteTime'] != 0


def test_forex_quote_format_market_closed(live_client):
    '''On a closed book the EUR/USD quote is not omitted or errored:
    every book field is present but zeroed out, with 0 sentinels on
    timestamps. Only closePrice stays populated with the last close.
    Session state comes from the quote content itself (the FOREX
    market-hours product is an uninformative stub); skips while the
    book is live, where test_forex_quote_format_market_open applies
    instead.'''
    entry = _forex_quote(live_client)
    if _forex_book_is_live(entry):
        pytest.skip('forex book is live; the open-book contract is '
                    'covered by test_forex_quote_format_market_open')

    assert entry['assetMainType'] == 'FOREX'

    assert 'extended' not in entry
    assert 'fundamental' not in entry
    assert 'regular' not in entry

    quote = entry['quote']
    assert quote['bidPrice'] == 0.0
    assert quote['askPrice'] == 0.0
    assert quote['lastPrice'] == 0.0
    assert quote['mark'] == 0.0
    assert quote['tick'] == 0.0
    assert quote['tickAmount'] == 0.0
    assert quote['quoteTime'] == 0
    assert quote['tradeTime'] == 0
    _check_price(quote['closePrice'], positive=True)


def test_forex_requires_slash_separator(live_client):
    resp = live_client.get_quotes(['EURUSD'])

    assert resp.status_code == 200
    assert 'EURUSD' in resp.json()['errors']['invalidSymbols']



@pytest.mark.parametrize('field,expected', [
    (_Fields.QUOTE, set(['quote'])),
    (_Fields.FUNDAMENTAL, set()),
    (_Fields.EXTENDED, set()),
    (_Fields.REFERENCE, set(['reference'])),
    (_Fields.REGULAR, set()),
    (_Fields.ALL, set(['quote', 'reference']))
])
def test_forex_fields_matrix(live_client, field, expected):
    resp = live_client.get_quotes(['EUR/USD'], fields=[field])
    assert resp.status_code == 200
    entry = resp.json()['EUR/USD']
    assert _sections(entry) == expected


################################################################################
# Option


def _option_symbol(live_client):
    chain = live_client.get_option_chain('AAPL').json()
    exp_map = chain['callExpDateMap']
    first_exp = next(iter(exp_map.values()))
    return next(iter(first_exp.values()))[0]['symbol']


def test_option_quote_format(live_client):
    symbol = _option_symbol(live_client)
    resp = live_client.get_quotes([symbol])

    assert resp.status_code == 200
    entry = resp.json()[symbol]
    assert entry['assetMainType'] == 'OPTION'

    assert 'extended' not in entry
    assert 'fundamental' not in entry
    assert 'regular' in entry

    quote = entry['quote']
    # Option quotes carry greeks
    _check_price(quote['mark'])
    assert isinstance(quote['delta'], (int, float))
    # Deep-ITM deltas can exceed the theoretical [-1, 1] bound
    assert abs(quote['delta']) <= 1.5
    assert isinstance(quote['gamma'], (int, float))
    assert quote['gamma'] >= 0
    assert isinstance(quote['impliedYield'], (int, float))


def test_option_symbol_in_path(live_client):
    # OCC symbols contain spaces; whether they survive the URL path
    # determines if get_quote can quote options at all.
    symbol = _option_symbol(live_client)
    resp = live_client.get_quote(symbol)

    assert resp.status_code == 200
    entry = resp.json()[symbol]
    assert entry['assetMainType'] == 'OPTION'



@pytest.mark.parametrize('field,expected', [
    (_Fields.QUOTE, set(['quote'])),
    (_Fields.FUNDAMENTAL, set()),
    (_Fields.EXTENDED, set()),
    (_Fields.REGULAR, set(['regular'])),
    (_Fields.REFERENCE, set(['reference'])),
    (_Fields.ALL, set(['quote', 'reference', 'regular']))
])
def test_option_fields_matrix(live_client, field, expected):
    symbol = _option_symbol(live_client)
    resp = live_client.get_quotes([symbol], fields=[field])
    assert resp.status_code == 200
    entry = resp.json()[symbol]
    assert _sections(entry) == expected


################################################################################
# Mutual fund

def test_mutual_fund_quote_format(live_client):
    resp = live_client.get_quotes(['SWPPX'])

    assert resp.status_code == 200
    entry = resp.json()['SWPPX']
    assert entry['assetMainType'] == 'MUTUAL_FUND'
    assert entry['assetSubType'] == 'OEF'

    quote = entry['quote']
    # NAV-priced: no intraday book
    assert 'bidPrice' not in quote
    assert 'askPrice' not in quote
    _check_price(quote['nAV'], positive=True)
    _check_price(quote['closePrice'], positive=True)
    _check_time(quote['tradeTime'])

@pytest.mark.parametrize('field,expected', [
    (_Fields.QUOTE, set(['quote'])),
    (_Fields.FUNDAMENTAL, set(['fundamental'])),
    (_Fields.EXTENDED, set()),
    (_Fields.REFERENCE, set(['reference'])),
    (_Fields.REGULAR, set()),
    (_Fields.ALL, set(['fundamental', 'quote', 'reference']))
])
def test_mutual_fund_fields_matrix(live_client, field, expected):
    resp = live_client.get_quotes(['SWPPX'], fields=[field])
    assert resp.status_code == 200
    entry = resp.json()['SWPPX']
    assert _sections(entry) == expected



################################################################################
# 23/5 overnight session

def _overnight_quote(live_client):
    resp = live_client.get_quotes(['SPY'])
    assert resp.status_code == 200
    return resp.json()['SPY']


def test_overnight_extended_book_live(live_client):
    '''During the overnight session the extended section is the only
    live view of equity price discovery: bid/ask positive and
    two-sided, quoteTime within the last minute. Verified against
    launch-night behavior; if this fails inside the window, either
    overnight trading is not running (holiday/halt — investigate
    before assuming regression) or the data moved.'''
    if not conftest.in_overnight_window():
        pytest.skip('outside the overnight session window (9pm-4am '
                    'ET, Sun-Thu nights)')
    ext = _overnight_quote(live_client)['extended']
    _check_price(ext['bidPrice'], positive=True)
    _check_price(ext['askPrice'], positive=True)
    assert ext['bidPrice'] <= ext['askPrice']
    now_ms = _now_ms()
    assert now_ms - ext['quoteTime'] < 60_000, \
            'extended quoteTime is stale inside the overnight window'


def test_overnight_quote_sections_frozen(live_client):
    '''While the extended book is live overnight, the main quote
    section stays frozen at the 8pm ET close and the regular section
    is null/zeroed — neither reflects overnight activity.'''
    if not conftest.in_overnight_window():
        pytest.skip('outside the overnight session window (9pm-4am '
                    'ET, Sun-Thu nights)')
    entry = _overnight_quote(live_client)
    session_start_ms = conftest.overnight_session_start_ms()

    quote = entry['quote']
    for time_key in ('bidTime', 'askTime', 'quoteTime', 'tradeTime'):
        assert quote[time_key] < session_start_ms, \
                f'quote.{time_key} is inside the overnight session — ' \
                'the main book may have started tracking overnight ' \
                'trading; investigate and re-enshrine'

    regular = entry['regular']
    assert not regular.get('quoteTime'), \
            'regular section carries a timestamp overnight — ' \
            'investigate and re-enshrine'


def test_overnight_extended_volume_zero(live_client):
    '''DOCUMENTING, NOT ENDORSING: overnight volume is not accounted
    anywhere — extended.totalVolume reads 0 while trades are visibly
    executing (live tradeTime/lastSize). If this fails, Schwab
    started counting overnight volume; investigate where it is
    tallied and re-enshrine.'''
    if not conftest.in_overnight_window():
        pytest.skip('outside the overnight session window (9pm-4am '
                    'ET, Sun-Thu nights)')
    ext = _overnight_quote(live_client)['extended']
    session_start_ms = conftest.overnight_session_start_ms()
    assert ext['tradeTime'] >= session_start_ms, \
            'no overnight trade visible — cannot verify volume ' \
            'accounting (session may be inactive; investigate before ' \
            'assuming regression)'
    assert ext['totalVolume'] == 0
