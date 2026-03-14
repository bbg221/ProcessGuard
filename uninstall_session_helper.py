# -*- coding: utf-8 -*-
"""从开机启动中移除「进程白名单守护」弹窗助手。"""
import os
import sys
from pathlib import Path

VBS_NAME = "ProcessGuard_SessionHelper.vbs"
STARTUP = Path(os.environ.get("ProgramData", "C:\\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def main():
    target = STARTUP / VBS_NAME
    try:
        if target.exists():
            target.unlink()
            print("已移除开机启动: %s" % target)
        else:
            print("未找到开机启动项: %s" % target)
        return 0
    except Exception as e:
        print("移除开机启动失败: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
