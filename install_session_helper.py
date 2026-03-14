# -*- coding: utf-8 -*-
"""安装「进程白名单守护」弹窗助手到所有用户开机启动，使以服务运行时拦截弹窗能出现在用户桌面。需管理员权限。"""
import os
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent
VBS_NAME = "ProcessGuard_SessionHelper.vbs"
STARTUP = Path(os.environ.get("ProgramData", "C:\\ProgramData")) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def main():
    if getattr(sys, "frozen", False):
        helper = ROOT / "session_helper.exe"
        cmd_arg = '"%s"' % str(helper)
    else:
        pyexe = sys.executable
        pydir = Path(pyexe).parent
        pythonw = pydir / "pythonw.exe"
        if not pythonw.exists():
            pythonw = pyexe
        helper = ROOT / "session_helper.py"
        cmd_arg = '"%s" "%s"' % (str(pythonw), str(helper))
    if not helper.exists():
        print("未找到 session_helper", file=sys.stderr)
        return 1
    cmd_arg_vbs = cmd_arg.replace('"', '""')
    vbs_content = '''Set WshShell = CreateObject("WScript.Shell")
WshShell.CurrentDirectory = "%s"
WshShell.Run "%s", 0, False
''' % (str(ROOT).replace("\\", "\\\\"), cmd_arg_vbs)
    try:
        STARTUP.mkdir(parents=True, exist_ok=True)
        target = STARTUP / VBS_NAME
        target.write_text(vbs_content, encoding="utf-8")
        print("已添加开机启动: %s" % target)
        return 0
    except Exception as e:
        print("添加开机启动失败: %s" % e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
