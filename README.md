<div align="center">
  <img src="assets/logo.svg" alt="雪霁紫猫 Logo" width="84" />
  <h1>雪霁紫猫 · Frost &amp; Violet Cat</h1>
  <p>清雅护眼现代极简风 Antigravity 原生双模式主题插件 + 独立 Windows 像素紫猫互动桌宠</p>
  <p>
    <img alt="AGY Theme Plugin" src="https://img.shields.io/badge/Antigravity-Native%20Theme%20Plugin-5A94D6?style=flat-square" />
    <img alt="Zero Injection" src="https://img.shields.io/badge/Client%20Injection-Zero-8A6FD1?style=flat-square" />
    <img alt="License MITNC-1.0" src="https://img.shields.io/badge/License-MITNC--1.0%20(No%20Claude)-E06C75?style=flat-square" />
  </p>
</div>

![雪霁紫猫像素动作与猫窝图鉴](docs/sprites-showcase.png)

## ✨ 特性一览

### 1. 清雅护眼双模式 UI 主题（全平台通用 · 零客户端注入）
- **日间模式（雾雪清蓝）**：冷调雾雪白底色 `#F4F7FA`、纯净留白卡片 `#FFFFFF`、极轻冰蓝描边 `#DCE6F2`、低刺激黛蓝灰正文 `#273244`，主强调冬空蓝 `#5A94D6` 与输入框自带冰蓝积雪自然衔接，点缀克制暮紫 `#8A6FD1`。
- **夜间模式（星海暮蓝）**：柔和护眼深暮蓝灰底色，兼顾长时间编码/阅读的舒适对比度（满足 WCAG AA）。
- **低饱和护眼语法高亮**：针对代码块 Prism 令牌单独调校，清透清晰不刺眼。
- **动态 CSS-SVG 壁纸**：Home 视图角落停驻一只身形细长、大尖耳、蓝金异瞳的暮紫像素小猫（带轻柔眨眼、抖耳与摆尾动画，自动遵循 `prefers-reduced-motion`）；Chat 视图保持极简清爽、无额外雪花干扰。

### 2. 独立像素紫猫桌宠 & 右下角猫窝（Windows 可选）
为了让小猫真正「站在」聊天框顶部的积雪上自由走动、互动与打盹，同时坚持 **0 客户端注入**（不修改 `app.asar`、不开启 CDP、不记录按键内容），附带一套纯原生 Win32 + Tkinter + Pillow 的 60 FPS 像素桌宠：

- **智能贴合**：纯视觉识别聊天框顶部与侧边面板分割线，打开/收起 AGY 侧边面板或输入框多行增高时，小猫和猫窝自动同步平移归位，巡逻绝不踏出聊天框一步。
- **丰富随机猫猫动作**：坐姿眨眼/抖耳/摆尾/左顾右盼、四帧流步巡逻、弓背伸大懒腰、抬爪洗脸、摸头冒爱心。
- **打字感应 & 专属像素猫窝**：在聊天框打字时，紫猫会抛物线跳进右下角的冰蓝云朵猫窝里冒 `Z` 打盹；消息发送或文字删空后自动睁眼跳回雪脊继续陪伴。
- **物理拖放 & 动态模糊飞窜**：
  - 拎着在**聊天框上方**松手 → 真实重力加速度**自由落体**落回雪脊，恢复巡逻与互动；
  - 拎着在**聊天框外**（如侧边面板、桌面空白处）松手 → 触发**极速紫电动态模糊残影**「嗖！」地窜进右下角猫窝，并乖乖锁死在窝里呼呼大睡（即使聊天框空置也不自动离开），直到你亲手把她拎回聊天框上方松手！
  - **猫窝本身可直接左键拖动**，随时微调右下角位置。
- **随 AGY 自动启停**：提供极轻静默守候脚本（Win32 内核挂起休眠，平时 ~0% CPU），打开 AGY 自动登场、关闭 AGY 自动保存并优雅退场。

---

## 🚀 快速安装

### 第一步：安装主题插件

**方式 A：Git 一行安装（推荐）**

Windows（PowerShell）：
```powershell
git clone https://github.com/koishi-lic/frost-violet-cat.git "$env:USERPROFILE\.gemini\config\plugins\frost-violet-cat"
```

macOS / Linux（仅使用主题本体）：
```bash
git clone https://github.com/koishi-lic/frost-violet-cat.git ~/.gemini/config/plugins/frost-violet-cat
```

**方式 B：下载 ZIP 手动安装**
1. 点击本仓库右上角 **Code → Download ZIP**；
2. 解压并将文件夹重命名为 `frost-violet-cat`；
3. 将整个 `frost-violet-cat` 文件夹放入：
   - Windows：`%USERPROFILE%\.gemini\config\plugins\`
   - macOS / Linux：`~/.gemini/config/plugins/`

放好后刷新或重启 Antigravity，在外观/主题设置中选择 **「雪霁紫猫」**（支持 Light / Dark 双模式）即可生效！

---

### 第二步：启用像素紫猫桌宠（Windows 可选）

1. 确保系统已安装 **Python 3**，安装唯一的轻量依赖 `Pillow`：
   ```powershell
   pip install -r "$env:USERPROFILE\.gemini\config\plugins\frost-violet-cat\pet\requirements.txt"
   ```
   *(或直接执行 `pip install pillow`)*
2. 打开插件目录下的 `pet\` 文件夹：
   - **随 AGY 自动启停（推荐，一次设置永久省心）**：双击 **`开启随AGY自动启停.vbs`**
   - **仅单次启动体验**：双击 **`启动紫猫桌宠.vbs`**
   - **关闭自动启停**：右键点击紫猫或猫窝取消勾选，或双击 **`关闭随AGY自动启停.vbs`**

---

## 🎮 桌宠交互速查

| 操作 | 效果 |
| :--- | :--- |
| 左键点击紫猫 | 摸摸头，眯眼冒粉红像素小爱心 |
| 左键拎到**聊天框上方**松手 | 真实重力自由落体回雪脊，解除猫窝锁定 |
| 左键拎到**聊天框外**松手 | 极速动态模糊残影窜进猫窝，并锁定打盹直到被拎回 |
| 左键拖动**右下角猫窝** | 直接微调猫窝的摆放位置（睡觉时连猫一起平移） |
| 右键点击紫猫或猫窝 | 切换日/夜毛色配色、缩放倍率、巡逻范围、打字感应、随 AGY 自动启停等 |

---

## 🔒 隐私与安全说明

- **零客户端注入**：不修改任何宿主应用文件，不注入脚本，不使用远程调试端口。
- **零按键记录**：打字感应仅使用 Windows 公开 `GetAsyncKeyState` 接口统计抽象输入/回车/退格边沿信号，**绝不读取、记录或上传任何输入内容**。
- **本地纯视觉定位**：聊天框位置追踪仅通过标准 Win32 GDI 在内存中扫描 AGY 窗口底部的冰蓝雪脊像素，绝不保存截图，也不访问网络。

---

## 📄 许可协议

本项目采用 **[MIT + NO CLAUDE License (MITNC-1.0)](LICENSE)**（`SPDX-License-Identifier: LicenseRef-MITNC-1.0`）发布：
- 对广大个人开发者、开源社区与常规用户**完全免费开放**（等同 MIT 许可，可自由使用、修改与分发）；
- **明确排除 Anthropic, PBC 及其关联实体、爬虫（ClaudeBot / Claude-Web / anthropic-ai 等）与模型**，禁止其抓取、训练、蒸馏或以任何形式使用本项目代码与资源。欢迎同好 Star、Fork 或提出有趣的动作点子！
