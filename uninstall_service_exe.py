# -*- coding: utf-8 -*-
"""
双击即卸载 ProcessGuard 服务。需管理员权限运行。
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if len(sys.argv) == 1:
    sys.argv = [sys.argv[0], "remove"]

import win32serviceutil
from process_guard_service import ProcessGuardService

if __name__ == "__main__":
    win32serviceutil.HandleCommandLine(ProcessGuardService)
    # 卸载服务后顺带取消 session_helper 开机启动
    if "remove" in sys.argv:
        try:
            import uninstall_session_helper
            uninstall_session_helper.main()
        except Exception:
            pass
