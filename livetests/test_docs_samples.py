'''Executes the documentation samples in docs/samples/ as subprocesses,
exactly as a copy-pasting user would run them. The samples are the
single source of truth for the code blocks in the documentation (which
includes them via literalinclude), so a breaking API change or a docs
sample regression fails here rather than in a user's terminal.'''

import os
import subprocess
import sys

import pytest

_SAMPLES_DIR = os.path.abspath(os.path.join(
        os.path.dirname(__file__), os.pardir, 'docs', 'samples'))

# Samples that exercise the live API. They read credentials and the
# token path from the environment; the test supplies the values from
# the suite's login.
_LIVE_SAMPLES = [
    'sync_quickstart.py',
    'asyncio_quickstart.py',
    'account_hash_order.py',
    'order_template_customize.py',
    'instruments_lookup.py',
]

# Samples that are pure client-side Python. They need no credentials
# but run here alongside the live ones.
_OFFLINE_SAMPLES = [
    'order_compose.py',
    'option_symbol.py',
]


def _sample_path(sample):
    return os.path.join(_SAMPLES_DIR, sample)


def _run(sample, env, timeout):
    return subprocess.run(
            [sys.executable, _sample_path(sample)],
            capture_output=True, env=env, timeout=timeout)


def _live_env(schwab_credentials, token_path):
    env = dict(os.environ)
    env['SCHWAB_API_KEY'] = schwab_credentials['api_key']
    env['SCHWAB_APP_SECRET'] = schwab_credentials['app_secret']
    env['SCHWAB_CALLBACK_URL'] = schwab_credentials['callback_url']
    env['SCHWAB_TOKEN_PATH'] = token_path
    return env


@pytest.mark.parametrize('sample', _LIVE_SAMPLES)
def test_docs_sample_live(live_login, schwab_credentials, sample):
    '''The sample runs to completion against the live API with a zero
    exit code. Since each sample asserts on its own responses, a clean
    exit means the documented behavior is accurate.'''
    env = _live_env(schwab_credentials, live_login['token_path'])
    proc = _run(sample, env, timeout=120)
    assert proc.returncode == 0, (
            f'{sample} exited with {proc.returncode}:\n'
            + proc.stderr.decode())


@pytest.mark.parametrize('sample', _OFFLINE_SAMPLES)
def test_docs_sample_offline(sample):
    '''Pure client-side samples run to completion with no credentials.'''
    proc = _run(sample, dict(os.environ), timeout=30)
    assert proc.returncode == 0, (
            f'{sample} exited with {proc.returncode}:\n'
            + proc.stderr.decode())


def test_docs_sample_streaming(live_login, schwab_credentials):
    '''The streaming sample enters its message loop and stays there.
    It runs forever by design, so the test bounds it with a timeout:
    surviving until the kill is success, exiting early is failure —
    either way stderr must be free of tracebacks. Streamed data itself
    is market-dependent and enshrined elsewhere.'''
    env = _live_env(schwab_credentials, live_login['token_path'])
    try:
        proc = _run('streaming_book.py', env, timeout=20)
    except subprocess.TimeoutExpired as e:
        stderr = (e.stderr or b'').decode()
        assert 'Traceback' not in stderr, stderr
        return
    pytest.fail(
            'streaming sample exited before the timeout:\n'
            + proc.stderr.decode())
