# 服务连接与启动流程

本页说明 Shizuku+ 如何启动其特权服务、如何处理连接错误，以及后台自启动系统会替你完成哪些工作。

---

## 通过无线 ADB 启动

在主界面点击 **Start（启动）** 会打开连接终端。整个流程分四个阶段：

### 1. 端口与接口解析

Shizuku+ 会按优先级自适应地解析可用的连接目标：

| 优先级 | 来源 | 说明 |
|--------|------|------|
| 1 | 系统属性（`adb_tcp_port`） | 无线调试已激活时由系统设置 |
| 2 | 自适应多接口探测（`127.0.0.1:5555`、`::1`、`wlan0`，再尝试上次/自定义端口） | `AdbPortProber` 以 150 ms 的快速超时并行探测候选的回环与本地网络地址 |
| 3 | mDNS 发现 | 无线调试开启时由设备广播（带 IPv6 zone 剥离与网络接口校验） |
| 4 | 上次保存的端口 | 来自最近一次成功连接的记忆值（使用前会先做实时校验） |

若以上全部不可用，则弹出发现对话框，等待系统广播端口。

### 自适应多接口与无 Wi-Fi 启动

Android 在蜂窝数据下会关闭 mDNS 广播，且部分 OEM 定制系统（MagicOS、HyperOS、OxygenOS）会把调试或配对守护进程绑定到网络接口 IP 而不是 `127.0.0.1`。Shizuku+ 通过自适应探测解决该问题：

- **自适应多接口探测：** `AdbPortProber` 枚举候选地址（`127.0.0.1`、IPv6 `::1`，以及 `wlan0` 等当前活动网卡 IP）并并行探测。只要有任一候选在 150 ms 内响应，Shizuku+ 就直接连接，不再等 mDNS。
- **在 5G / LTE / 离线状态下启动：** 只要 ADB 的 TCP/IP 模式在监听，回环探测即可瞬间连上，完全不需要 Wi-Fi。
- **本地 / 离线局域网重连：** `ReconnectTrigger` 不再要求公网连通性（`NET_CAPABILITY_INTERNET`），因此在私有或离线的开发 Wi-Fi 上也能无缝重连无线调试，同时仍遵守网络信任策略。

### 2. TCP 连接与一次授权

`AdbClient` 通过 TLS 建立连接。关键特性包括：

- **自适应连接故障转移：** `AdbStarter.connectAdaptive` 会在所有候选主机间动态尝试，遇拒绝则指数退避重试。
- **自适应 TLS 配对：** `AdbPairingClient` 在 TLS 握手期间动态探测候选接口地址，避免在配对绑定到接口 IP 的设备上出现配对超时。
- **只弹一次「允许 USB 调试吗？」：** 早期版本会在短超时后断开再重连，导致 `adbd` 为每次密钥请求排队弹出一个重复的授权对话框。现在 `AdbClient` 会保持 socket 连接打开（最长 5 分钟）等待用户确认，后台 worker 强制使用 `ExistingWorkPolicy.KEEP`，因此无人值守的设备不会被重复弹窗刷屏。
- **通知循环抑制：** 后台自动重连会在执行前校验 `WRITE_SECURE_SETTINGS` 是否已授予，从而抑制设备开机或切换网络期间的重复告警通知。

若开启了 **TCP 模式**且当前端口与已保存的 TCP 端口不一致，Shizuku+ 会先在当前端口连上，发出 `tcpip:<已保存端口>` 把 ADB 切换到持久 TCP 模式，然后才做主连接。

### 3. 启动服务

连接成功后，Shizuku+ 通过 ADB shell 通道执行 `libshizuku.so --apk=<path>`，从而启动特权进程 `shizuku_server`。

### 4. 等待 Binder

启动命令返回后，Shizuku+ 最多等待 **15 秒**让服务端 binder 完成注册。若 binder 未按时出现，它会静默重试一次（再等 15 秒），之后才弹出超时错误对话框。

成功时会显示已耗时（`Connected in 1.3s`），终端立即关闭并给出触感反馈。

---

## 连接终端

| 元素 | 行为 |
|------|------|
| **进度条** | 不确定进度；连接过程中可见，出错时隐藏 |
| **取消（Cancel）** | 任意时刻立即关闭终端 |
| **耗时** | 自动关闭前记录 `"Connected in X.Xs"` |
| **重试（Retry）** | 出现在每个错误对话框中；清空终端并从第 2 阶段重新开始 |
| **自动关闭** | binder 一确认就立刻关闭终端 —— 没有人造延迟 |

