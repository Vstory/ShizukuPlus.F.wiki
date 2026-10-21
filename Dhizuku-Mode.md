# Dhizuku 模式（设备所有者集成）

Shizuku+ 最重要的架构新增之一就是 **Dhizuku 模式**。

在原版 Shizuku 中，系统权限完全锚定在 `shizuku_server` 进程上，而该进程必须通过 Root 或无线 ADB 启动。这虽然有效，但无线 ADB 可能被系统关闭（例如断开 Wi-Fi 时），需要人工干预才能重启。

Shizuku+ 把 [Dhizuku](https://github.com/iamr0s/Dhizuku) 的核心思路直接集成进自身架构，允许把 Shizuku+ 管理器应用指定为 **设备所有者（Device Owner，DO）**。

## 工作原理

当 Shizuku+ 被设为设备所有者后，它就获得了强大的 `DevicePolicyManager`（DPM）系统服务的访问权。Shizuku+ 随后充当经纪人（broker），把该 DPM binder 安全地共享给任何已被授予 Shizuku 权限的第三方应用。

这为系统权限提供了一个永久、稳健的锚点，可原生地跨设备重启存活，既不需要 root，也不依赖无线 ADB 持续可用。

## 启用 Dhizuku 模式

要启用 Dhizuku 模式，你必须先用 ADB 把 Shizuku+ 设为设备所有者。**这一步只需执行一次。**

1. 把设备连接到装有 ADB 的电脑（若你已有 root，也可使用本地终端模拟器）。
2. 确保你已临时移除设备上的所有账号（Google、三星等）。Android 要求设备上无任何账号时才可设置设备所有者。
3. 运行与你所安装构建相匹配的 ADB 命令（两个构建的 receiver 类都是 `af.shizuku.manager.admin.DhizukuAdminReceiver`，只有包名不同）：
   ```bash
   # Shizuku+（标准构建）
   adb shell dpm set-device-owner af.shizuku.plus.api/af.shizuku.manager.admin.DhizukuAdminReceiver

   # Shizuku+ Drop-In（以原版 Shizuku 的包名安装）
   adb shell dpm set-device-owner moe.shizuku.privileged.api/af.shizuku.manager.admin.DhizukuAdminReceiver
   ```
   > **注意：** 请**不要**把 receiver 简写成 `.../.admin.DhizukuAdminReceiver` —— 该类位于 `af.shizuku.manager` 命名空间，而不是应用的包名之下，简写会解析到不存在的组件。请使用上面给出的完整类名。
   >
   > 若报 `IllegalStateException` /「Not allowed to set the device owner because there are already some accounts on the device」，说明你漏了第 2 步 —— 只要设备上还有任何账号，Android 就拒绝配置设备所有者。移除**全部**账号后重新执行。
4. 成功后即可把账号加回来。此时 Shizuku+ 中的 Dhizuku 模式已生效。

## 安全与委派

Shizuku+ 会安全地管理 DPM 委派。申请 DPM binder 的应用必须走标准 Shizuku 权限流程。授权之后，Shizuku+ 会代理这些事务，确保应用无法越出预期范围滥用设备所有者权限。
