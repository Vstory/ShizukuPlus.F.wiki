# 应用备份与恢复

**应用备份** 让 Shizuku+ 能在不使用 root 的情况下（借助特权服务）备份与恢复已安装应用 —— APK（含拆分 APK）、应用数据、外部/OBB 数据、运行时权限，以及启用/冻结状态。它就是 Shizuku+ 备份界面的引擎，并以 `IBackupRestorePlus` API 暴露给开发者。

> 由于它运行在 shell UID（2000），能触达的范围远超普通应用自身的沙箱 —— 但在某些地方仍受 Android 自身的备份规则约束（见 [Android 12+ 上的数据备份](#android-12-上的数据备份)）。

## 能备份什么

| 组成 | 抓取方式 |
| --- | --- |
| **APK + 拆分** | 解析某个包的所有 APK 路径（base + 各 config split）并以流式导出，因此可重装为完全一致的已安装变体。 |
| **应用数据** | 在 **Android 11 及更早**，通过框架 `bu backup` 管道。Android 12+ 的限制见下文。 |
| **外部数据** | 对 `/sdcard/Android/data/<package>` 打 `tar`。 |
| **OBB 数据** | 对 `/sdcard/Android/obb/<package>` 打 `tar`。 |
| **运行时权限** | 记录已授予的权限集合，恢复时重新应用。 |
| **启用/冻结状态** | 记录应用是否被禁用/冻结，恢复时可复现。 |

它还能枚举已安装包并提供丰富元数据（version name/code、源目录、数据目录、UID、target SDK、system/debuggable/allow-backup 标志、冻结状态），并通过 `dumpsys diskstats` 报告每个应用的数据体积。

## 恢复

恢复是抓取的逆过程：

- **APK** 通过流式 `PackageInstaller` 会话重装（`createInstallSession` → `writeApkToSession` → `commitInstallSession`），包含所有拆分。
- **应用/外部/OBB 数据** 被解 `tar` 回原位。
- **权限** 被重新授予（走兼容 Android 17 的兼容层，并有 `pm grant` 兜底）。
- **冻结/禁用状态** 通过 `setApplicationEnabledSetting` 重新应用（有 `pm disable-user` 兜底）。

## 冻结 / 解冻

除备份之外，同一套 API 还能**冻结**（禁用）与**解冻**应用而不卸载它 —— 适合停放那些你不想它们运行的应用。冻结使用 `setApplicationEnabledSetting(DISABLED_USER)`，并有 `pm disable-user` 兜底；`isAppFrozen` 报告当前状态。

## Android 12+ 上的数据备份

从 **Android 12（SDK 32）** 起，Google 关闭了用于应用**数据**的 `bu backup`/`bu restore` 传输通道。在这些版本上：

- **APK、外部数据、OBB 数据、权限与冻结状态依然可用** —— 它们不依赖 `bu`。
- 通过 `bu` 备份**内部应用数据**不会得到任何内容。这是 OS 限制，不是 Shizuku+ 的 bug，对所有免 root 备份工具的影响相同。

要在 Android 12+ 上完整备份内部数据，应用必须支持自身导出，或设备必须有真 root。Shizuku+ 会备份 shell UID 被允许触达的一切。

## 备份管理器（bmgr）挂钩

该 API 还暴露系统备份管理器：检查备份是否启用、触发 `bmgr` 备份、列出备份集、读取当前传输方式。这些驱动的是 Android 自身的云/本地备份框架，与上面的文件级抓取不同。

## 说明与注意事项

- **存储位置** —— 外部/OBB 抓取读取 `/sdcard/Android/data` 与 `/sdcard/Android/obb`；在 Android 16 / One UI 8 上该路径对普通应用已封锁，但特权服务（以及[存储桥](Root-Compatibility-Hub)）仍可读取。
- **`allowBackup=false` 的应用** —— 在清单中退出备份的应用会限制任何备份工具（包括本功能）对内部数据的抓取。
- **重装的拆分必须匹配** —— 把应用恢复到不同 ABI/屏幕密度的设备上时，可能跳过不兼容的 config split；base APK 仍会安装。

## 相关内容

- **[权限管理器](Permission-Manager)** —— 查看并重新授予备份所记录的权限。
- **[Root 兼容中心](Root-Compatibility-Hub)** —— 解锁 `/Android/data` 读取的存储桥。
- **[知识库与故障排查](ShizukuPlus-Knowledgebase)**。
