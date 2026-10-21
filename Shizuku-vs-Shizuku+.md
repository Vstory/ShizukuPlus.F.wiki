# Shizuku 与 Shizuku+ 架构对比

Shizuku+ 是在 Shizuku 基础之上的全面增强版。它在与现有支持 Shizuku 的应用保持 100% 兼容的同时，引入了现代、模块化的架构，面向下一代 Android 高级用户工具。

## 1. 核心权限架构

| 特性 | 原版 Shizuku | Shizuku+ |
|---------|------------------|----------|
| **主要后端** | Root / ADB Shell | Root / ADB Shell / **Dhizuku（设备所有者）** |
| **服务进程** | `shizuku_server` | `shizuku_plus_server`（优化后的原生桥） |
| **Binder 接口** | 标准 IShizuku | 扩展的 IShizukuPlus，带细粒度能力标志 |
| **多用户** | 基础支持 | 稳健的跨用户 binder 共享（例如安全文件夹） |

### 统一后端

原版主要依赖通过 ADB 启动的 `shizuku_server`，Shizuku+ 则集成了 **Dhizuku 模式**。这允许把 Shizuku+ 管理器本身设为 **设备所有者（Device Owner）**，从而为系统权限提供一个永久、免 root 的锚点，且可在重启后继续存在（在受支持的配置下）。

## 2. Plus API 生态

Shizuku+ 不止于执行 shell —— 它向 Android 内部系统服务暴露稳定、与版本无关的桥接接口。

### Overlay Manager Plus（OMP）

*   **问题所在：** Android 14+ 与 OneUI 8+ 对标准 `OverlayManager` 系统服务引入了严格限制，使免 root 主题化失效。
*   **解决方案：** Shizuku+ 使用专有的 `OverlayManagerTransaction` 桥，让主题工具（Substratum、Hex Installer）能够在无需完整系统 root 的情况下安全、持久地应用 overlay。

### AICore+ 自动化桥

*   **能力：** 提供一个特权的 `AccessibilityService` 代理。
*   **功能：**
    *   `dumpHierarchy()`：把完整 UI 树导出为 XML（比 `uiautomator` 更快）。
    *   `performTap/Swipe()`：在内核/硬件抽象层模拟物理输入。
*   **使用场景：** 让高级 AI 驱动自动化（如 Tasker + GPT）在无 root 情况下与任意应用交互。

### Root 兼容中心（SU 桥）

Shizuku+ 充当旧版 root 应用的翻译层 —— **但它不是真正的 `su` 二进制，也不会授予任何真实 root。** 由于特权服务以 shell UID（2000，ADB 级别）运行，它无法向 `/system/bin` 安装任何东西。

*   **是命令拦截，而非可替换的二进制：** 服务端挂钩自身的进程创建路径（`newProcess()` / `Runtime.exec()`）。当应用通过 shell 调用 `su -c <cmd>`、裸 `su` 或交互式 `su` 时，桥会把命令改道走已有的 shell-UID 进程，而不是 `/system/bin/su` 可执行文件。
*   **真实翻译与模拟翻译：** shell UID 确实能执行的操作会真实执行（例如 `iptables --uid-owner` → `INetworkPolicyManager`、`resetprop` → `SystemProperties`、对可写目标的 `chmod`/`chown`）。真正的 root-only 操作会返回模拟成功，以免旧版应用报错。受保护文件（如 `build.prop`）的可写「影子」副本会落在应用可写的代理路径下（`/data/local/tmp/shizuku_proxy`），命令会被改写为指向该处。
*   **模块伪装：** 可让应用误以为已安装 Magisk 或 BusyBox，从而解锁旧工具的进阶功能。

完整的命令翻译表见 [Root 兼容中心](Root-Compatibility-Hub) 页面。

## 3. 性能与稳定性改进

### 透明 Shell 拦截器

原版 Shizuku 上的应用常执行 shell 命令（如 `pm install`）。这些命令较慢，因为要 fork 新进程。

*   **Shizuku+ 的优化：** 拦截这些调用，并在已有的特权进程内改走直接的 Java/Native API（如 `IPackageManager`）。
*   **结果：** 对 MacroDroid、终端模拟器等重度依赖 shell 的应用，执行速度最高提升 10 倍。

### 服务医生

一个实时诊断引擎，监控厂商特有的「应用杀手」（如三星 Auto Blocker、OPPO 的 Battery Guard），并提供一键修复，让 Shizuku 服务保持存活。

## 4. UI/UX 打磨

*   **Material 3 Expressive：** 采用最新的 M3 设计语言，带弹簧动画与自适应形状。
*   **应用内更新日志：** 每次更新后，会弹出 Material Expressive 底部面板，展示自你上次安装以来错过的**全部**版本 —— 而不只是刚装上的这个版本。较旧的版本以可点击的 chip 呈现，点击可打开对应的 GitHub release 页面，让你不用离开应用就能查看详情。
*   **简化的发布版本号：** 构建以 `r{N}` 标识（例如 `r2700`），其中 N 为提交总数，一眼就能看出两个构建相差多远。
*   **批量管理：** 面向拥有数百个应用的高级用户的工业级权限管理。

---
*关于如何在你自己的应用中集成 Plus API，请参阅 [Shizuku+-API](https://github.com/thejaustin/ShizukuPlus-API) 仓库。*
