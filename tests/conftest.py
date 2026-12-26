import pathlib, sys
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

@pytest.fixture(autouse=True)
def no_live_news(monkeypatch):
    """Tests never call the news feed."""
    from falcon import news
    monkeypatch.setattr(news, 'lines', lambda *a, **k: [])

@pytest.fixture(autouse=True)
def no_live_gold(monkeypatch):
    """Tests never start Composio."""
    from falcon import gold
    monkeypatch.setattr(gold, 'ask', lambda: None)
