# -*- mode: python ; coding: utf-8 -*-
# 打包多个 exe 到同一目录，含默认白名单。运行: pyinstaller ProcessGuard.spec
import os
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent
datas = [
    (str(ROOT / "config" / "whitelist_system.json"), "config"),
    (str(ROOT / "config" / "whitelist_default.json"), "config"),
]
datas = [(a, b) for (a, b) in datas if os.path.isfile(a)]
hidden = ["win32com.client", "pywintypes", "win32timezone", "servicemanager"]

a_service = Analysis(
    ["process_guard_service.py"],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hidden,
    noarchive=False,
)
a_guard = Analysis(
    ["process_guard.py"],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hidden,
    noarchive=False,
)
a_dialog = Analysis(["choice_dialog.py"], pathex=[str(ROOT)], datas=[], noarchive=False)
a_helper = Analysis(["session_helper.py"], pathex=[str(ROOT)], datas=[], noarchive=False)
a_uninstall_svc = Analysis(
    ["uninstall_service_exe.py"],
    pathex=[str(ROOT)],
    datas=datas,
    hiddenimports=hidden,
    noarchive=False,
)

pyz_service = PYZ(a_service.pure)
pyz_guard = PYZ(a_guard.pure)
pyz_dialog = PYZ(a_dialog.pure)
pyz_helper = PYZ(a_helper.pure)
pyz_uninstall_svc = PYZ(a_uninstall_svc.pure)

exe_service = EXE(pyz_service, a_service.scripts, [], name="ProcessGuardService", exclude_binaries=True)
exe_guard = EXE(pyz_guard, a_guard.scripts, [], name="ProcessGuard", exclude_binaries=True)
exe_dialog = EXE(pyz_dialog, a_dialog.scripts, [], name="choice_dialog", exclude_binaries=True)
exe_helper = EXE(pyz_helper, a_helper.scripts, [], name="session_helper", exclude_binaries=True)
exe_uninstall_svc = EXE(pyz_uninstall_svc, a_uninstall_svc.scripts, [], name="UninstallService", exclude_binaries=True)

coll = COLLECT(
    exe_service,
    a_service.binaries,
    a_service.datas,
    exe_guard,
    a_guard.binaries,
    a_guard.datas,
    exe_dialog,
    a_dialog.binaries,
    a_dialog.datas,
    exe_helper,
    a_helper.binaries,
    a_helper.datas,
    exe_uninstall_svc,
    a_uninstall_svc.binaries,
    a_uninstall_svc.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="ProcessGuard",
)
