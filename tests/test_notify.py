"""core/notify 通知逻辑单测（mock webhook，不发真实请求）。"""
from core import notify


class _FakeResp:
    ok = True

    def json(self):
        return {"errcode": 0}


def test_send_wecom_payload(monkeypatch):
    captured = {}

    def fake_post(url, json=None, timeout=0):
        captured["url"] = url
        captured["json"] = json
        return _FakeResp()

    monkeypatch.setattr(notify.requests, "post", fake_post)
    ok = notify.send_wecom("https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=x", "标题", "内容")
    assert ok is True
    assert captured["json"]["msgtype"] == "markdown"
    assert "标题" in captured["json"]["markdown"]["content"]


def test_send_slack_payload(monkeypatch):
    captured = {}

    def fake_post(url, json=None, timeout=0):
        captured["json"] = json
        return _FakeResp()

    monkeypatch.setattr(notify.requests, "post", fake_post)
    ok = notify.send_slack("https://hooks.slack.com/services/x", "标题", "内容")
    assert ok is True
    assert "标题" in captured["json"]["text"]
    assert captured["json"]["mrkdwn"] is True


def test_summary_calls_both_when_configured(monkeypatch):
    monkeypatch.setenv("WECOM_WEBHOOK", "https://wecom")
    monkeypatch.setenv("SLACK_WEBHOOK", "https://slack")
    calls = []
    monkeypatch.setattr(notify, "send_wecom", lambda *a: calls.append("wecom") or True)
    monkeypatch.setattr(notify, "send_slack", lambda *a: calls.append("slack") or True)
    notify.send_summary(24, 0, 0, 0, 0.65)
    assert [c for c in calls] == ["wecom", "slack"]


def test_summary_skips_without_webhook(monkeypatch):
    monkeypatch.delenv("WECOM_WEBHOOK", raising=False)
    monkeypatch.delenv("SLACK_WEBHOOK", raising=False)
    calls = []
    monkeypatch.setattr(notify, "send_wecom", lambda *a: calls.append(1))
    monkeypatch.setattr(notify, "send_slack", lambda *a: calls.append(1))
    notify.send_summary(1, 0, 0, 0, 1.0)
    assert calls == []
