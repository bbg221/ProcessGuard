# -*- coding: utf-8 -*-
"""
进程白名单守护：监控系统进程创建，仅允许白名单内路径的进程运行。
需以管理员权限运行。可作为 Windows 服务安装后开机自启。
"""
import json
import os
import sys
import time
import ctypes
from pathlib import Path

# 项目根目录（打包成 exe 时为 exe 所在目录，便于 config/logs 与 exe 同目录）
if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config" / "whitelist.json"
CONFIG_SYSTEM_PATH = ROOT / "config" / "whitelist_system.json"
SILENT_BLOCK_PATH = ROOT / "config" / "silent_block.json"


def _ensure_default_config():
    """首次运行或 config 缺失时，将内置默认白名单写入 config 目录（打包 exe 后发给别人用）。"""
    ROOT.mkdir(parents=True, exist_ok=True)
    cfg_dir = ROOT / "config"
    cfg_dir.mkdir(parents=True, exist_ok=True)
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        import shutil
        meipass = Path(sys._MEIPASS)
        for name, default in (("whitelist_system.json", meipass / "config" / "whitelist_system.json"), ("whitelist.json", meipass / "config" / "whitelist_default.json")):
            dest = cfg_dir / name
            if not dest.exists() and default.exists():
                shutil.copy2(default, dest)
    if not CONFIG_SYSTEM_PATH.exists():
        _write_default_system_whitelist()
    if not CONFIG_PATH.exists():
        _write_default_user_whitelist()


def _write_default_system_whitelist():
    """写入默认系统白名单（当无 config 时）。"""
    CONFIG_SYSTEM_PATH.parent.mkdir(parents=True, exist_ok=True)
    default = {
        "description": "系统进程白名单：仅放行 Windows 及已知系统组件。",
        "path_prefixes": [
            "C:\\Windows\\",
            "C:\\ProgramData\\Microsoft\\Windows Defender\\",
            "C:\\Windows\\SystemApps\\",
            "C:\\Program Files\\Windows Defender\\",
            "C:\\Program Files (x86)\\Windows Defender\\",
            "C:\\Windows\\System32\\SecurityHealth\\"
        ],
        "path_exact": [
            "C:\\Windows\\System32\\svchost.exe", "C:\\Windows\\System32\\taskhostw.exe",
            "C:\\Windows\\System32\\RuntimeBroker.exe", "C:\\Windows\\System32\\SearchIndexer.exe",
            "C:\\Windows\\System32\\dwm.exe", "C:\\Windows\\System32\\fontdrvhost.exe",
            "C:\\Windows\\System32\\csrss.exe", "C:\\Windows\\System32\\wininit.exe",
            "C:\\Windows\\System32\\services.exe", "C:\\Windows\\System32\\lsass.exe",
            "C:\\Windows\\System32\\winlogon.exe", "C:\\Windows\\System32\\conhost.exe",
            "C:\\Windows\\System32\\sihost.exe", "C:\\Windows\\System32\\ctfmon.exe",
            "C:\\Windows\\System32\\SecurityHealthService.exe", "C:\\Windows\\System32\\SecurityHealthSystray.exe",
            "C:\\Windows\\System32\\audiodg.exe", "C:\\Windows\\System32\\WUDFHost.exe",
            "C:\\Windows\\System32\\smartscreen.exe", "C:\\Windows\\System32\\wbem\\WMIADAP.EXE",
            "C:\\Windows\\SysWOW64\\svchost.exe", "C:\\Windows\\SysWOW64\\RuntimeBroker.exe",
            "C:\\Windows\\SysWOW64\\dllhost.exe", "C:\\Windows\\SysWOW64\\conhost.exe",
            "C:\\Windows\\SysWOW64\\backgroundTaskHost.exe", "C:\\Windows\\SysWOW64\\ApplicationFrameHost.exe",
        ],
        "process_names_only": ["sppsvc.exe"],
    }
    with open(CONFIG_SYSTEM_PATH, "w", encoding="utf-8") as f:
        json.dump(default, f, ensure_ascii=False, indent=2)


