# 设备控制

**设备控制（Device Control）** 是 Shizuku+ 的一个界面，它把特权服务变成一台免 root 的遥控器，操控那些平时藏在「设置」、`svc` 或系统专属权限之后的 Android 能力。因为服务以 shell UID（2000）运行并持有 `WRITE_SETTINGS`/`WRITE_SECURE_SETTINGS`，它能开关连接射频、改变显示/音频状态，甚至重启 —— 只要 Shizuku+ 在跑，就不需要 root 或 ADB 会话。

> 从 Shizuku+ 主界面的 **设备控制** 进入。开发者可通过 `IDeviceControlPlus` API 驱动同样的操作（见 [Plus API](https://github.com/thejaustin/ShizukuPlus-API) 仓库）。

## 你能控制什么

### 连接

- **飞行模式** —— 切换 `Settings.Global.airplane_mode_on` 并广播 `ACTION_AIRPLANE_MODE_CHANGED`，让射频真正响应。
- **Wi-Fi**、**蓝牙**、**移动数据**、**NFC** —— 各自通过 shell 权限下的框架 `svc` 命令驱动。
- **私人 DNS** —— 下拉选择 DNS 模式：**关闭**、**机会式**（自动）或 **主机名**（指定 DoT 提供商）。通过 `NetworkGovernor.setPrivateDns` 施加。

### 显示

- **自适应/自动亮度**开关。关闭时用**亮度滑块**（0–255）设定固定亮度；开启自动亮度前会先被禁用，以保证手动值生效。
- **自动旋转**开关。
- **屏幕超时** —— 可选 15 秒 / 30 秒 / 1 分钟 / 2 分钟 / 5 分钟 / 10 分钟 / 30 分钟。

### 音频

- **媒体**、**铃声**、**闹钟** 三条流的独立音量滑块。数值从真实 `AudioService` 读取与写入（并有 `media volume` 命令作为兜底），因此调整的就是硬件按键控制的那些音量。

### 系统外观

- **动画**开关 —— 同时设置窗口/过渡/动画时长缩放（开 1.0，关 0.0）。
- **字体缩放**滑块 —— 0.70× 到 2.00×，与「设置 ▸ 显示 ▸ 字体大小」同一旋钮，系统级生效。

### 电源

- **重启**与**关机**按钮，各自带确认对话框。重启在 API 层支持指定原因（normal、`recovery`、`bootloader`、`fastboot`、`edl`、`quiescent`）。

## 工作原理

一切都经由特权服务实现的 `IDeviceControlPlus` binder：

- 映射到系统设置的开关使用 `putSetting`/`getSetting`，覆盖 `system`、`secure`、`global` 三个命名空间。
- 射频与 USB 功能使用框架 `svc` 命令（`svc wifi`、`svc data`、`svc usb setFunctions` 等）。
- 音频直接使用 `IAudioService` binder，binder 调用不可用时回退到 `media volume`。
- 界面在启动时读取当前状态（设置值 + 各流音量），因此开关与滑块反映真实情况。

由于全部是 shell 级框架访问，这些都不需要 root —— 但同样做不了 shell UID 不被允许的事（就是[权限说明](Permissions)页面描述的那条边界）。

## 说明与注意事项

- **重启原因**如 `edl` 或 `fastboot` 取决于设备/OEM 是否支持；不支持的原因会退化为普通重启或什么也不做。
- **USB 功能切换**（MTP、RNDIS/网络共享、MIDI、NCM、ADB、仅充电）由 API 暴露；部分 OEM ROM 上 USB HAL 会在稍后重置功能，这是平台行为，不是 Shizuku+ 的限制。
- 把私人 DNS 设为 **主机名** 模式需要一个有效的 DoT 提供商主机名；主机名无效时 DNS 会解析失败，和在「设置」里改是一样的结果。

## 相关内容

- **[权限说明](Permissions)** —— 为什么 shell UID 能做这些，边界在哪里。
- **[AICore+ 自动化桥](AICore-Plus-Bridge)** —— 以编程方式驱动设备实现自动化。
- **[知识库与故障排查](ShizukuPlus-Knowledgebase)**。