---

## 错误参考

| 错误 | 含义 | 恢复方式 |
|------|------|----------|
| **Can't connect to port**（无法连接到端口） | ADB 端口不可达 —— 常被防火墙、VPN 或广告拦截器阻断 | 在任何网络过滤类应用中将 Shizuku+ 加入白名单 |
| **Service did not start in time**（服务未及时启动） | 服务端已启动，但在总计 30 秒内（2 × 15 秒）未收到 binder | 确认无线调试仍处于开启状态；点重试 |
| **Please pair first**（请先配对） | 设备要求连接前先完成配对 | 在开发者选项中走一遍配对流程 |
| **Unable to generate key**（无法生成密钥） | 设备 KeyStore 已损坏 | 可能需要恢复出厂设置或做 OEM 特定修复 |
| **SSL handshake failed**（SSL 握手失败） | ADB 密钥已损坏 | 在对话框中点击「Go to Developer Options」，并重置 ADB 密钥 |
| **Root not granted**（未获得 root 授权） | root shell 不可用 | 在你的 root 管理器中给 Shizuku+ 授予 root |
| **Unexpected error**（意外错误） | 未分类的异常 | 查看终端日志了解详情；点重试 |

---

## 通过 PC 端 ADB 启动

对于无法使用无线 ADB 的设备（较旧的 Android，或你更愿意用电脑），可以用 PC 执行一次性的 `adb` 命令来启动 Shizuku+。设备每次重启后都需要重做一次 —— 不像无线 ADB 那样有持久配对。