def _write_default_user_whitelist():
    """写入默认用户白名单（空列表 + 选项）。"""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    default = {
        "description": "用户进程白名单：仅放行您在此明确添加的路径或进程名。",
        "path_prefixes": [], "path_exact": [], "process_names_only": [],
        "guard_password_md5": "c4ca4238a0b923820dcc509a6f75849b",
        "block_delay_ms": 0, "log_blocked": True, "log_dir": "logs", "log_file": "blocked.log",
        "operation_log_max_days": 60, "show_block_popup": True,
    }
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(default, f, ensure_ascii=False, indent=2)


_ensure_default_config()


def _is_session_zero():
    """当前进程是否在 Session 0（即作为服务运行时为 True，此时无法在用户桌面弹窗）。"""
    try:
        kernel32 = ctypes.windll.kernel32
        pid = kernel32.GetCurrentProcessId()
        session_id = ctypes.c_ulong()
        if kernel32.ProcessIdToSessionId(pid, ctypes.byref(session_id)):
            return session_id.value == 0
    except Exception:
        pass
    return False


def _load_whitelist_file(path, defaults):
    """加载单个白名单文件。"""
    if not path.exists():
        return dict(defaults)
    try:
        with open(path, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        for k, v in defaults.items():
            cfg.setdefault(k, v)
        return cfg
    except Exception:
        return dict(defaults)


def load_config():
    """加载配置：系统白名单 + 用户白名单。静默禁止列表仅由程序添加条目，不删除；删除需人工编辑配置文件。"""
    system = _load_whitelist_file(CONFIG_SYSTEM_PATH, {"path_prefixes": [], "path_exact": [], "process_names_only": []})
    user = _load_whitelist_file(CONFIG_PATH, {
        "path_prefixes": [], "path_exact": [], "process_names_only": [],
        "guard_password_md5": "c4ca4238a0b923820dcc509a6f75849b",
        "block_delay_ms": 0, "log_blocked": True, "log_dir": "logs", "log_file": "blocked.log",
        "operation_log_max_days": 60, "show_block_popup": True,
    })
    cfg = {"system": system, "user": user}
    cfg["block_delay_ms"] = user.get("block_delay_ms", 0)
    cfg["log_blocked"] = user.get("log_blocked", True)
    cfg["log_dir"] = user.get("log_dir", "logs")
    cfg["log_file"] = user.get("log_file", "blocked.log")
    cfg["operation_log_max_days"] = max(1, int(user.get("operation_log_max_days", 60)))
    cfg["show_block_popup"] = user.get("show_block_popup", True)
    return cfg


def _load_silent_block_data():
    """读取静默禁止列表数据。"""
    if not SILENT_BLOCK_PATH.exists():
        return {"last_whitelist_mtime": 0, "entries": []}
    try:
        with open(SILENT_BLOCK_PATH, "r", encoding="utf-8") as f:
            d = json.load(f)
        d.setdefault("entries", [])
        d.setdefault("last_whitelist_mtime", 0)
        return d
    except Exception:
        return {"last_whitelist_mtime": 0, "entries": []}


def _save_silent_block_data(data):
    """保存静默禁止列表数据。"""
    SILENT_BLOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(SILENT_BLOCK_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def is_in_silent_block(path, name):
    """该路径/进程名是否在静默禁止列表中（曾选过「禁止放行」）。"""
    data = _load_silent_block_data()
    path_norm = normalize_path(path) if path else ""
    name_lower = (name or "").strip().lower()
    for e in data.get("entries", []):
        ep = normalize_path(e.get("path") or "")
        en = (e.get("name") or "").strip().lower()
        if path_norm and ep and path_norm == ep:
            return True
        if not path_norm and name_lower and en and name_lower == en:
            return True
        if path_norm and ep and name_lower and en and path_norm == ep and name_lower == en:
            return True
    return False


def add_to_silent_block(path, name):
    """加入静默禁止列表，后续同路径/同名不再弹窗。程序仅可添加，不可删除；删除须人工编辑 config/silent_block.json。"""
    data = _load_silent_block_data()
    entries = list(data.get("entries", []))
    path_norm = (path or "").strip()
    name_str = (name or "").strip()
    if not path_norm and not name_str:
        return
    for e in entries:
        if (e.get("path") or "").strip() == path_norm and (e.get("name") or "").strip() == name_str:
            return
    entries.append({"path": path_norm, "name": name_str})
    data["entries"] = entries
    data["last_whitelist_mtime"] = data.get("last_whitelist_mtime", 0)
    _save_silent_block_data(data)


def normalize_path(p):
    """统一为小写、长路径格式便于比较。"""
    if not p or not p.strip():
        return ""
    p = p.strip().lower()
    for prefix in ("\\??\\", "\\?\\"):
        if p.startswith(prefix):
            p = p[len(prefix):]
            break
    if len(p) >= 2 and p[1] == ":":
        p = p[0].upper() + p[1:]
    return p


# 无路径时仅放行的已知系统/关键进程名（小写），防止安装程序等无路径进程被误放行
ALLOWED_WHEN_NO_PATH = frozenset({
    "system", "system idle process", "idle", "registry", "smss.exe", "csrss.exe",
    "wininit.exe", "services.exe", "lsass.exe", "winlogon.exe", "dwm.exe", "fontdrvhost.exe",
    "conhost.exe", "svchost.exe", "taskhostw.exe", "runtimebroker.exe", "searchindexer.exe",
    "audiodg.exe", "sihost.exe", "ctfmon.exe", "dllhost.exe", "backgroundtaskhost.exe",
    "applicationframehost.exe", "securityhealthservice.exe", "securityhealthsystray.exe",
    "smartscreen.exe", "wudfhost.exe", "searchprotocolhost.exe", "searchfilterhost.exe",
    "memory compression", "secure system", "msmpeng.exe", "mpcmdrun.exe", "nissrv.exe",
    "startmenuexperiencehost.exe", "shellexperiencehost.exe", "searchhost.exe",
    "textinputhost.exe", "lockapp.exe", "searchapp.exe", "widgetservice.exe", "widgets.exe",
})


def _match_one_list(executable_path, process_name, path_prefixes, path_exact, names_only):
    """判断是否匹配某一组 path_prefixes / path_exact / process_names_only。"""
    path_norm = normalize_path(executable_path) if executable_path else ""
    name_lower = (process_name or "").strip().lower()
    if not path_norm:
        if name_lower and name_lower in [x.lower() for x in names_only]:
            return True
        return False
    for exact in path_exact:
        if path_norm == normalize_path(exact):
            return True
    for prefix in path_prefixes:
        if path_norm.startswith(normalize_path(prefix)):
            return True
    if name_lower and name_lower in [x.lower() for x in names_only]:
        return True
    return False


def is_allowed(executable_path, process_name, config):
    """判断该可执行路径是否在系统白名单或用户白名单内。"""
    path_norm = normalize_path(executable_path) if executable_path else ""
    name_lower = (process_name or "").strip().lower()

    # 无路径时：仅当在系统/用户名单或已知系统进程名集合中才放行
    if not path_norm:
        if _match_one_list(executable_path, process_name,
                          config["system"]["path_prefixes"], config["system"]["path_exact"], config["system"]["process_names_only"]):
            return True
        if _match_one_list(executable_path, process_name,
                          config["user"]["path_prefixes"], config["user"]["path_exact"], config["user"]["process_names_only"]):
            return True
        if name_lower in ALLOWED_WHEN_NO_PATH:
            return True
        return False

    if _match_one_list(executable_path, process_name,
                      config["system"]["path_prefixes"], config["system"]["path_exact"], config["system"]["process_names_only"]):
        return True
    if _match_one_list(executable_path, process_name,
                      config["user"]["path_prefixes"], config["user"]["path_exact"], config["user"]["process_names_only"]):
        return True
    return False


def _is_guard_own_process(executable_path, command_line):
    """是否为本守护自己的进程（弹窗 choice_dialog、助手 session_helper），避免把弹窗/助手挂起。"""
    if not command_line:
        return False
    cmd = (command_line or "").strip()
    root_str = str(ROOT).rstrip("\\")
    if root_str not in cmd:
        return False
    if "choice_dialog" in cmd or "session_helper" in cmd:
        return True
    return False


def _get_file_description(executable_path):
    """从 exe 的版本信息中读取 FileDescription 或 ProductName，用于弹窗中说明进程用途。"""
    if not (executable_path and executable_path.strip() and os.path.isfile(executable_path)):
        return ""
    try:
        import win32api
        path = executable_path.strip()
        trans = win32api.GetFileVersionInfo(path, "\\VarFileInfo\\Translation")
        if not trans:
            return ""
        lang, codepage = trans[0]
        key = "\\StringFileInfo\\%04X%04X\\FileDescription" % (lang, codepage)
        desc = win32api.GetFileVersionInfo(path, key)
        if desc and desc.strip():
            return desc.strip()
        key = "\\StringFileInfo\\%04X%04X\\ProductName" % (lang, codepage)
        prod = win32api.GetFileVersionInfo(path, key)
        if prod and prod.strip():
            return prod.strip()
    except Exception:
        pass
    return ""


# 进程挂起/恢复：发现非白名单进程时先挂起，待用户选择后再恢复或终止
PROCESS_SUSPEND_RESUME = 0x0800
PROCESS_TERMINATE = 0x0001
TH32CS_SNAPTHREAD = 0x00000004
THREAD_SUSPEND_RESUME = 0x0002


def _suspend_process_nt(pid):
    """通过 ntdll.NtSuspendProcess 挂起进程（Windows 8+）。"""
    try:
        kernel32 = ctypes.windll.kernel32
        ntdll = ctypes.windll.ntdll
        handle = kernel32.OpenProcess(PROCESS_SUSPEND_RESUME, False, pid)
        if not handle:
            return False
        try:
            # NtSuspendProcess(Handle) -> NTSTATUS, 0 表示成功
            status = ntdll.NtSuspendProcess(handle)
            return status == 0
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def _resume_process_nt(pid):
    """通过 ntdll.NtResumeProcess 恢复进程。"""
    try:
        kernel32 = ctypes.windll.kernel32
        ntdll = ctypes.windll.ntdll
        handle = kernel32.OpenProcess(PROCESS_SUSPEND_RESUME, False, pid)
        if not handle:
            return False
        try:
            status = ntdll.NtResumeProcess(handle)
            return status == 0
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def _suspend_process_threads(pid):
    """通过挂起进程内所有线程实现挂起（兼容旧系统）。"""
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x0400 | 0x0010, False, pid)  # PROCESS_QUERY_INFORMATION | PROCESS_VM_READ
        if not handle:
            return False
        try:
            # 枚举系统所有线程，找出属于本进程的并挂起
            class ThreadEntry32(ctypes.Structure):
                _fields_ = [
                    ("dwSize", ctypes.c_ulong),
                    ("cntUsage", ctypes.c_ulong),
                    ("th32ThreadID", ctypes.c_ulong),
                    ("th32OwnerProcessID", ctypes.c_ulong),
                    ("tpBasePri", ctypes.c_long),
                    ("tpDeltaPri", ctypes.c_long),
                    ("dwFlags", ctypes.c_ulong),
                ]
            te = ThreadEntry32()
            te.dwSize = ctypes.sizeof(ThreadEntry32)
            snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
            if not snap or snap == -1:
                return False
            try:
                if not kernel32.Thread32First(snap, ctypes.byref(te)):
                    return False
                suspended = 0
                while True:
                    if te.th32OwnerProcessID == pid:
                        th = kernel32.OpenThread(THREAD_SUSPEND_RESUME, False, te.th32ThreadID)
                        if th:
                            kernel32.SuspendThread(th)
                            kernel32.CloseHandle(th)
                            suspended += 1
                    if not kernel32.Thread32Next(snap, ctypes.byref(te)):
                        break
                return suspended > 0
            finally:
                kernel32.CloseHandle(snap)
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def _resume_process_threads(pid):
    """恢复通过 _suspend_process_threads 挂起的进程。"""
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x0400 | 0x0010, False, pid)
        if not handle:
            return False
        try:
            class ThreadEntry32(ctypes.Structure):
                _fields_ = [
                    ("dwSize", ctypes.c_ulong),
                    ("cntUsage", ctypes.c_ulong),
                    ("th32ThreadID", ctypes.c_ulong),
                    ("th32OwnerProcessID", ctypes.c_ulong),
                    ("tpBasePri", ctypes.c_long),
                    ("tpDeltaPri", ctypes.c_long),
                    ("dwFlags", ctypes.c_ulong),
                ]
            te = ThreadEntry32()
            te.dwSize = ctypes.sizeof(ThreadEntry32)
            snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
            if not snap or snap == -1:
                return False
            try:
                if not kernel32.Thread32First(snap, ctypes.byref(te)):
                    return False
                resumed = 0
                while True:
                    if te.th32OwnerProcessID == pid:
                        th = kernel32.OpenThread(THREAD_SUSPEND_RESUME, False, te.th32ThreadID)
                        if th:
                            kernel32.ResumeThread(th)
                            kernel32.CloseHandle(th)
                            resumed += 1
                    if not kernel32.Thread32Next(snap, ctypes.byref(te)):
                        break
                return resumed > 0
            finally:
                kernel32.CloseHandle(snap)
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def suspend_process(pid):
    """挂起指定 PID 的进程，使其不能执行。先尝试 NtSuspendProcess，失败则用线程枚举方式。"""
    if _suspend_process_nt(pid):
        return True
    return _suspend_process_threads(pid)


