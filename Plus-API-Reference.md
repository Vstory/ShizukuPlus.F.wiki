# Plus API 参考

Shizuku+ 用一族 **Plus 接口** 扩展了标准 Shizuku binder —— 这些特权系统桥可供第三方应用直接调用，无需外调 shell。它们通过单一门面类 **`ShizukuPlusAPI`** 暴露，随 [ShizukuPlus-API](https://github.com/thejaustin/ShizukuPlus-API) 库一同分发。

本页是该门面的目录。下面每个嵌套类对应服务端的一个 AIDL 接口（`Shell`/`Settings`/`PackageManager`/`Dhizuku` 则是小型便捷助手）。

---

## 契约与门控

这里的一切都依赖所连接的服务端是**启用了增强 API 的 Shizuku+ 构建**：

```java
if (!ShizukuPlusAPI.isEnhancedApiSupported()) {
    // 连接到原版 Shizuku，或 Plus API 被禁用 —— Plus 调用将无操作。
}
```

- **线程安全：** 每个触及 binder 的方法都可从任意线程安全调用。`executeShell(...)` 会阻塞，请勿放在主线程。
- **失败软化：** 当 Shizuku 未连接、增强 API 不受支持，或发生瞬时 IPC 错误时，方法返回 `null` / `false` / 空列表，而不是抛异常。
- **权限级别：** 所有操作都在 **shell UID（2000，ADB 级别）** 运行 —— 与 Shizuku+ 其余部分相同。shell 能做的都能做；真正 root-only 的操作不能（见 [Root 兼容中心](Root-Compatibility-Hub)）。
- **部分方法会回退到 shell：** 少数方法（如 `OverlayManager.enableOverlay`、`ActivityManager.deepForceStop`）会先试快速 binder 路径，若 Plus 服务不可用则回退到等价的 `cmd`/`am` 命令。

---

## 便捷助手

### `Shell`

同步命令执行，返回 `CommandResult { int exitCode; String output; String error; boolean isSuccess() }`。stdout 与 stderr 在独立线程上排空，避免管道缓冲死锁；30 秒超时。

| 方法 | 说明 |
|--------|-------|
| `executeShell(String command)` | 执行 `sh -c <command>`。 |
| `executeShell(String[] cmd)` | 执行显式 argv（不做 shell 解析）。 |

### `Settings`

对 `settings put/get` 的薄封装。

`putSystem` · `putSecure` · `putGlobal` · `getSystem` · `getSecure` · `getGlobal`

### `PackageManager`

`installPackage(apkPath)` · `uninstallPackage(pkg)` · `clearPackageData(pkg)`

### `Dhizuku`

`getBinder()` · `isAvailable()` —— 访问设备所有者兼容 binder（见 [Dhizuku 模式](Dhizuku-Mode)）。

---

## 设备与系统控制

### `DeviceControl` — `IDeviceControlPlus`

免 root 控制连接、电源、显示、音频与外观。支撑[设备控制](Device-Control)界面。

| 分组 | 方法 |
|-------|---------|
| 连接 | `setAirplaneModeEnabled` · `setWifiEnabled` · `setBluetoothEnabled` · `setMobileDataEnabled` · `setNfcEnabled` |
| USB | `setUsbFunction("mtp"\|"adb"\|"charging"\|"none"\|"rndis"\|"midi")` |
| 电源 | `reboot(reason)` —— `reason`：`null`、`"recovery"`、`"bootloader"`、`"fastboot"`、`"quiescent"` · `shutdown()` |
| 显示 | `setScreenBrightness(0–255)` · `setAutoBrightnessEnabled` · `setScreenTimeout(ms)` · `setAutoRotateEnabled` |
| 音频 | `setStreamVolume(stream, level)` · `getStreamVolume(stream)` |
| 外观 | `setFontScale(0.70–2.00)` · `setAnimationsEnabled` |
| 设置 | `putSetting(namespace, key, value)` · `getSetting(namespace, key)` |

> `reboot` 拒绝未知原因。`"edl"` 有意**不**接受 —— 它可能让部分设备变砖。

### `DisplayTuner` — `IDisplayTunerPlus`

分辨率/DPI 覆盖，等价于 `wm size` / `wm density` 的干净 IPC 接口。

`setDisplaySize(w, h)` · `resetDisplaySize` · `setDisplayDensity(dpi)` · `resetDisplayDensity` · `getDisplaySize` · `getDisplayDensity` · `getPhysicalDensity`

### `WindowManager` — `IWindowManagerPlus`

`forceResizable(pkg, enabled)` —— 强制应用进入自由窗口/多窗口 · `setAlwaysOnTop(taskId, enabled)`

### `StatusBarGovernor` — `IStatusBarGovernorPlus`

特权状态栏与快捷设置控制。

`disableExpansion` · `enableExpansion` · `collapse` · `expandSettings` · `clickTile(component)` · `getCurrentTiles` · `setTiles(list)` · `addTile(spec)` · `removeTile(spec)` · `moveTileToPosition(spec, position)`

*Tile 规格：* 系统项（`"wifi"`、`"bt"`、`"airplane"`、`"dnd"`、`"flashlight"`、`"rotation"`、`"nfc"`、`"internet"`）或自定义项（`"custom(com.pkg/.TileService)"`）。

---

## 包、权限与应用

### `PackageGovernor` — `IPackageGovernorPlus`

运行时权限管理加上特权包操作。

| 分组 | 方法 |
|-------|---------|
| 权限 | `grantPermission` · `revokePermission` · `getGrantedPermissions` |
| 生命周期 | `uninstallForUser` · `restoreSystemApp` · `suspendApp` · `unsuspendApp` · `isAppSuspended` · `installApk` |
| 检查 | `isAppDebuggable` · `isBackupAllowed` · `getAppDataDir` |

### `ActivityManager` — `IActivityManagerPlus`

`deepForceStop(pkg)`（回退到 `am force-stop`）· `killAllBackgroundProcesses` · `setAppStandbyBucket(pkg, bucket)`

### `NetworkGovernor` — `INetworkGovernorPlus`

`setPrivateDns(mode, hostname)` · `restrictAppNetwork(pkg, restricted)` · `isAppNetworkRestricted(pkg)`

### `OverlayManager` — `IOverlayManagerPlus`

运行时资源覆盖（RRO）管理 —— Overlay Manager Plus 背后的引擎。

`enableOverlay` · `disableOverlay` · `setHighestPriority` · `getAllOverlays` · `injectResourceOverlay(targetPkg, resourceName, type, value)`

*（binder 路径不可用时，启用/禁用会回退到 `cmd overlay`。）*

---

## 备份、恢复与 APK 修补

### `BackupRestorePlus` — `IBackupRestorePlus`

[应用备份与恢复](App-Backup)背后的主力。通过 `ParcelFileDescriptor` 流式传输数据。

| 分组 | 方法 |
|-------|---------|
| 枚举 | `listInstalledPackages(includeSystem)` · `getApkPaths` · `listApkSplits` · `getPackageMetadata` · `getAppDataSize` |
| APK 流 | `streamApk` · `streamApkSplit(pkg, fileName)` |
| ADB 备份（Android ≤ 11） | `backupAppData(pkg, includeApk, includeShared)` · `restoreAppData(stream)` |
| 外部 / OBB | `backupExternalData` · `restoreExternalData` · `backupObbData` · `restoreObbData` |
| 安装会话 | `createInstallSession` · `writeApkToSession` · `commitInstallSession` · `abandonInstallSession` |
| 权限 | `getPermissionState` · `restorePermissions` · `grantRuntimePermission` · `revokeRuntimePermission` |
| BackupManager | `isBackupEnabled` · `requestBmgrBackup` · `listBmgrBackupSets` · `getActiveBackupTransport` |
| 设置 | `dumpSettings(namespace)` · `restoreSettings(namespace, bundle)` |
| 冻结 | `freezeApp` · `unfreezeApp` · `isAppFrozen` |
| 生命周期 | `forceStop` · `clearAppData` |
| 短信 | `insertSmsMessages(list)` |

### `ApkPatcher` — `IApkPatcher`

「临时调试」技巧：把不可调试的应用重新打包为可调试，使 `run-as` 能读取其私有数据，之后再还原原始版本。

`prepareTempDebug(pkg)` → `streamDataDir` / `restoreDataDir` → `restoreOriginal(pkg)`。另有 `streamOriginalApk` · `isTempDebugging` · `cleanupAllTempDebug`（用于恢复崩溃后卡在临时调试状态的应用）。

### `StorageProxy` — `IStorageProxy`

通过 binder 进行特权文件系统访问。

`exists` · `delete` · `openFile(path, mode)` · `listFiles` · `getFileInfo` · `copyFile` · `openContentUri` · `tarDirectory(dir, pkg)` · `restoreTarDirectory(dir, pkg, pfd)`

> `tarDirectory` / `restoreTarDirectory` 接受一个可选的包名，用于经 `run-as` 访问某可调试应用的私有目录。包名在使用前会按严格模式校验。

---

## 检查与特权数据

### `AppInspector` — `IAppInspector`

shell UID 可达的只读观察接口。

`backupViaSystemAgent` · `dumpHeap(pid, dest)` · `readLogcat(pkg, maxLines)` · `getOpenFiles(pid)` · `getExportedProviders(pkg)` · `callContentProvider(uri, method, arg)` · `queryContentProvider(uri, projection)` · `getDumpsys(service)` · `readProcFile(pid, filename)` · `getRunningAppPids`

*`readProcFile` 白名单为：* `maps`、`status`、`cmdline`、`comm`、`oom_score`、`oom_adj`、`smaps_rollup`、`net/tcp`、`net/tcp6`、`net/unix`、`net/udp6`。

### `PrivilegedDataSource` — `IPrivilegedDataSource`

暴露 uid 2000 所持有的 **SYSTEM_FIXED** 权限。能力很强 —— 请按敏感接口对待。

| 分组 | 方法 |
|-------|---------|
| 输入 / 捕获 | `screenshotAsPfd` · `injectTap` · `injectText` · `injectSwipe` · `injectKeyEvent` |
| 电话 | `getSmsMessages(folder, max)` · `sendSms(to, body)` · `getCallLog(max)` · `getPhoneInfo` |
| 个人数据 | `getContacts(max)` · `getCalendarEvents(max)` · `getAccounts` · `getLastKnownLocation` |
| AppOps | `setAppOpsMode(pkg, op, mode)` · `getAppOpsMode(pkg, op)` |
| 系统 | `dismissKeyguard` · `getSavedWifiNetworks` · `getClipboard` · `setClipboard` · `getNotifications` |

每个方法都在库源码中注明其底层权限（如 `READ_SMS`、`READ_WIFI_CREDENTIAL`、`ACCESS_FINE_LOCATION`）。

---

## AI、虚拟化与连续性

### `AICore` — `IAICorePlus`

屏幕感知原语。注意这些受 [AICore+ 自动化桥](AICore-Plus-Bridge) 中描述的分层功能开关管制 —— 输入注入与层级方法需要实验性层级。

`getPixelColor(x, y)` · `captureLayer(layerId)` · `getSystemContext` · `getWindowHierarchy` · `scheduleNPULoad(bundle)` · `simulateTouch(x, y)` · `simulateSwipe(x1, y1, x2, y2, ms)` · `simulateText(text)`

### `VirtualMachine` — `IVirtualMachineManager`

Android 虚拟化框架（Microdroid）虚拟机管理。

`list` · `start(name)` · `stop(name)` · `create(name, config)` · `delete(name)` · `getStatus(name)`

### `Continuity` — `IContinuityBridge`

`listEligibleDevices()` —— 多设备连续性发现。

---

> **版本管理：** Plus API 与服务端一同版本化。始终用 `isEnhancedApiSupported()` 保护调用；某方法返回其失败软化默认值，可能意味着所连接的服务端版本早于该方法。每个方法的完整 javadoc 在 [ShizukuPlus-API](https://github.com/thejaustin/ShizukuPlus-API) 仓库中。
