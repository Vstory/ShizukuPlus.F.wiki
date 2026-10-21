# Root 兼容中心（SU 桥）

有些应用只懂老一套要权限的方式 —— 执行 `su` 二进制 —— 完全不知道 Shizuku 是什么。**Root 兼容中心**（又名 **SU 桥**）就是填这道缝的：Shizuku+ 会写出一个小巧的 `su` 包装脚本，把那些旧式 `su` 调用改道走 Shizuku 的提权服务。你把应用里的 *自定义 su 路径* 指向该脚本，应用就获得了 root 式的访问能力，而你的设备并未 root。

> 在应用内的 **Root 兼容** / **SU 桥** 中打开。

## 它是什么（以及不是什么）

- ✅ 它让支持 **自定义 su / 二进制路径** 的应用（ZArchiver、FV 文件浏览器、MiXplorer、Solid Explorer、许多备份工具等）通过 Shizuku+ 执行特权命令。
- ❌ 它**不等同于** **存储桥（Storage Bridge）**。存储桥授予的是特权*文件访问*（例如在 Android 16+/One UI 8 上读取 `/Android/data`，系统本来会锁死该目录）。它**不能**满足应用的「root 是否可用？」检测 —— 像 Neo Backup 这种会去探测 `su` 的应用，只开存储桥时依然会报「无 root」。这类应用请用下面的 SU 桥。
- ❌ **没有**自定义 su 路径设置、且必须*真* root 的应用，通常无法由该桥服务（见「限制」）。

## 前提条件

1. **先导出 Shizuku 文件。** 在**主页**使用导出操作选一个文件夹。这一步才会把 `su` 包装脚本写到磁盘，并确定你要使用的路径。在此之前，SU 桥界面会显示*「No SU path set. Export Shizuku files first from the Home screen.」*（未设置 SU 路径，请先从主页导出 Shizuku 文件）。
2. 一个以任意模式（Root、ADB/无线，或 Dhizuku）正常工作的 Shizuku+ 服务 —— 见下方关于模式的说明。

## 配置（手动 —— 任何模式都可用）

1. 在主页**导出 Shizuku 文件**（一次即可）。
2. 打开 **Root 兼容中心**，点 **复制路径** —— 这会复制已导出 `su` 脚本的完整路径（例如 `/storage/emulated/0/<你的导出文件夹>/su`）。确切路径取决于你选择的文件夹，因此务必从这里复制，不要靠猜。
3. 在目标应用中找到 **「SU 路径」**、**「二进制路径」** 或 **「自定义 su」** 设置项，把复制的路径粘贴进去。
4. 让应用重新检测 root。此时应当成功。

> ⚠️ **该应用必须先在 Shizuku+ 中被授权。** 桥以*调用方*应用的身份认证，因此该应用必须已持有 Shizuku+ 权限（打开 Shizuku+，在已授权应用列表中授予）。若未授权，桥会拒绝请求。**需要 r2149+** —— 更早的构建把身份写错了，桥只对 Shizuku+ 自身生效，对 Swift Backup 这类第三方应用从来无效。
>
> 若仍检测不到 root，可能是该应用试图直接从共享存储*执行* `su` 文件，而共享存储通常以 `noexec` 挂载。若应用提供可执行位置的选项，就指向一份可执行位置的副本；或改用通过 `sh` 调用该路径的应用。

## 配置（自动 —— 仅 root 模式）

若 Shizuku+ 运行在 **Root 模式**，中心会显示建议/已检测到的应用，并提供 **Magic Setup** / **Setup All** 按钮，自动把路径写进各受支持应用的配置。该自动化仅限 root —— *「Magic Setup requires Shizuku in Root mode.」*（Magic Setup 要求 Shizuku 处于 Root 模式）。在 **ADB/无线** 或 **Dhizuku** 模式下，请用手动步骤（中心会提示 *「Manual setup required in ADB mode」*，即 ADB 模式下需手动配置）。

## 各应用说明

该设置的名称与位置因应用而异 —— 可在应用设置中找以下几项之一：**SU Path**、**Binary Path**、**Custom su binary**、**Root** ▸ *（高级）*。几个例子：

- **ZArchiver** —— 设置 ▸ *use custom su path* → 粘贴导出的 `su` 路径。
- **FV 文件浏览器** —— 设置 ▸ Root ▸ custom su → 粘贴路径。
- 设好路径后，把应用的 root 选项关掉再打开（或重启应用），让它重新探测。

## 命令翻译层（幕后发生了什么）

SU 桥并不只是一个以 ADB 权限把命令抛出去的 `su` 垫片 —— Shizuku+ 会**拦截**流经它的命令，并在 shell UID（2000）实际有权完成工作时，把命令改写为真实的 Android 框架调用。root 应用以为自己是在和 `su` 对话，实际上底层拿到的是真实操作。只有当命令确实需要 uid 0 时，Shizuku+ 才回退为*模拟*成功，以免应用崩溃。

任何被拦截的命令只有两种结果：