def resume_process(pid):
    """恢复已挂起的进程。先尝试 NtResumeProcess，失败则用线程枚举方式。"""
    if _resume_process_nt(pid):
        return True
    return _resume_process_threads(pid)


def terminate_process(pid):
    """尝试终止指定 PID 的进程。需要 SE_DEBUG 或管理员权限。"""
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_TERMINATE, False, pid)
        if not handle:
            return False
        try:
            kernel32.TerminateProcess(handle, 1)
            return True
        finally:
            kernel32.CloseHandle(handle)
    except Exception:
        return False


def _get_log_dir(config):
    """日志目录（绝对路径），并确保存在。"""
    d = ROOT / (config.get("log_dir") or "logs")
    d.mkdir(parents=True, exist_ok=True)
    return d


def _guard_log(msg, is_error=False):
    """写入守护运行/错误日志（便于服务模式下排查不拦截等问题）。"""
    try:
        log_dir = ROOT / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        path = log_dir / "guard.log"
        line = "%s | %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), msg)
        with open(path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def _daily_log_path(log_dir, base_name):
    """按日命名的日志文件路径。"""
    return log_dir / f"{base_name}_{time.strftime('%Y-%m-%d')}.log"


def _cleanup_old_logs(log_dir, max_days):
    """删除 log_dir 下超过 max_days 天的 .log 文件（按 mtime）。"""
    if max_days <= 0:
        return
    try:
        cutoff = time.time() - max_days * 86400
        for f in log_dir.iterdir():
            if f.is_file() and f.suffix == ".log" and f.stat().st_mtime < cutoff:
                f.unlink()
    except Exception:
        pass


def log_blocked(config, pid, path, name):
    """记录被拦截的进程到日志目录下的按日分割文件。"""
    if not config.get("log_blocked"):
        return
    log_dir = _get_log_dir(config)
    _cleanup_old_logs(log_dir, config.get("operation_log_max_days", 60))
    base = (config.get("log_file") or "blocked").replace(".log", "").strip() or "blocked"
    log_path = _daily_log_path(log_dir, base)
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} | PID={pid} | Path={path or '(unknown)'} | Name={name or '(unknown)'}\n"
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


