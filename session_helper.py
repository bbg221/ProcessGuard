# -*- coding: utf-8 -*-
"""
用户会话内弹窗助手：随用户登录启动，在用户桌面会话中运行。
当进程守护服务（Session 0）写入 pending_choice.json 时，本进程检测到并启动 choice_dialog.py，
使拦截弹窗显示在当前用户桌面上。请通过「安装服务」时的开机启动项安装，或手动加入启动文件夹。
"""
import subprocess
import sys
import time
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent
PENDING_FILE = ROOT / "config" / "pending_choice.json"
POLL_INTERVAL = 0.5


def main():
    while True:
        try:
            if PENDING_FILE.exists():
                try:
                    cmd = [str(ROOT / "choice_dialog.exe")] if getattr(sys, "frozen", False) else [sys.executable, str(ROOT / "choice_dialog.py")]
                    subprocess.run(cmd, cwd=str(ROOT), timeout=130)
                except subprocess.TimeoutExpired:
                    pass
                except Exception:
                    pass
        except Exception:
            pass
        time.sleep(POLL_INTERVAL)


if __name__ == "__main__":
    main()
