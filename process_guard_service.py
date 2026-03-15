# -*- coding: utf-8 -*-
"""
进程白名单守护 — Windows 服务入口。
安装后以系统服务运行，开机自启。需管理员权限安装/卸载。
"""
import sys
from pathlib import Path

def _svc_boot_log(msg):
    """仅打包后、以服务方式启动时写启动日志，便于排查 2186。"""
    if not getattr(sys, "frozen", False):
        return
    try:
        exe_dir = Path(sys.executable).resolve().parent
        log_dir = exe_dir / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        f = (log_dir / "svc_boot.log").open("a", encoding="utf-8")
        f.write("%s  %s\n" % (__import__("time").strftime("%Y-%m-%d %H:%M:%S"), msg))
        f.close()
    except Exception:
        pass

_svc_boot_log("script start argv=%s" % repr(sys.argv))

import threading
# 将项目根目录加入路径（打包时 __file__ 可能在 _internal 下）
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_svc_boot_log("before win32 imports")
import win32serviceutil
import win32service
import win32event
import servicemanager
_svc_boot_log("after win32 imports")


def _is_service_installed():
    """检查 ProcessGuard 服务是否已安装（用于区分「用户双击安装」与「SCM 启动服务」）。"""
    try:
        hscm = win32service.OpenSCManager(None, None, win32service.SC_MANAGER_CONNECT)
        hs = win32service.OpenService(hscm, "ProcessGuard", win32service.SERVICE_QUERY_STATUS)
        win32service.CloseServiceHandle(hs)
        win32service.CloseServiceHandle(hscm)
        return True
    except Exception:
        return False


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
        _svc_boot_log("SvcDoRun entered")
        # 必须先尽快向 SCM 报告“正在运行”，否则会报错 2186（服务没有响应控制功能）
        self.ReportServiceStatus(win32service.SERVICE_RUNNING)
        _svc_boot_log("ReportServiceStatus RUNNING done")
        exe_dir = Path(sys.executable).resolve().parent
        log_dir = exe_dir / "logs"
        try:
            import process_guard
            self._stop_event = threading.Event()
            self.guard_thread = threading.Thread(
                target=process_guard.run_guard,
                args=(self._stop_event,),
                daemon=True,
            )
            self.guard_thread.start()
            win32event.WaitForSingleObject(self.stop_evt, win32event.INFINITE)
        except Exception:
            log_dir.mkdir(parents=True, exist_ok=True)
            err_log = log_dir / "service_error.log"
            with open(err_log, "a", encoding="utf-8") as f:
                import traceback
                import time
                f.write("%s\n%s\n\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), traceback.format_exc()))
            raise


if __name__ == "__main__":
    _svc_boot_log("main block argv=%s" % repr(sys.argv))
    if len(sys.argv) == 1:
        if _is_service_installed():
            # SCM 启动的服务进程：用 servicemanager 跑服务主循环，才能进入 SvcDoRun（HandleCommandLine 不会）
            _svc_boot_log("running as service: StartServiceCtrlDispatcher")
            servicemanager.Initialize()
            servicemanager.PrepareToHostSingle(ProcessGuardService)
            servicemanager.StartServiceCtrlDispatcher()
            _svc_boot_log("StartServiceCtrlDispatcher returned")
        else:
            # 用户双击安装
            sys.argv = [sys.argv[0], "--startup=auto", "install"]
            _svc_boot_log("calling HandleCommandLine (install)")
            win32serviceutil.HandleCommandLine(ProcessGuardService)
            try:
                import process_guard
                process_guard._ensure_default_config()
            except Exception:
                pass
            try:
                import install_session_helper
                install_session_helper.main()
            except Exception:
                pass
    else:
        _svc_boot_log("calling HandleCommandLine (args)")
        win32serviceutil.HandleCommandLine(ProcessGuardService)
        if "install" in sys.argv:
            try:
                import process_guard
                process_guard._ensure_default_config()
            except Exception:
                pass
            try:
                import install_session_helper
                install_session_helper.main()
            except Exception:
                pass