def write_operation_log(config, action, pid, path, name, extra=None):
    """记录人工操作：本次放行 / 永久放行 / 本次禁止 / 禁止放行。按日分割，并清理超过保留天数的日志。"""
    log_dir = _get_log_dir(config)
    _cleanup_old_logs(log_dir, config.get("operation_log_max_days", 60))
    log_path = _daily_log_path(log_dir, "operation")
    path_display = path or "(无路径)"
    name_display = name or "(未知)"
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} | 操作={action} | PID={pid} | 路径={path_display} | 进程名={name_display}"
    if extra:
        line += f" | {extra}"
    line += "\n"
    try:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception:
        pass


# 四按钮返回值
CHOICE_ALLOW_ONCE = "allow_once"       # 本次放行
CHOICE_ALLOW_PERMANENT = "allow_permanent"  # 永久放行
CHOICE_BLOCK_ONCE = "block_once"       # 本次禁止（结束进程，下次同路径仍弹窗）
CHOICE_BLOCK_SILENT = "block_silent"   # 禁止放行（结束进程，以后同路径不再弹窗）

PENDING_CHOICE_FILE = ROOT / "config" / "pending_choice.json"
CHOICE_RESULT_FILE = ROOT / "config" / "choice_result.json"
PENDING_CHOICE_TIMEOUT = 120  # 当前弹窗等待用户选择的超时秒数


