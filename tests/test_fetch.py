"""The stock feed survives dropped connections, and never hammers a site that refuses."""
import pytest, requests
from falcon import data

def reply(code):
    r = requests.Response(); r.status_code = code; r._content = b'ok'; return r

@pytest.fixture
def net(monkeypatch):
    """Plays back a list of replies or errors on a fake clock; returns (script, calls, sleeps)."""
    script, calls, sleeps, clock = [], [], [], [0.]
    def get(url, timeout):
        calls.append(url); x = script.pop(0)
        if isinstance(x, tuple): clock[0] += x[0]; x = x[1]
        if isinstance(x, Exception): raise x
        return reply(x)
    def sleep(s): sleeps.append(s); clock[0] += s
    monkeypatch.setattr(data.requests, 'get', get); monkeypatch.setattr(data.time, 'sleep', sleep); monkeypatch.setattr(data.time, 'monotonic', lambda: clock[0])
    return script, calls, sleeps

SSL = requests.exceptions.SSLError('dropped')

def test_recovers_from_drops_and_server_errors(net):
    net[0].extend([SSL, requests.Timeout(), 503, 200]); assert data.fetch('u').content == b'ok'; assert net[2] == [3, 10, 25]

def test_good_reply_is_not_repeated(net): net[0].append(200); data.fetch('u'); assert len(net[1]) == 1 and not net[2]

@pytest.mark.parametrize('fault,error', [(SSL, requests.exceptions.SSLError), (503, requests.HTTPError)])
def test_gives_up_after_four_and_reports_it(net, fault, error):
    net[0].extend([fault]*9)
    with pytest.raises(error): data.fetch('u')
    assert len(net[1]) == 4

@pytest.mark.parametrize('code', [403, 404, 429])
def test_refusal_is_not_repeated(net, code):
    net[0].extend([code]*9)
    with pytest.raises(requests.HTTPError): data.fetch('u')
    assert len(net[1]) == 1

@pytest.mark.parametrize('fault', [requests.Timeout(), 503])
def test_no_new_try_after_the_time_budget(net, fault):
    net[0].extend([(240, fault)]*9)
    with pytest.raises(requests.RequestException): data.fetch('u', 240)
    assert len(net[1]) == 1
