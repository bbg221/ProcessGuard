# 进程白名单守护 (ProcessGuard)

开机自启的 Windows 服务，监控全系统进程创建，**只允许白名单内的程序运行**，其余进程会被立即结束。适合电脑借给他人使用时，防止误装或误运行流氓软件。

## 功能说明

- 使用 WMI 监听“进程创建”事件，新进程启动后立刻判断是否在白名单内。
- 白名单支持：**路径前缀**（如 `C:\Program Files\`）、**精确路径**、以及可选的**仅进程名**。
- 不在白名单内的进程会被终止，并可选记录到 `blocked.log`。
- 可以前台运行（测试用）或安装为 **Windows 服务**，开机自动启动。

## 环境要求

- Windows 10/11
- Python 3.7+
- **必须以管理员权限运行**（否则无法结束其他进程）

## 打包成 exe（发给别人直接用）

无需对方安装 Python，将整个目录发给对方即可：

1. 本机先安装依赖并安装 PyInstaller：`pip install -r requirements.txt` 与 `pip install pyinstaller`
2. 双击运行 **`build.bat`**（或在项目目录执行 `pyinstaller ProcessGuard.spec`）
3. 打包完成后得到 **`dist\ProcessGuard`** 文件夹，内含：
   - **ProcessGuardService.exe** — 以管理员身份**直接双击运行**即可安装为开机自启服务（会顺带注册弹窗助手开机启动），无需带参数
   - **UninstallService.exe** — 以管理员身份**直接双击运行**即可卸载服务（会顺带取消弹窗助手开机启动），无需带参数
   - **ProcessGuard.exe** — 前台运行守护（测试用）
   - **choice_dialog.exe**、**session_helper.exe** — 拦截弹窗与登录后助手（安装服务时已自动加入开机启动，无需单独运行）
4. 将 **整个 `ProcessGuard` 文件夹**复制给他人；对方**以管理员身份**运行 **ProcessGuardService.exe**（双击或右键“以管理员身份运行”），即可完成服务安装并注册弹窗助手，重启后生效。首次运行会在同目录下生成 **config** 与 **logs**，默认系统白名单与用户白名单已内置，无需再配。

## 安装与运行

### 1. 安装 Python 依赖

```bash
pip install -r requirements.txt
```

### 2. 前台运行（测试）

以**管理员身份**打开命令提示符或 PowerShell，进入项目目录后执行：

```bash
python process_guard.py
```

确认行为符合预期后，再安装为服务。

### 3. 安装为开机启动服务

1. **以管理员身份**运行 `install_service.bat`。
2. 安装完成后，可运行 `start_service.bat` 启动服务，或执行：
  ```bash
   net start ProcessGuard
  ```
3. 服务会随系统启动自动运行；无需再手动开命令行。

### 4. 停止与卸载服务

- 停止：`net stop ProcessGuard` 或先停止再运行 `uninstall_service.bat`。
- 卸载：以管理员身份运行 `uninstall_service.bat`；若使用打包后的 **dist\ProcessGuard** 目录，直接以管理员身份运行 **UninstallService.exe** 即可卸载。

### 5. 服务开机自动启动

安装时已使用 `--startup=auto`，重启后服务会自动运行。若你之前安装时未带此参数，可**以管理员**执行一次：
```bat
sc config ProcessGuard start= auto
```
然后重启或执行 `net start ProcessGuard`。可通过 `check_service.bat` 查看服务是否在运行；运行日志见 `logs/guard.log`（有「守护已启动」即表示在监听，异常也会记入该文件）。

**若安装后重启服务仍不运行**：安装时会在 **ProcessGuard 同目录**下生成 `config` 与 `logs`（与 exe 同级）。请先确认：
- 安装后该目录下是否已有 `config` 文件夹（有则说明安装步骤已执行成功）。
- 以管理员在 exe 所在目录执行 `net start ProcessGuard`，看命令行报错。
- 查看同目录下 `logs\service_error.log` 是否有内容（服务启动异常时会写入）。
- 在「事件查看器」→ Windows 日志 → 应用程序 / 系统 中查看与 **ProcessGuard** 或 **进程白名单守护** 相关的错误。
- **ProcessGuard 文件夹请放在本地磁盘固定位置**，安装后不要移动或删除，否则重启后服务会因路径失效而无法启动。

### 6. 以服务运行时拦截弹窗

服务运行在 Windows Session 0，无法直接在用户桌面弹窗。安装服务时脚本会**自动添加「弹窗助手」到所有用户开机启动**（`session_helper.py`），用户**下次登录**后该助手会在后台运行，拦截时弹窗才会出现。**若安装时已经处于登录状态**，请任选其一使弹窗生效：
- **双击运行** `run_session_helper.bat`（推荐），或
- 在项目目录下执行 `pythonw session_helper.py`（无窗口），或
- 重新登录一次。

若仍不弹窗，请确认：1）`config/whitelist.json` 里 `show_block_popup` 为 `true`；2）该进程未在静默禁止列表 `config/silent_block.json` 中（在列表中则不会弹窗、直接结束）。

## 白名单配置

白名单分为**系统白名单**和**用户白名单**，进程只需匹配其中任一即可放行。系统白名单仅放行 Windows 及已知系统组件，**不再放行整盘 `C:\Program Files\`、`D:\Program Files\`**，因此若有人把程序放到 D:Program Files 等目录，将无法直接运行。

- `**config/whitelist_system.json**` — 系统进程白名单（路径前缀、精确路径、按名放行）。一般无需修改，仅放行 `C:\Windows\`、Windows Defender、系统应用等。
- `**config/whitelist.json**` — 用户进程白名单 + 运行选项。你在此**明确添加**的路径或进程名才会放行；弹窗里选「永久放行」也会写入此文件。

`whitelist.json` 中字段说明：


| 字段                       | 说明                                                  |
| ------------------------ | --------------------------------------------------- |
| `path_prefixes`          | 可执行文件路径以此列表中某一项**开头**即放行（不区分大小写）。                   |
| `path_exact`             | 可执行文件路径**完全匹配**列表中某一项即放行。                           |
| `process_names_only`     | 仅按进程名放行，不校验路径；慎用，易被冒充。                              |
| `block_delay_ms`         | 拦截前延迟毫秒数，一般填 0。                                     |
| `guard_password_md5`     | 放行密码的 MD5（32 位小写十六进制）。默认 `1` 的 MD5；修改后需重启服务生效。 |
| `log_blocked`            | 是否把被拦截的进程写入日志。                                      |
| `log_dir`                | 日志存放目录（相对项目根目录），默认 `logs`。                          |
| `log_file`               | 拦截日志文件名前缀，按日分割为 `blocked_YYYY-MM-DD.log`。           |
| `operation_log_max_days` | 日志保留天数，超过自动删除，默认 60（约 2 个月）。                        |
| `show_block_popup`       | 为 true 时，拦截后弹出四按钮选择。                                |


**拦截弹窗说明（四个按钮）：**

- **本次放行**：需输入**放行密码**，验证通过后仅这次不结束该进程，下次同路径再启动仍会弹窗。
- **永久放行**：需输入**放行密码**，验证通过后自动把该路径加入**用户白名单**并放行当前进程。
- **本次禁止**：无需密码，结束当前进程，下次同路径再启动仍会弹窗。
- **禁止放行**：无需密码，结束当前进程并加入静默禁止列表，以后同路径不再弹窗。

静默禁止列表保存在 `config/silent_block.json`。程序只会向该列表**添加**条目（选「禁止放行」时），**不会删除**；若要移除某条，需人工编辑该文件。

**日志说明：**

- 所有日志统一放在 `**logs/`** 目录下（可在 `log_dir` 中修改）。
- **拦截日志**：`logs/blocked_YYYY-MM-DD.log`，按日分割，记录被结束的进程。
- **操作日志**：`logs/operation_YYYY-MM-DD.log`，按日分割，记录人工操作（本次放行、永久放行、本次禁止、禁止放行）。
- 超过 `operation_log_max_days` 天（默认 60 天）的日志文件会自动删除。

**建议：**

- 系统白名单只放行 `C:\Windows\`、Windows Defender、系统应用等，**不放行**整盘 `C:\Program Files\` / `D:\Program Files\`，避免他人把程序放到这些目录即可运行。
- 需要放行的软件请**只**在用户白名单 `whitelist.json` 里添加：把安装目录加入 `path_prefixes`，或把主程序完整路径加入 `path_exact`。
- 若软件装在用户目录下（如 `C:\Users\你的用户名\AppData\Local\Programs\...`），在 `whitelist.json` 的 `path_prefixes` 中增加类似 `"C:\\Users\\你的用户名\\AppData\\Local\\Programs\\"`。
- 修改配置后，若以服务运行，需**重启服务**后生效：`net stop ProcessGuard` 再 `net start ProcessGuard`。

## 注意事项

1. **权限**：本程序需管理员/系统权限才能结束其他进程，安装与运行服务时都需管理员。
2. **白名单过严**：若把系统或常用软件路径漏掉，可能导致无法正常使用；被拦截的进程会出现在 `logs/blocked_*.log`，可根据日志调整白名单。
3. **放行密码**：默认 `1`，配置中存为 MD5（`guard_password_md5`）。修改密码：将新密码的 MD5 写入该字段（可用在线 MD5 工具或 `python -c "import hashlib; print(hashlib.md5('你的密码'.encode()).hexdigest())"`）。
4. **安装程序**：很多安装包会先启动一个“安装器”进程，若该安装器路径不在白名单内会被直接结束，从而无法安装新软件；这是预期行为。你本人需要装软件时，可临时停止服务或先把安装路径加入白名单。
5. **杀毒/安全软件**：部分安全软件会拦截或结束本程序，若遇冲突可在安全软件里对本程序目录加信任。

## 文件说明

- `process_guard.py` — 核心逻辑：加载白名单、WMI 监听、校验与终止进程。
- `choice_dialog.py` — 拦截时弹出的四按钮选择框（本次放行 / 永久放行 / 本次禁止 / 禁止放行）。
- `process_guard_service.py` — Windows 服务封装，供 `install_service.bat` 调用。
- `session_helper.py` — 用户会话内弹窗助手：随用户登录启动，在用户桌面会话中检测到拦截请求后拉起 `choice_dialog.py`，使以服务运行时也能弹窗。
- `install_session_helper.py` / `uninstall_session_helper.py` — 安装/卸载服务时由 ProcessGuardService.exe / UninstallService.exe 自动调用，用于把弹窗助手加入或移出「所有用户」开机启动。
- `config/whitelist_system.json` — 系统进程白名单（仅放行 Windows/系统组件，不放行整盘 Program Files）。
- `config/whitelist.json` — 用户进程白名单与运行选项（你明确添加的路径 + 弹窗/日志等配置）。
- `config/silent_block.json` — 静默禁止列表（选「禁止放行」时由程序添加；删除须人工编辑）。
- `install_service.bat` / `uninstall_service.bat` / `start_service.bat` — 以管理员运行，用于安装、卸载、启动服务（安装时会同时添加弹窗助手开机启动）。
- `run_session_helper.bat` — 双击即可在**当前会话**启动弹窗助手（安装后已登录时用，无需重启或重新登录）。
- `logs/` — 日志目录：`blocked_YYYY-MM-DD.log`（拦截记录）、`operation_YYYY-MM-DD.log`（人工操作记录），按日分割，默认保留 60 天。

## 许可证

仅供个人学习与自用，使用本程序造成的任何后果由使用者自行承担。