def _apply_choice(config, pid, path, name, choice):
    """根据用户选择执行：放行/永久放行/本次禁止/禁止放行。"""
    if choice == CHOICE_ALLOW_ONCE:
        write_operation_log(config, "本次放行", pid, path, name)
        resume_process(pid)
        return
    if choice == CHOICE_ALLOW_PERMANENT:
        try:
            add_to_whitelist(path, name)
            write_operation_log(config, "永久放行", pid, path, name, extra="已加入用户白名单")
        except Exception:
            write_operation_log(config, "永久放行", pid, path, name, extra="加入白名单失败")
        resume_process(pid)
        return
    if choice == CHOICE_BLOCK_ONCE:
        write_operation_log(config, "本次禁止", pid, path, name)
        terminate_process(pid)
        log_blocked(config, pid, path, name)
        return
    # CHOICE_BLOCK_SILENT 或其它
    write_operation_log(config, "禁止放行", pid, path, name)
    add_to_silent_block(path, name)
    terminate_process(pid)
    log_blocked(config, pid, path, name)


def _ensure_one_pending_dialog(pending_choices, current_dialog_pid, current_dialog_time, config, stop_event):
    """若有待处理且当前没有弹窗在等用户，则写一个到 pending_choice.json 让 session_helper 弹窗。返回 (new_current_pid, new_current_time)。"""
    if not config.get("show_block_popup") or not pending_choices:
        return (None, None)
    if stop_event is not None and stop_event.is_set():
        return (current_dialog_pid, current_dialog_time)
    now = time.time()
    # 当前正在等用户回复的弹窗若超时，在主循环里会先被处理，这里只负责“写出下一个”
    if current_dialog_pid is not None:
        return (current_dialog_pid, current_dialog_time)
    # 按 pid 从小到大取（近似 FIFO），跳过已超时的；若已因之前「永久放行」同路径而入白名单则直接放行不弹窗
    for pid in sorted(pending_choices.keys()):
        info = pending_choices[pid]
        if is_allowed(info["path"], info["name"], config):
            del pending_choices[pid]
            resume_process(pid)
            return _ensure_one_pending_dialog(pending_choices, None, None, config, stop_event)
        if now - info["added_at"] > PENDING_CHOICE_TIMEOUT:
            del pending_choices[pid]
            # 超时未响应只按「本次禁止」处理，不加入静默禁止列表（只有用户主动点「禁止放行」才加入）
            _apply_choice(config, pid, info["path"], info["name"], CHOICE_BLOCK_ONCE)
            return _ensure_one_pending_dialog(pending_choices, None, None, config, stop_event)
        try:
            PENDING_CHOICE_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(PENDING_CHOICE_FILE, "w", encoding="utf-8") as f:
                json.dump({
                    "pid": pid,
                    "path": info["path"] or "",
                    "name": info["name"] or "",
                    "description": info.get("description") or "",
                }, f, ensure_ascii=False)
            if CHOICE_RESULT_FILE.exists():
                try:
                    CHOICE_RESULT_FILE.unlink()
                except Exception:
                    pass
            if not _is_session_zero():
                import subprocess
                try:
                    cmd = [str(ROOT / "choice_dialog.exe")] if getattr(sys, "frozen", False) else [sys.executable, str(ROOT / "choice_dialog.py")]
                    subprocess.Popen(cmd, cwd=str(ROOT))
                except Exception:
                    pass
            return (pid, now)
        except Exception:
            continue
    return (None, None)