1. **安装 platform-tools**：若电脑上还没有 `adb`（[Google 官方下载](https://developer.android.com/tools/releases/platform-tools)）。
2. **启用 USB 调试**：设置 → 关于手机 → 连点「版本号」7 次解锁开发者选项，然后 设置 → 开发者选项 → 开启 **USB 调试**。
3. **连接设备**：用 USB 线接入（在手机上接受「允许 USB 调试吗？」提示）；若设备已可通过 Wi-Fi 访问，也可用 `adb connect <设备IP>:<端口>`。
4. **取得适用于你这次安装的确切命令**：打开 Shizuku+ → 「Start via ADB」卡片 → **View command**。该路径与你具体的设备/安装相关，请从那里复制，不要手敲。
5. **在电脑终端中运行**：`adb shell <你复制的路径>`。

若 `adb devices` 看不到手机：可能 USB 调试提示未被接受，或你用了错误的 USB 线/端口（有些线只能充电）。若命令执行了但应用内毫无反应，请参考上面的[错误参考](#错误参考) —— 同样的故障模式都适用。

---

## 通过 Root 启动

当上次使用的启动方式是 root 时，Shizuku+ 完全跳过 ADB：

1. 通过 `libsu` 获取 root shell。
2. 以 root 身份执行 `libshizuku.so --apk=<path>`。
3. 等待 binder（与 ADB 路径相同的 15 秒 × 2 逻辑）。

root 路径的进度提示、取消与重试行为与 ADB 路径一致。

---

## 后台自启动（开机与看门狗）

### 开机时

`BootCompleteReceiver` 会在 `BOOT_COMPLETED`、`LOCKED_BOOT_COMPLETED`、`MY_PACKAGE_REPLACED` 以及 HTC/小米的快速开机广播上触发。

它读取上次的启动方式并分派：

- **ADB：** 通过 WorkManager 将 `AdbStartWorker` 入队（可选 Wi-Fi 约束）。
- **Root：** 直接执行 `ShizukuReceiverStarter.rootStart()`。

### AdbStartWorker 的端口解析

该 worker 使用与交互式启动相同的优先级顺序，只多一条：在发起 mDNS 发现之前，会先把**上次保存的端口**当作快速通道试一次。在端口跨重启稳定的设备上，这能让后台启动明显更快。

```
1. 系统属性端口  → 立即连接
2. 回环探测      → 立即连接（127.0.0.1:5555 / 上次端口 / 自定义端口）
3. 上次保存端口  → 立即连接（快速通道，无需发现）
4. mDNS 发现     → 最多等 15 秒，等设备广播端口
```

**蜂窝 / 5G 自动重连：** 以前只要 Wi-Fi 关闭，后台重连就会拒绝执行，因为 worker 的 Wi-Fi 约束（`EnvironmentUtils.isWifiRequired()`）是无条件生效的。现在在以下情况下它返回 `false` —— 即 Wi-Fi *不再*是必需的：TCP 模式开启时、`adb_tcp_port` 已设置时，或回环探测发现 `5555`/上次端口已在监听时。因此只要 ADB TCP/IP 处于活动状态，即使重启后只有蜂窝数据、附近没有 Wi-Fi，服务也会自动重连。

### 看门狗

在设置中开启后，`WatchdogService` 作为前台服务运行，并监听 `ShizukuStateMachine` 的状态流。当状态变为 `CRASHED` 时：

- 等待指数退避冷却（`5 秒 → 10 秒 → 20 秒 … → 上限 5 分钟`）。
- 调用 `ShizukuReceiverStarter.start()` 重新拉起服务。
- 服务确认运行后重置崩溃计数。
- 显示崩溃通知，内含「了解更多」与「关闭告警」的链接。崩溃告警严格限流，冷却 60 秒（`CRASH_NOTIFICATION_COOLDOWN_MS`），带 `setOnlyAlertOnce(true)` 标记，降级为低优先级静默通知，并可在 **设置 → 启动与行为 → 看门狗崩溃告警** 中彻底关闭。

### 通知防疲劳与信息过载保护

所有后台服务通知、自动重连警告、下载器进度条与配对提示都强制启用防疲劳保护：

- **限流与冷却：** 错误通知（`ERROR_NOTIFICATION_COOLDOWN_MS`）与崩溃告警至少 60 秒冷却，避免重启或网络重连期间的「嗡鸣循环」。
- **静默告警通道：** 通知发布在低优先级或静默通道（`setSilent(true)` / `setOnlyAlertOnce(true)`），避免重复的悬浮弹窗与声音轰炸。
- **用户可控：** **设置 → 启动与行为** 中有独立开关，可按个人偏好开启或关闭看门狗崩溃告警。

之所以存在两个相互独立的层次，纯粹是因为它们失败的场景不同，且各自能补上对方覆盖不到的缺口：

| 层次 | 间隔 | 能捕获的情况 |
|------|------|--------------|
| `WatchdogService` | 连续（状态流监听） | Shizuku 正常崩溃时的进程内快速恢复 |
| `WatchdogWorker`（WorkManager） | 每 2 小时 | 当 OS 只杀掉了*该服务*、但应用进程仍存活时，重启 `WatchdogService` |
| `WatchdogAlarmReceiver`（`AlarmManager`） | 每 15 分钟 | 当*整个应用进程*被杀掉时重启一切 —— 这一情形上面两者都无法自检，因为它们都运行在被杀掉的进程内 |

第三层之所以存在，是因为部分 OEM 的电池管理（最典型的是三星 One UI 的「休眠应用」冻结器）不只是杀服务 —— 它们会在锁屏时冻结或杀掉*整个进程*，连看门狗一起（#415、#417）。一个已经死掉或被冻结的进程无法察觉自己的死亡。`AlarmManager` 的闹钟由系统自身（`system_server`）派发，因此即使前一个进程根本没机会运行，闹钟也能冷启动一个新进程去检查 Shizuku。紧凑时序需要 `SCHEDULE_EXACT_ALARM` 权限；若你拒绝授予（或你的 OEM 限制该权限），Shizuku+ 会自动回退为不精确唤醒 —— 参见[权限](Permissions#精确闹钟schedule_exact_alarm)。

这是一种缓解，而非彻底修复 —— 如果你的 OEM 冻结器足够激进，应用完全休眠时恢复仍可能被延迟最多一个闹钟间隔。若你使用三星设备，手动在 **设置 → 电池 → 后台使用限制 → 休眠应用** 中将 Shizuku+ 排除，仍是效果最可靠的做法。

---

## 活动日志

每次服务启动与看门狗重启都会记入活动日志（设置 → 活动日志）：

| 事件 | 日志条目 |
|------|----------|
| 交互式 ADB 启动 | `Service started via ADB on port <N>` |
| 交互式 root 启动 | `Service started via root` |
| 后台 worker 启动 | `Service started via background ADB worker on port <N>` |
| 看门狗重启 | `Watchdog: restarting after crash #<N>` |

---

## 端口记忆

每次 ADB 连接成功后，Shizuku+ 会把端口保存到 SharedPreferences（`last_adb_port`）。该端口在三处作为兜底：

- 交互式启动（主界面 Start 按钮）
- `AdbStartWorker` 后台启动
- mDNS 发现对话框（若保存的端口仍有效，对话框立即解析完成）

保存的端口在每次成功连接后更新，因此始终反映最近一次可用的配置。
