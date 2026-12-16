import pytest

from tremor.config import LIVE_WS, SANDBOX_WS, Config, ConfigError


@pytest.fixture
def env(monkeypatch):
    for k in ("MIN_SCALE", "RELAY_EEW", "DASHBOARD_URL", "TREMOR_SANDBOX", "ALERT_LANG"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("DISCORD_TOKEN", "abc")
    monkeypatch.setenv("ALERT_CHANNEL_ID", "123")
    return monkeypatch


@pytest.mark.parametrize("raw,code", [("30", 30), ("3", 30), ("5-", 45), ("5弱", 45),
                                      ("震度6強", 60), ("6+", 60), ("7", 70), ("45", 45)])
def test_min_scale_accepts_codes_and_human_labels(env, raw, code):
    env.setenv("MIN_SCALE", raw)
    assert Config.from_env().min_scale == code


def test_bad_min_scale_explains_itself(env):
    env.setenv("MIN_SCALE", "8")
    with pytest.raises(ConfigError, match="shindo"):
        Config.from_env()


def test_defaults_and_sandbox(env):
    c = Config.from_env()
    assert (c.min_scale, c.relay_eew, c.dashboard_url, c.ws_url) == (30, True, "", LIVE_WS)
    env.setenv("TREMOR_SANDBOX", "true")
    env.setenv("RELAY_EEW", "off")
    c = Config.from_env()
    assert c.ws_url == SANDBOX_WS and c.relay_eew is False


def test_placeholder_token_is_rejected(env):
    env.setenv("DISCORD_TOKEN", "your-bot-token-here")
    with pytest.raises(ConfigError):
        Config.from_env()


def test_channel_must_be_numeric(env):
    env.setenv("ALERT_CHANNEL_ID", "#alerts")
    with pytest.raises(ConfigError):
        Config.from_env()


def test_alert_language(env):
    assert Config.from_env().lang == "en"
    env.setenv("ALERT_LANG", "pt-BR")
    assert Config.from_env().lang == "pt"
    env.setenv("ALERT_LANG", "fr")
    with pytest.raises(ConfigError):
        Config.from_env()
