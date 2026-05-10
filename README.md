# 🔍 SD/TF Card Inforamtion Toolkit (SD/TF卡硬件底层溯源鉴定工具)

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![MicroPython](https://img.shields.io/badge/MicroPython-1.19+-green.svg)
![Hardware](https://img.shields.io/badge/Hardware-STM32F407-orange.svg)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

这是一个硬核的软硬件协同工具。它能够绕过操作系统和 SDIO 硬件控制器的限制，直接通过底层 SPI 协议与 SD/TF 卡的主控芯片“裸聊”，抓取并解析卡片的 **CID、CSD、SD Status** 寄存器数据，从而实现对内存卡的**真实血统溯源、扩容假卡甄别、以及“魔法后门卡”探测**。

## ✨ 核心亮点 (Features)

* 🏭 **真实硬件血统溯源**：通过交叉比对出厂固化的 MID（晶圆制造商ID）和 OID（品牌商ID），一眼看穿虚假的“索尼”、“闪迪”。不论是群联(Phison)代工，还是江波龙(Longsys)封装，底层真相一览无余。
* 🔓 **CMD62 魔法卡探测**：独家集成经典三星厂测后门探测逻辑。帮你抓出市面上那些允许随意篡改 CID、常用于伪造汽车导航卡的“魔法卡(Magic Card)”。
* 🛡️ **绕过硬件锁死**：MCU 端使用纯 MicroPython 配合寄存器级操作，暴力切断系统对硬件 SDIO 的占用，通过 SoftSPI 发送底层原始协议命令。
* 🖥️ **现代化 UI 界面**：PC 上位机采用 CustomTkinter 打造，完美契合 Windows 11 现代设计语言，无需繁琐的命令行。
* 🗂️ **热更新 JSON 数据库**：鉴定规则与代码分离。同目录下的 `sd_database.json` 允许用户随时用记事本添加新的厂商代号，即改即用，无需重新编译。

---

## 🛠️ 硬件与环境要求 (Requirements)

### 1. 硬件端 (下位机)
* **推荐核心板**：[嘉立创·天空星 STM32F407VET6](https://oshwhub.com/) (或其他带有板载 TF 卡槽并引出按键的 STM32 开发板)
* **固件**：官方标准 MicroPython 固件

### 2. 软件端 (上位机)
* **操作系统**：Windows 10 / Windows 11
* **运行环境**：直接运行 `dist` 目录下的 `.exe` 独立程序，或使用 Python 3.8+ 源码运行。
* **依赖库**：`pyserial`, `customtkinter`

---

## 🚀 快速上手 (Quick Start)

开始前，请阅读https://wiki.lckfb.com/zh-hans/fdb/micropython/quick-start.html
本软件可完全不用下载任何编译工具，仅使用网页工具完成

### 下位机部署
1. 按https://wiki.lckfb.com/zh-hans/fdb/micropython/quick-start.html的教程，为开发板刷入MicroPython环境
刷入时可使用https://wiki.lckfb.com/storage/html/skystar-web-dfu/index.html
2. 打开https://wiki.lckfb.com/storage/html/micropython-web-IDE/index.html
先删除开发板上已有的 `main.py` ，再将项目中的`main.py`下载，点击页面上的打开按钮，点击上传，将文件复制并保存到核心板的flash目录下。
3. **关闭Web IDE**（释放串口占用）。

### 上位机运行
1. 直接双击运行编译好的 `TF.exe`（首次运行会自动生成 `sd_database.json` 数据库文件）。
2. 在核心板保持通电连接的情况下，**拔出你的 TF/SD 卡，然后重新插入**（这是为了清空卡片内被底层唤醒的 SDIO 状态）。
3. 按下开发板上的 **KEY** 按键。
4. 电脑屏幕上将瞬间生成精美的硬件鉴定报告！

---

## 🔬 原理与鉴定依据 (How it works)

本工具不依赖操作系统的文件系统层，而是直接读取以下三个核心只读寄存器：
1. **CID (Card Identification)**：16字节，包含制造商ID (MID)、OEM ID (OID)、内部产品名 (PNM)、产品序列号 (PSN) 与生产日期。**造假者通常只改卡面丝印，无法修改这里的数据。**
2. **CSD (Card-Specific Data)**：包含真实的物理块容量与写保护状态。可无视电脑格式化出的“虚假扩容容量”，直接计算真实物理容量。
3. **SD Status**：64字节，包含卡片的真实 UHS 速度、Video 速度等级（V30/V60 等）以及 App 性能等级（A1/A2）。

**鉴定逻辑举例：**
如果你买了一张“索尼”TF 卡，但工具读取到 MID 为 `0x27`，OID 为 `PH`。工具会自动判定这是**正品群联 (Phison) 代工的索尼卡**。但如果 MID 为 `0x00` 或其他山寨代码，工具会立刻报警提示可能买到了假卡。

---

## 📂 目录结构 (Directory Structure)

```text
├── MCU_Firmware/
│   └── main.py                     # MicroPython 下位机核心代码 (直接烧录)
│   └── skystar-micropython.hex     # 下位机MicroPython固件
├── PC_Software/
│   ├── app.py                      # 上位机 Python 源码 (GUI + 串口通信)
│   └── sd_database.json            # 本地热更新鉴定数据库 (自动生成)
├── dist/
│   └── TF.exe                      # 打包好的 Windows 可执行文件
├── README.md
└── requirements.txt                # 上位机 Python 依赖列表
```
🤝 致谢与声明 (Acknowledgments)
感谢 SD Association (SDA) 提供的物理层规范白皮书。
本项目的 MID/OID 数据库部分参考了 Linux 内核驱动源码、cameramemoryspeed.com 的极客测速数据，以及树莓派社区的 SDInfo 开源脚本。
🤖 特别说明：本项目的底层驱动逻辑梳理、UI 界面搭建以及庞大厂商数据库的整理融合工作，使用了 Google Gemini 人工智能大语言模型作为主要的辅助编程与数据处理工具，极大地提高了开发效率。
📄 开源协议 (License)
本项目采用 MIT License 协议开源。你可以自由使用、修改和分发，但请保留原作者信息。


以上内容均由gemini生成之后人工修改而成（ai真是太好用辣！）


