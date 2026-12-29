#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
本地一键配置邮件通知 Secrets（密码用 getpass 隐藏输入，经 stdin 写入 GitHub，全程不回显）。

用法：
  python scripts/setup_mail_secrets.py
  python scripts/setup_mail_secrets.py --repo zzy123-88/workbuddy-checkin-public

常见 SMTP：
  QQ 邮箱     smtp.qq.com     465（SSL，填授权码而非登录密码）
  163 邮箱    smtp.163.com    465（SSL，填授权码）
  Gmail       smtp.gmail.com  465（SSL，填应用专用密码）
"""

import argparse
import getpass
import subprocess
import sys


def set_secret(repo, name, value):
    cmd = ["gh", "secret", "set", name]
    if repo:
        cmd += ["--repo", repo]
    r = subprocess.run(cmd, input=value.encode("utf-8"),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        err = r.stderr.decode("utf-8", "replace").strip()
        print("  ✗ 写入 %s 失败：%s" % (name, err))
        return False
    print("  ✓ 已写入 Secret：%s" % name)
    return True


def main():
    ap = argparse.ArgumentParser(description="本地配置邮件通知 Secrets（不回显密码）")
    ap.add_argument("--repo", default="zzy123-88/workbuddy-checkin-public")
    args = ap.parse_args()

    print("邮件通知配置（输入内容不会回显到终端，也不会写入聊天/仓库）")
    host = input("SMTP 主机（如 smtp.qq.com）：").strip()
    port = input("SMTP 端口（默认 465）：").strip() or "465"
    user = input("发件邮箱：").strip()
    password = getpass.getpass("邮箱授权码/密码（输入不显示）：")
    mail_to = input("收件邮箱（回车表示同发件邮箱）：").strip() or user

    if not (host and user and password):
        print("✗ 主机、发件邮箱、授权码不能为空。")
        return 1
    if not port.isdigit():
        print("✗ 端口必须是数字。")
        return 1

    print("正在写入 GitHub Secrets……")
    ok = True
    ok &= set_secret(args.repo, "SMTP_HOST", host)
    ok &= set_secret(args.repo, "SMTP_PORT", port)
    ok &= set_secret(args.repo, "SMTP_USER", user)
    ok &= set_secret(args.repo, "SMTP_PASS", password)
    ok &= set_secret(args.repo, "MAIL_TO", mail_to)
    if not ok:
        print("✗ 部分 Secret 写入失败。")
        return 1
    print("✓ 邮件通知 Secrets 已全部加密写入。可手动触发一次 Actions 验证收件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