def _check_pending_results(config, pending_choices, current_dialog_pid, current_dialog_time, stop_event):
    """检查 choice_result.json 与当前弹窗超时，处理已回复或超时的项，并写出下一个待弹窗。返回 (new_current_pid, new_current_time)。"""
    now = time.time()
    # 1) 当前弹窗超时：只按「本次禁止」处理，不加入静默禁止列表
    if current_dialog_pid is not None and (now - current_dialog_time) > PENDING_CHOICE_TIMEOUT:
        if current_dialog_pid in pending_choices:
            info = pending_choices.pop(current_dialog_pid)
            _apply_choice(config, current_dialog_pid, info["path"], info["name"], CHOICE_BLOCK_ONCE)
        try:
            PENDING_CHOICE_FILE.unlink(missing_ok=True)
            CHOICE_RESULT_FILE.unlink(missing_ok=True)
        except Exception:
            pass
        current_dialog_pid, current_dialog_time = None, None
    # 2) 检查用户是否已回复
    if CHOICE_RESULT_FILE.exists():
        try:
            with open(CHOICE_RESULT_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            pid = data.get("pid")
            # 只有明确为 block_silent 才加入静默列表；缺失或其它一律按「本次禁止」
            choice = data.get("choice") or CHOICE_BLOCK_ONCE
            try:
                CHOICE_RESULT_FILE.unlink()
                PENDING_CHOICE_FILE.unlink(missing_ok=True)
            except Exception:
                pass
            if pid is not None and pid in pending_choices:
                info = pending_choices.pop(pid)
                _apply_choice(config, pid, info["path"], info["name"], choice)
            if pid == current_dialog_pid:
                current_dialog_pid, current_dialog_time = None, None
        except Exception:
            pass
    # 3) 写出下一个待弹窗
    return _ensure_one_pending_dialog(pending_choices, current_dialog_pid, current_dialog_time, config, stop_event)


def add_to_whitelist(path, name):
    """将路径或进程名加入用户白名单并写回 whitelist.json。保留 log_dir、guard_password_md5 等字段。"""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except Exception:
        cfg = {}
    path = (path or "").strip()
    name = (name or "").strip()
    path_exact = list(cfg.get("path_exact", []))
    names_only = list(cfg.get("process_names_only", []))
    if path and path not in path_exact:
        path_exact.append(path)
    if name and name not in names_only:
        names_only.append(name)
    cfg["path_exact"] = path_exact
    cfg["process_names_only"] = names_only
    cfg.setdefault("path_prefixes", [])
    cfg.setdefault("guard_password_md5", "c4ca4238a0b923820dcc509a6f75849b")
    cfg.setdefault("block_delay_ms", 0)
    cfg.setdefault("log_blocked", True)
    cfg.setdefault("log_dir", "logs")
    cfg.setdefault("log_file", "blocked.log")
    cfg.setdefault("operation_log_max_days", 60)
    cfg.setdefault("show_block_popup", True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def run_guard(stop_event=None, monitor_only=False, verbose=False):
    """主循环：使用 WMI 监听进程创建，非白名单则终止。
    stop_event: 若为 threading.Event，当其 set() 时退出循环（供服务停止用）。
    monitor_only: 为 True 时不要求管理员、不终止进程，仅打印/记录将被拦截的进程（便于测试）。
    verbose: 为 True 时打印每一个新进程（放行/拦截），便于确认是否捕捉到。
    """
    is_admin = ctypes.windll.shell32.IsUserAnAdmin() != 0
    if not is_admin and not monitor_only:
        print("请以管理员身份运行，否则无法终止其他进程。", file=sys.stderr)
        print("可加参数 --monitor-only 以仅监控不拦截（无需管理员）进行测试。", file=sys.stderr)
        if stop_event is None:
            sys.exit(1)
        return

    config = load_config()
    delay_ms = max(0, int(config.get("block_delay_ms", 0)))

    try:
        import win32com.client
        from pywintypes import com_error
    except ImportError:
        print("请先安装依赖: pip install pywin32", file=sys.stderr)
        if stop_event is None:
            sys.exit(1)
        return

    # 本守护进程所在路径加入用户白名单逻辑（仅内存）：允许 ROOT 下 exe/python
    our_prefix = normalize_path(str(ROOT))
    user_prefixes = [normalize_path(p) for p in config["user"]["path_prefixes"]]
    if our_prefix and our_prefix not in user_prefixes:
        config["user"]["path_prefixes"] = list(config["user"]["path_prefixes"]) + [str(ROOT) + "\\"]

    try:
        wmi = win32com.client.Dispatch("WbemScripting.SWbemLocator")
        swbem = wmi.ConnectServer(".", "root\\cimv2")
        # WITHIN 0.5 秒轮询，便于尽快捕获安装程序等短生命周期进程
        query = "SELECT * FROM __InstanceCreationEvent WITHIN 0.5 WHERE TargetInstance ISA 'Win32_Process'"
        watcher = swbem.ExecNotificationQuery(query)
    except Exception as e:
        _guard_log("WMI 初始化失败: %s" % e, is_error=True)
        if stop_event is None:
            raise
        return

    _guard_log("守护已启动，WMI 监听中（非白名单进程将被拦截）")
    # 服务启动时清空上次可能残留的待处理/结果文件，避免弹窗针对已失效的 pid
    try:
        PENDING_CHOICE_FILE.unlink(missing_ok=True)
        CHOICE_RESULT_FILE.unlink(missing_ok=True)
    except Exception:
        pass

    mode_hint = " [仅监控模式，不终止进程]" if monitor_only else ""
    if verbose:
        mode_hint += " [详细模式：显示每个新进程]"
    print("进程白名单守护已启动。仅允许白名单内进程运行。" + mode_hint)

    # 待用户选择的进程队列（不阻塞主循环，可同时挂起多个并依次弹窗）
    pending_choices = {}
    current_dialog_pid = None
    current_dialog_time = None

    while stop_event is None or not stop_event.is_set():
        try:
            # 先处理已有结果和超时，并写出下一个待弹窗；主循环不再阻塞在“等用户点弹窗”
            current_dialog_pid, current_dialog_time = _check_pending_results(
                config, pending_choices, current_dialog_pid, current_dialog_time, stop_event
            )
            config = load_config()

            event = watcher.NextEvent(1000)
            if event is None:
                continue
            target = event.TargetInstance
            pid = int(target.ProcessId)
            name = str(getattr(target, "Name", None) or "").strip()
            path = str(getattr(target, "ExecutablePath", None) or "").strip()
            command_line = str(getattr(target, "CommandLine", None) or "").strip()

            if delay_ms:
                time.sleep(delay_ms / 1000.0)

            # 本守护自己的弹窗/助手进程一律放行，避免把 python.exe 弹窗挂起
            if _is_guard_own_process(path, command_line):
                if verbose:
                    print(f"[放行-本程序] PID={pid} | {path or name}")
                continue
            allowed = is_allowed(path, name, config)
            if verbose:
                display = path or name or "(无路径)"
                status = "放行" if allowed else "拦截"
                print(f"[{status}] PID={pid} | {display}")

            if allowed:
                continue
            if monitor_only:
                msg = f"[仅监控] 将拦截 PID={pid} | {path or name}"
                print(msg)
                log_blocked(config, pid, path, name)
                continue
            # 第一时间挂起进程
            suspend_process(pid)
            if is_in_silent_block(path, name):
                if terminate_process(pid):
                    log_blocked(config, pid, path, name)
                continue
            # 加入待处理队列并触发一次“写出当前待弹窗”（不阻塞）
            if not config.get("show_block_popup"):
                _apply_choice(config, pid, path, name, CHOICE_BLOCK_SILENT)
                continue
            pending_choices[pid] = {
                "path": path,
                "name": name,
                "added_at": time.time(),
                "description": _get_file_description(path) if path else "",
            }
            current_dialog_pid, current_dialog_time = _ensure_one_pending_dialog(
                pending_choices, current_dialog_pid, current_dialog_time, config, stop_event
            )
        except com_error as e:
            # WMI 无事件时超时会抛错，错误码可能是 -2147217406 或子错误 -2147209215（已超时）
            err = getattr(e, "args", None) or ()
            if err and len(err) >= 3 and err[2]:
                sub = err[2]
                if isinstance(sub, tuple) and len(sub) >= 6 and sub[5] == -2147209215:
                    continue  # 已超时
            if err and len(err) and err[0] == -2147217406:
                continue
            raise
        except Exception as e:
            _guard_log("循环异常: %s" % e, is_error=True)
            print(f"Error: {e}", file=sys.stderr)
            time.sleep(1)


if __name__ == "__main__":
    monitor_only = "--monitor-only" in sys.argv or "-m" in sys.argv
    verbose = "--verbose" in sys.argv or "-v" in sys.argv
    run_guard(monitor_only=monitor_only, verbose=verbose)