- **真实改道** —— 命令被翻译成 shell UID 能执行的框架操作，并真实生效。
- **幽灵化（模拟成功）** —— 命令需要没有任何框架 API 能提供的真 root（uid 0），于是 Shizuku+ 返回成功退出码但什么也不做，让应用继续运行而不是报错。

### 真正被翻译的命令

| 应用执行的命令 | Shizuku+ 实际做的事 |
| --- | --- |
| `iptables … --uid-owner <uid>`（按应用防火墙） | 为该 UID 施加实时的 **NetworkPolicy** 封禁 —— `INetworkPolicyManager.setUidPolicy`（拒绝计费后台）**外加**一条 `cmd netpolicy` 数据节省黑名单条目。两层叠加，无论系统认哪一层，封禁都能生效。删除规则（`-D`）会撤销它。 |
| `resetprop <name>` / `resetprop <name> <value>` | 通过 `SystemProperties.get`/`set` 读写**真实**系统属性。 |
| `chmod` / `chown` | 先**真实**执行；只有文件系统拒绝（真正属于 root 的路径）时才回退为模拟成功。 |
| build.prop 写入 | 改道到 `/data/local/tmp/shizuku_proxy` 下用户可写的影子副本 —— 折腾党可以免 root 编辑「系统」属性，而不碰真实的只读 `build.prop`。 |
| `busybox <applet> …`、`toybox <applet> …`、`toolbox <applet> …` | **拆开**多合一包装器，让 applet（如 `mount`、`iptables`、`chmod`）命中与直接调用时相同的拦截钩子。 |

### 被幽灵化的命令（模拟成功）

这些确实需要 uid 0，而任何 shell 级框架 API 都不提供，因此返回假成功以保应用存活：

- `insmod` / `rmmod` —— 内核模块加载/卸载
- 针对 `/dev/block/…` 的 `dd` —— 分区刷写
- `reboot`、recovery、soft-reboot —— 电源/重启命令
- 模拟可写 `/system` 的 OverlayFS 挂载
- `chattr +i` 及类似的不可变标志操作

> 由于这种分层，应用可以通过 SU 桥真实地封禁另一个应用的数据（真实 NetworkPolicy），而指向同一座桥的 ROM 刷写器则*看起来*成功、实际安全地什么也没做。

## 免 root 桥与模拟开关

命令翻译行为由 **设置 ▸ Root 集成** 中的分项开关控制（按可折叠类别分组）。它们分两类：

**免 root 桥** —— 真实做事（shell UID 允许的前提下）：

- **build.prop 重定向** —— 把 `build.prop` 影子复制到可写路径，并把写入重定向到那里。
- **自动授予**（`root_auto_grant`）—— 自动批准来自已授权应用的桥请求。
- **Root 文件拦截器** —— 把特权文件操作改走框架。

**模拟与伪装** —— 对真正需要 root 的操作返回假成功（除非某应用需要，否则保持关闭）：

- **防火墙成功模拟** —— 仅在真实 NetworkPolicy 封禁无法施加时，伪造 `iptables` 成功。
- **Magisk 伪装** —— 应答 Magisk/`su` 存在性探测，让应用以为 root 可用。
- **BusyBox 伪装** —— 对会检查 BusyBox 的应用报告已安装。
- **OverlayFS 系统幽灵化** *（实验性）* —— 模拟可写 `/system`。
- **内核驱动幽灵化** —— 伪造 `insmod`/`rmmod`。
- **分区刷写幽灵化** —— 伪造对 `/dev/block/` 的 `dd`。
- **电源状态幽灵化** —— 吞掉 `reboot`/recovery 命令，防止行为异常的应用重启设备。
- **隐身模式** —— 向会审视运行环境的应用隐藏 Shizuku+/ADB 痕迹。

> ⚠️ 幽灵化开关只是让 root 应用*以为*操作成功了。用它们来阻止崩溃，而不是用来完成物理上必须 root 的事 —— 刷写或模块加载不会真的发生。

## 限制

- 硬编码 `/system/bin/su`（或类似路径）且**没有**覆盖设置的应用无法指向该桥 —— 它们需要真 root，或原生支持 Shizuku。
- 该桥运行在 Shizuku 的权限级别，即 **shell/ADB（uid 2000）**，而非完整 root。在 shell UID 足够的地方，命令会*真实*翻译为框架操作（见上方[命令翻译层](#命令翻译层幕后发生了什么)）。真正需要 uid 0 的命令要么被幽灵化（模拟成功），要么失败 —— 这是底层权限的限制，而不是桥的问题。
- 对于*直接*支持 Shizuku 的应用（许多现代应用都支持），优先用它而不是 SU 桥 —— 它比通过包装脚本外出执行更稳健。

## 相关内容

- **[Dhizuku 模式](Dhizuku-Mode)** —— 通过设备所有者运行特权服务（无需 ADB/root）。
- **[知识库与故障排查](ShizukuPlus-Knowledgebase)**。
