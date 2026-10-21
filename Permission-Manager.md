# 权限管理器

**权限管理器** 让你直接从 Shizuku+ 里为任意已安装应用授予与撤销权限 —— 包括 Android 自带「设置」界面不让你碰的 **特权、签名级权限**。由于服务以 shell UID（2000）运行，它可以授予一整类 `PROTECTION_SIGNATURE` 权限，这些权限通常保留给系统应用，但仍可由 shell 授予。

> 从 Shizuku+ 主界面的 **权限管理器** 进入。开发者可通过 `ShizukuPlusAPI.PackageGovernor` 调用同样的授予/撤销。

## 使用方法

1. 打开 **权限管理器** —— 你会看到所有已安装应用的可搜索列表（按名称或包名搜索）。
2. 点一个应用查看其权限，分为两部分：
   - **特权（Privileged）** —— 该应用声明、且可由 shell 授予的签名权限（见下方列表）。界面会注明这些通常仅限系统应用。
   - **运行时（Runtime）** —— 标准的危险/运行时权限（位置、相机、存储等）。
3. 拨动开关即可授予或撤销。改动立即生效，开关反映新状态。

只有应用**在清单中实际声明**的权限才会出现 —— 你无法授予应用从未申请的权限。

## 为什么它比「设置」更强

Android 的设置界面只暴露*运行时*（危险）权限。许多备份、自动化与高级用户应用还会声明 **签名/特权** 权限，这些权限技术上可由 shell 授予，但在「设置」里不可见。权限管理器把它们呈现出来，并通过特权服务授予。

它识别为可由 shell 授予的特权权限包括：

- `READ_LOGS`、`DUMP` —— 读取系统日志 / dumpsys 输出
- `PACKAGE_USAGE_STATS`、`OBSERVE_APP_USAGE` —— 使用情况访问权
- `WRITE_SECURE_SETTINGS` —— 写入 secure/global 设置
- `READ_FRAME_BUFFER` —— 屏幕捕获流水线
- `INTERACT_ACROSS_USERS`、`INTERACT_ACROSS_USERS_FULL` —— 跨配置文件访问
- `MANAGE_USB` —— USB 设备/功能控制
- `BATTERY_STATS` —— 电池统计
- `MOUNT_UNMOUNT_FILESYSTEMS` —— 挂载操作
- `INSTALL_PACKAGES`、`DELETE_PACKAGES` —— 静默安装/卸载
- `CHANGE_NETWORK_STATE`、`CHANGE_WIFI_STATE`、`ACCESS_WIFI_STATE`、`MANAGE_NETWORK_POLICY`、`CONNECTIVITY_INTERNAL` —— 网络控制
- `GET_APP_OPS_STATS`、`MANAGE_APP_OPS_MODES` —— AppOps 检查/控制
- `CHANGE_COMPONENT_ENABLED_STATE`、`FORCE_STOP_PACKAGES` —— 组件启用与强制停止控制

## 工作原理

授予与撤销经由 `ShizukuPlusAPI.PackageGovernor`，由特权服务以 `PackageGovernorPlusImpl` 实现：

- **主路径** —— 通过兼容 Android 17 的兼容层直接 Binder IPC 到包管理器（`grantRuntimePermission` / `revokeRuntimePermission`），该兼容层会处理较新 Android 版本要求的额外 `deviceId` 参数。
- **兜底** —— 若 IPC 路径失败，则外调 `pm grant --user 0 …` / `pm revoke --user 0 …`。

应用列表与各应用已声明权限的状态通过普通 `PackageManager`（`GET_PERMISSIONS`）读取，因此你看到的是实时授权状态。

## 说明与注意事项

- **撤销特权权限可能破坏依赖它的应用** —— 管理器会在分区说明中提示；请谨慎授予。
- 在某些 OEM 构建上，**部分签名权限仍无法由 shell 授予**；若开关自己弹回，说明平台拒绝了该授予（该 ROM 上 shell UID 不被允许）。
- **运行时权限** 的行为与「设置」完全一致 —— 例如授予 `ACCESS_FINE_LOCATION` 等同于用户在系统对话框中允许。
- 改动应用于**当前用户（user 0）**。

## 相关内容

- **[应用备份与恢复](App-Backup)** —— 在备份中记录并重新授予权限集合。
- **[权限说明](Permissions)** —— Shizuku+ *自身*需要的权限，以及原因。
- **[知识库与故障排查](ShizukuPlus-Knowledgebase)**。
