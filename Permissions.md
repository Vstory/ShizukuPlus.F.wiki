# Shizuku+ 申请的权限，以及为什么需要

Shizuku+ 申请的权限比原版 Shizuku 多，因为它做的事比原版多 —— 下面每一条都对应真实功能，而每个功能都可以在 **设置 → Plus 功能** 中关掉（于是也就不再需要它依赖的权限）。

之所以写这一页，是因为我们认为「授予此权限」永远不该是盲信。如果你在这里发现某个权限似乎没有说明，[请开一个 issue](https://github.com/thejaustin/ShizukuPlus/issues/new) —— 那是本页的 bug，不该就这么接受。

---

## 运行时权限（会弹框请求你授予）

### 通知（`POST_NOTIFICATIONS`）

用于常驻的「Shizuku+ 正在运行」状态通知、看门狗崩溃告警，以及更新进度通知。拒绝它不会让服务停止 —— 你只是看不到状态/崩溃通知。见[服务连接与启动流程](Service-Connection)。

### 附近的 Wi-Fi 设备（`NEARBY_WIFI_DEVICES`）

Android 要求该权限才能做 mDNS 扫描，以自动发现无线调试端口，让你不必手动输入 IP/端口。声明为 `neverForLocation` —— Shizuku+ 绝不会通过该权限读取你的物理位置，只用于本地网络服务发现。

### 本地网络保护（`ACCESS_LOCAL_NETWORK`、`USE_LOOPBACK_INTERFACE`）

Android 16+ 把所有回环（`127.0.0.1`）流量与本地 mDNS 发现都放在这两个权限之后。没有它们，无线调试发现与 ADB 配对/连接握手根本无法触达设备 —— 在新版 Android 上这不是可选管道，没有它连接就是不工作。

### 忽略电池优化（`REQUEST_IGNORE_BATTERY_OPTIMIZATIONS`）

只*请求*系统对话框，让你把 Shizuku+ 从 Doze/应用待机对后台服务的清理中豁免。是否授予由你决定；拒绝只是意味着服务在后台更容易被杀（由[看门狗](Service-Connection#看门狗)缓解）。

### 安装未知应用（`REQUEST_INSTALL_PACKAGES`）

应用内更新器需要它来直接安装下载好的 APK，也供 [兼容中心](Root-Compatibility-Hub) 的配套应用安装器使用，避免每次都把你弹到独立的安装流程里。

### 精确闹钟（`SCHEDULE_EXACT_ALARM`）

**新增。** 用于[服务连接与启动流程 § 看门狗](Service-Connection#看门狗)中描述的外部看门狗重新武装 —— 一个计划闹钟，即使三星「休眠应用」冻结器（或类似的 OEM 电池杀手）冻结了*整个*应用进程，它也能重启服务，因为闹钟由系统派发，而不是由我们进程内运行的任何东西派发。这是尽力而为的机制：它是可在运行时被撤销的权限，若你拒绝（或你的 OEM 限制它），Shizuku+ 会自动回退为不精确唤醒，而不是直接失败。

---

## 安装时权限（自动授予，无弹框）

这些不显示权限对话框 —— Android 在安装时就授予，因为它们属于「普通」保护级别，但我们仍认为你该知道它们存在以及原因。

| 权限 | 原因 |
|---|---|
| `RECEIVE_BOOT_COMPLETED` | 若你开启了**开机启动**，用于重启后恢复服务与看门狗。 |
| `FOREGROUND_SERVICE`、`FOREGROUND_SERVICE_SPECIAL_USE`、`FOREGROUND_SERVICE_CONNECTED_DEVICE`、`FOREGROUND_SERVICE_DATA_SYNC` | Android 14+ 要求每个前台服务声明它做哪一类前台工作。这些分别覆盖看门狗服务、ADB 配对服务与后台同步工作。 |
| `INTERNET`、`ACCESS_NETWORK_STATE`、`ACCESS_WIFI_STATE`、`CHANGE_WIFI_MULTICAST_STATE` | 更新检查（GitHub Releases），以及无线调试发现背后的 mDNS/组播 socket 工作。Shizuku+ 不会把你的数据发到除 GitHub release API 与你本机局域网以外的任何地方 —— 完整架构见 [Shizuku 与 Shizuku+ 对比](Shizuku-vs-Shizuku+)。 |
| `QUERY_ALL_PACKAGES` | 活动日志、应用管理与权限授予界面需要列出已安装应用 —— 没有它我们只能看到显式声明了匹配 intent-filter 的应用。 |
| `DOWNLOAD_WITHOUT_NOTIFICATION` | 让应用内更新器管理自己的进度通知，而不是用 `DownloadManager` 的默认通知。 |

---

## 特权/受保护权限（需要 ADB、root 或设备所有者）

这些不是向*你*申请的 —— 而是 Shizuku+ 向*自己*申请，经由它通过 ADB、root 或 [Dhizuku 模式](Dhizuku-Mode)启动的特权进程。这正是 Shizuku 的意义所在：让普通应用获得本需 root 的 API 访问权。

### `WRITE_SECURE_SETTINGS`

整个项目存在的核心特权权限。特权进程跑起来后，被你授权的应用（通过授权提示 —— 见[服务连接](Service-Connection)）可通过 Shizuku+ 的 API 使用它，例如修改系统设置、管理应用权限等 —— 始终由你的按应用授权中介，绝不会静默发生。

### `PACKAGE_USAGE_STATS`

支撑 [Root 兼容中心](Root-Compatibility-Hub) 中与应用使用情况相关的功能（例如标记近期未被授予 root/Shizuku 访问的应用）以及部分深度进程控制功能。声明为 `tools:ignore="ProtectedPermissions"`，因为它是一个清单无法自行授予的受保护权限 —— 只有当 Shizuku+ 的特权进程通过 `appops`/`pm grant` 授予它之后才可用，这与对任何感知 Shizuku 的应用的处理方式相同。

### `af.shizuku.plus.permission.MANAGER`（签名级，自行声明）

Shizuku+ 管理器应用与它自己的特权服务进程之间的私有通道。签名级意味着只有用同一密钥签名的应用（即 Shizuku+ 自身）才能使用它 —— 任何其他应用都无法冒充管理器。按 `applicationId` 划分作用域（Plus 与 Drop-In 构建），因此两个变体可并存安装而不发生权限组冲突（#316）。

### `moe.shizuku.manager.permission.API_V23`

兼容性权限，让基于原版 Shizuku API（早于 `af.shizuku.plus` 命名空间）构建的应用能透明地与 Shizuku+ 通信。正是它让「与现有支持 Shizuku 的应用 100% 兼容」（见[主页](Home)）成为事实而非口号。

---

## 🔒 权限持久化保证

在较早版本的 Shizuku 中，权限变更会在内存中批量处理，延迟 10 秒才写入磁盘。如果服务在这段时间内停止、崩溃或因重启被杀，最近的权限授予或撤销就会丢失。

Shizuku+ 实现了加固的持久化模型：

* **立即写盘：** 授予、撤销与移除均被序列化并立即派发到磁盘。
* **有界退出刷盘：** 在服务关闭或意外崩溃时，服务端会在专用线程上把待写数据刷盘，严格限制在 2 秒内完成后再退出。
* **完整性校验与指数退避：** 配置写入会校验原子文件描述符与字节长度，失败时自动以指数退避（1s、2s、4s、8s、10s）重试，防止权限状态丢失。

---

## Shizuku+ 刻意**不**申请的权限

如果你在对比清单：没有 `ACCESS_FINE_LOCATION`/`ACCESS_COARSE_LOCATION`（上面的 Wi-Fi/附近设备权限明确是 `neverForLocation`），没有 `READ_CONTACTS`/`READ_SMS`/`READ_CALL_LOG` 或其他个人数据权限，没有广告 ID，除崩溃上报（Sentry —— 它发什么、不发什么见[知识库](ShizukuPlus-Knowledgebase)）之外没有分析 SDK。若未来某功能需要触及这一领域，会在发布**之前**（而非之后）在此记录。
