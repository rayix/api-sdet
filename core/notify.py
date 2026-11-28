"""测试结果通知：支持企业微信群机器人 & Slack incoming webhook。

用法：设置环境变量后，测试结束会自动推送结果摘要。
  WECOM_WEBHOOK  = 企业微信群机器人 webhook URL（https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=...）
  SLACK_WEBHOOK  = Slack incoming webhook URL
"""
import logging
import os

import requests

logger = logging.getLogger("notify")


def send_wecom(webhook: str, title: str, body: str) -> bool:
    """企业微信群机器人，markdown 格式。"""
    content = f"### {title}\n{body}"
    payload = {"msgtype": "markdown", "markdown": {"content": content}}
    try:
        resp = requests.post(webhook, json=payload, timeout=10)
        data = resp.json()
        ok = data.get("errcode") == 0
        if not ok:
            logger.warning("企微发送失败: %s", data)
        return ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("企微发送异常: %s", exc)
        return False


def send_slack(webhook: str, title: str, body: str) -> bool:
    """Slack incoming webhook，mrkdwn 格式。"""
    text = f"*{title}*\n{body}"
    try:
        resp = requests.post(webhook, json={"text": text, "mrkdwn": True}, timeout=10)
        return resp.ok
    except Exception as exc:  # noqa: BLE001
        logger.warning("Slack 发送异常: %s", exc)
        return False


def send_summary(passed: int, failed: int, skipped: int, reruns: int, duration: float) -> None:
    """根据统计结果发通知；未配置 webhook 时仍输出本地日志。"""
    status = "✅ 通过" if failed == 0 else "❌ 有失败"
    lines = [
        f"- 通过: {passed}",
        f"- 失败: {failed}",
        f"- 跳过: {skipped}",
        f"- 重试次数: {reruns}",
        f"- 耗时: {duration:.2f}s",
    ]
    body = "\n".join(lines)

    logger.info("通知摘要: 接口自动化 %s\n%s", status, body)  # 本地始终可见

    wecom = os.getenv("WECOM_WEBHOOK")
    if wecom:
        send_wecom(wecom, f"接口自动化 {status}", body)

    slack = os.getenv("SLACK_WEBHOOK")
    if slack:
        send_slack(slack, f"API 接口自动化 {status}", body)
