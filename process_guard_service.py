# -*- coding: utf-8 -*-
"""
进程白名单守护 — Windows 服务入口。
安装后以系统服务运行，开机自启。需管理员权限安装/卸载。
"""
import sys
import threading
from pathlib import Path

# 将项目根目录加入路径
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import win32serviceutil
import win32service
import win32event


class ProcessGuardService(win32serviceutil.ServiceFramework):
    _svc_name_ = "ProcessGuard"
    _svc_display_name_ = "进程白名单守护"
    _svc_description_ = "监控系统进程创建，仅允许白名单内程序运行，防止未授权软件启动。"

    def __init__(self, args):
        win32serviceutil.ServiceFramework.__init__(self, args)
        self.stop_evt = win32event.CreateEvent(None, 0, 0, None)
        self.guard_thread = None

    def SvcStop(self):
        self.ReportServiceStatus(win32service.SERVICE_STOP_PENDING)
        if hasattr(self, "_stop_event") and self._stop_event:
            self._stop_event.set()
        win32event.SetEvent(self.stop_evt)

    def SvcDoRun(self):
        import process_guard
        self._stop_event = threading.Event()
        self.guard_thread = threading.Thread(
            target=process_guard.run_guard,
            args=(self._stop_event,),
            daemon=True,
        )
        self.guard_thread.start()
        self.ReportServiceStatus(win32service.SERVICE_RUNNING)
        win32event.WaitForSingleObject(self.stop_evt, win32event.INFINITE)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        # 直接运行脚本时，用 win32serviceutil 解析命令行
        win32serviceutil.HandleCommandLine(ProcessGuardService)
    else:
        win32serviceutil.HandleCommandLine(ProcessGuardService)
