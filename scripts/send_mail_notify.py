#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitHub Actions 邮件通知（成功 / 失败都发），仅用 Python 标准库。

通过仓库 Secrets 配置 SMTP：
  SMTP_HOST   发件 SMTP 服务器，例如 smtp.qq.com / smtp.163.com
  SMTP_PORT   SMTP 端口，默认 465（SSL）；587 / 25 自动使用 STARTTLS
  SMTP_USER   发件邮箱地址
  SMTP_PASS   邮箱授权码 / 密码（只走 Secret，绝不回显）
  MAIL_TO     收件邮箱，默认同 SMTP_USER

未配置 SMTP_HOST / SMTP_USER / SMTP_PASS 时静默跳过，不影响签到主流程。
邮件正文只取 GitHub Step Summary 中的脱敏战报行，绝不携带凭据。
"""

import os
import re
import smtplib
import sys
from email.message import EmailMessage

SUMMARY_LINE = re.compile(r"^\s*-\s*\*\*一句话战报\*\*\s*[:：]\s*(.+)$", re.M)
STATUS_LINE = re.compile(r"^\s*-\s*\*\*最终状态\*\*\s*[:：]\s*(.+)$", re.M)


def _read_summary(path):
    if not path or not os.path.isfile(path):
        return "", ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
    except Exception:
        return "", ""
    # 只提取脱敏摘要里的两行结论，避免整段 JSON 进入邮件
    m_report = SUMMARY_LINE.search(text)
    m_status = STATUS_LINE.search(text)
    return (m_status.group(1).strip() if m_status else ""), (m_report.group(1).strip() if m_report else "")


def main():
    host = (os.environ.get("SMTP_HOST") or "").strip()
    port = int((os.environ.get("SMTP_PORT") or "465").strip() or 465)
    user = (os.environ.get("SMTP_USER") or "").strip()
    password = os.environ.get("SMTP_PASS") or ""
    mail_to = (os.environ.get("MAIL_TO") or user).strip()
    status = (os.environ.get("RUN_STATUS") or "").strip() or "已执行"
    repo = (os.environ.get("GITHUB_REPOSITORY") or "").strip()
    run_id = (os.environ.get("GITHUB_RUN_ID") or "").strip()
    server = (os.environ.get("GITHUB_SERVER_URL") or "https://github.com").strip()

    if not (host and user and password):
        print("未配置邮件通道（SMTP_HOST / SMTP_USER / SMTP_PASS），跳过邮件通知。")
        return 0

    step_status, report = _read_summary(os.environ.get("GITHUB_STEP_SUMMARY") or "")
    subject = "WorkBuddy 云端签到 · %s · %s" % (status, step_status or "已执行")
    lines = [
        "WorkBuddy 云端自动签到与小小熊旅行",
        "",
        "运行状态：%s" % status,
    ]
    if step_status:
        lines.append("最终状态：%s" % step_status)
    if report:
        lines.append("战报：%s" % report)
    if repo and run_id:
        lines.append("运行记录：%s/%s/actions/runs/%s" % (server, repo, run_id))
    lines.append("")
    lines.append("（本邮件由 GitHub Actions 自动发送，不含任何凭据信息）")

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = mail_to
    msg.set_content("\n".join(lines), charset="utf-8")

    if port == 465:
        with smtplib.SMTP_SSL(host, port, timeout=20) as smtp:
            smtp.login(user, password)
            smtp.send_message(msg)
    else:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(user, password)
            smtp.send_message(msg)

    print("✓ 邮件通知已发送（状态：%s，收件邮箱不回显）" % status)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as e:
        # 只输出异常类型与简短原因，避免任何凭据出现在 Actions 日志
        print("✗ 邮件通知发送失败：%s: %s" % (type(e).__name__, str(e)[:120]))
        raise SystemExit(1)
