# -*- coding: utf-8 -*-
"""打包成 exe：所有程序与默认白名单打进同一目录，可直接发给别人用。需先 pip install pyinstaller"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist" / "ProcessGuard"
DATA_FILES = [
    ("whitelist_system.json", ROOT / "config" / "whitelist_system.json"),
    ("whitelist_default.json", ROOT / "config" / "whitelist_default.json"),
]
ADD_DATA_ARGS = []
for dest_name, src in DATA_FILES:
    if src.exists():
        ADD_DATA_ARGS.extend(["--add-data", str(src) + ";config"])
HIDDEN = ["--hidden-import=win32com.client", "--hidden-import=pywintypes"]


def run(args):
    print("Running: pyinstaller", " ".join(args))
    r = subprocess.call([sys.executable, "-m", "PyInstaller"] + args, cwd=str(ROOT))
    if r != 0:
        sys.exit(r)


def main():
    DIST.mkdir(parents=True, exist_ok=True)
    common = ["--onedir", "--distpath", str(DIST), "--noconfirm"] + ADD_DATA_ARGS + HIDDEN
    # 1) 服务入口
    run(common + ["--name", "ProcessGuardService", "process_guard_service.py"])
    # 2) 前台运行守护
    run(common + ["--name", "ProcessGuard", "process_guard.py"])
    # 3) 弹窗与助手（无需 config 数据）
    run(["--onedir", "--distpath", str(DIST), "--noconfirm", "--name", "choice_dialog", "choice_dialog.py"])
    run(["--onedir", "--distpath", str(DIST), "--noconfirm", "--name", "session_helper", "session_helper.py"])
    run(["--onedir", "--distpath", str(DIST), "--noconfirm", "--name", "install_session_helper", "install_session_helper.py"])
    run(["--onedir", "--distpath", str(DIST), "--noconfirm", "--name", "uninstall_session_helper", "uninstall_session_helper.py"])
    print("Done. Output folder: %s" % DIST)
    print("Copy the whole folder to others; run ProcessGuardService.exe with admin to install service.")


if __name__ == "__main__":
    main()
