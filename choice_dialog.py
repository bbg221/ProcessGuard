# -*- coding: utf-8 -*-
"""拦截时弹出的四按钮选择框（本次放行 / 永久放行 / 本次禁止 / 禁止放行）。本次放行、永久放行需输入密码。"""
import hashlib
import json
import sys
from pathlib import Path

if getattr(sys, "frozen", False):
    ROOT = Path(sys.executable).resolve().parent
else:
    ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config" / "whitelist.json"
PENDING_FILE = ROOT / "config" / "pending_choice.json"
RESULT_FILE = ROOT / "config" / "choice_result.json"

DEFAULT_PASSWORD_MD5 = "c4ca4238a0b923820dcc509a6f75849b"  # 1


def get_password_md5():
    """从用户配置读取密码 MD5，无则返回默认密码「1」的 MD5。"""
    if not CONFIG_PATH.exists():
        return DEFAULT_PASSWORD_MD5
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return (cfg.get("guard_password_md5") or "").strip().lower() or DEFAULT_PASSWORD_MD5
    except Exception:
        return DEFAULT_PASSWORD_MD5


def ask_password_and_verify(root):
    """弹出密码输入框，验证通过返回 True，否则返回 False。"""
    import tkinter as tk
    from tkinter import simpledialog, messagebox
    pwd = simpledialog.askstring("放行需验证", "请输入放行密码：", show="*", parent=root)
    if pwd is None:
        return False
    md5 = hashlib.md5(pwd.encode("utf-8")).hexdigest().lower()
    if md5 != get_password_md5():
        messagebox.showerror("错误", "密码错误", parent=root)
        return False
    return True


def main():
    if not PENDING_FILE.exists():
        return
    try:
        with open(PENDING_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        PENDING_FILE.unlink(missing_ok=True)  # 读完后立即删除，避免长期留在 config 下
    except Exception:
        return
    pid = data.get("pid", 0)
    path = data.get("path", "") or "(无路径)"
    name = data.get("name", "") or "(未知)"
    description = (data.get("description") or "").strip()

    try:
        import tkinter as tk
        from tkinter import messagebox
    except ImportError:
        return

    choice_holder = [None]

    def set_choice(c):
        choice_holder[0] = c
        try:
            RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(RESULT_FILE, "w", encoding="utf-8") as f:
                json.dump({"pid": pid, "choice": c}, f, ensure_ascii=False)
        except Exception:
            pass
        root.quit()
        root.destroy()

    def on_allow_once():
        if ask_password_and_verify(root):
            set_choice("allow_once")

    def on_allow_permanent():
        if ask_password_and_verify(root):
            set_choice("allow_permanent")

    root = tk.Tk()
    root.title("进程白名单守护 - 已拦截")
    root.resizable(True, True)
    root.minsize(420, 200)
    root.attributes("-topmost", True)  # 置顶显示，不被其他窗口遮挡
    root.lift()
    root.focus_force()
    # 用户点关闭窗口（X）只按「本次禁止」，不加入静默列表；只有点「禁止放行」按钮才加入
    root.protocol("WM_DELETE_WINDOW", lambda: set_choice("block_once"))

    msg = f"已拦截进程\n\nPID: {pid}\n路径: {path}\n进程名: {name}"
    lb = tk.Label(root, text=msg, justify=tk.LEFT, font=("Microsoft YaHei UI", 10))
    lb.pack(pady=12, padx=12, anchor=tk.W)
    if description:
        desc_text = "说明: " + description
        lb_desc = tk.Label(root, text=desc_text, justify=tk.LEFT, font=("Microsoft YaHei UI", 9), fg="gray")
        lb_desc.pack(pady=(0, 8), padx=12, anchor=tk.W)

    btn_frame = tk.Frame(root)
    btn_frame.pack(pady=8, padx=12)

    tk.Button(btn_frame, text="本次放行", width=10, command=on_allow_once).pack(side=tk.LEFT, padx=4)
    tk.Button(btn_frame, text="永久放行", width=10, command=on_allow_permanent).pack(side=tk.LEFT, padx=4)
    tk.Button(btn_frame, text="本次禁止", width=10, command=lambda: set_choice("block_once")).pack(side=tk.LEFT, padx=4)
    tk.Button(btn_frame, text="禁止放行", width=10, command=lambda: set_choice("block_silent")).pack(side=tk.LEFT, padx=4)

    root.mainloop()

    if choice_holder[0] is None:
        try:
            RESULT_FILE.parent.mkdir(parents=True, exist_ok=True)
            with open(RESULT_FILE, "w", encoding="utf-8") as f:
                json.dump({"pid": pid, "choice": "block_once"}, f, ensure_ascii=False)
        except Exception:
            pass


if __name__ == "__main__":
    main()
