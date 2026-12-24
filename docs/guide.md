# MathLink 使用说明

[返回首页](../README.md) · [打开下载页](https://github.com/LovableWind/MathLink/releases/tag/v0.2.0) · [查看示例](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Demo.html)

**第一次使用，先在电脑上识别一张图片。** 这一步成功后，再配对手机。没有手机也可以一直在电脑上使用。

## 1. 选对下载文件

| 你想做什么 | 在哪台设备上点 | 下载哪个文件 |
| --- | --- | --- |
| 用自己的图片识别公式 | Windows 10/11 x64 电脑 | [MathLink-Windows-x64.zip](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Windows-x64.zip) · 约 236 MB |
| 用安卓手机给电脑拍照 | 安卓 8.0 及以上手机 | [MathLink-Android.apk](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Android.apk) · 还要先启动电脑端 |
| 用 iPhone 给电脑拍照 | iPhone | 无需下载 APK。先启动电脑端，再看下方第 3 步 |
| 只想体验效果 | 电脑浏览器 | [MathLink-Demo.html](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Demo.html) · 约 1 MB，只含四组预识别的示例 |
| 在 macOS 或 Linux 运行 | 电脑 | [项目源码](https://github.com/LovableWind/MathLink/archive/refs/heads/main.zip) · 需要 Python 3.12，见第 6 步 |

如果打开的是 GitHub 发布页，向下找到 **Assets**，点击文件名即可下载。若折叠了，先点左边的小三角。Windows 用户选文件名带 **Windows-x64** 的 ZIP。页面底部的两个 **Source code** 是开发用源码，**SHA256SUMS.txt** 是文件校验清单，普通使用都不用下。

## 2. 在 Windows 上跑通第一张图

1. 打开「下载」文件夹，右键点击 `MathLink-Windows-x64.zip`，选 **全部解压**。建议解压到短路径，例如 `D:\Apps`。请等解压结束，保留整个文件夹。
2. 打开解压得到的 **MathLink** 文件夹，双击 **MathLink.exe**。Windows 隐藏扩展名时，找类型为「应用程序」的 MathLink。只需打开一个窗口。
3. 等右上角显示 **本地模型就绪**。点 **试试图文混排**，会看到一条紫色行内公式和两条绿色独立公式。点任意代码框右上角的 **复制**，在记事本按 Ctrl+V 检查结果。
4. 换成自己的图片。可点 **导入图片**，也可拖入照片或按 Ctrl+V 粘贴截图。无需先连接手机或安装 Typora。

![工作台收到一张照片，左侧原图中标出三个位置，右侧有三张可独立复制的结果卡片。](workbench.png)

> 两张设备截图来自同机模拟测试。真正连接手机时，电脑左上角应选 Wi-Fi。图中的「仅本机」和 127.0.0.1 不能给另一台设备连接。

## 3. 用手机配对并拍照

先把电脑和手机连到同一个可信 Wi-Fi。打开电脑工作台，查看左上角的「手机配对」。选错网络时，点 **更换网络**，选择正在使用的无线网卡，点 **切换网络**。不要选 WSL、VMware、VirtualBox 等虚拟网卡。

### 安卓手机

1. 用手机[下载 APK](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Android.apk)，打开下载的文件。按系统提示确认来源和安装，安装后打开 MathLink。它是本项目的测试签名包。
2. 点 **扫描二维码**，允许相机权限，扫电脑工作台上的二维码。
3. 输入电脑显示的 **6 位配对码**，点 **连接电脑**。电脑显示「手机已配对」后就能拍照。

### iPhone

1. 电脑端选 **iPhone**。用 iPhone 系统「相机」对准电脑上的二维码，轻点识别出的链接，用 Safari 打开。
2. 电脑端点 **连接信息** 查看证书指纹。这个版本使用临时自签名证书，Safari 可能会阻止访问。只有能核对浏览器实际收到的证书 SHA-256 与电脑所示一致时，才输入配对码并点 **连接电脑**。
3. 如果无法查看指纹或页面被拦截，请停止，不要忽略安全警告或安装陌生根证书。可以先把照片传到电脑再导入。iOS 原生版目前只有 [Xcode 工程](../ios/README.md)，没有可直接安装的 IPA。

### 拍照和选图

<img src="phone.png" alt="手机端多公式和单公式切换、相册、快门及已送达结果" width="280">

- **整页、有文字或有多条公式**，保留默认「多公式」。拍清楚整组公式，说明文字会尽量跳过。
- **只有一条公式**，切换「单公式 · 快速」。让公式占满画面，留出上下标、求和范围和左右括号。
- 允许访问相机，出现画面后按中间的快门发送。若相机未启动，点 **开启相机**。已有照片就点 **相册**。手机显示「已送达」后可以在电脑上复制。
- 配对码两分钟内有效，最多尝试五次。超时请在电脑点 **刷新配对码**，重新扫码。更换手机时点 **断开并重新配对**。

## 4. 校对、复制到 Typora 或其他编辑器

点图片中的编号即可定位到对应结果。展开 **查看原图裁片** 对照检查，直接修改代码框就能更新预览。优先核对负号、指数、积分范围和矩阵的行列。

| 粘贴位置 | 复制前选这个 | 粘贴效果 |
| --- | --- | --- |
| 已打开的数学公式框 | LaTeX | 只复制公式代码，例如 `x^2+1` |
| Markdown 一句话中间 | 行内 $ | `$x^2+1$` |
| Markdown 独占一行的公式 | 独立 $$ | 公式上下各有一行 `$$` |

要单独一条就点对应卡片的 **复制**。要整页就点 **复制全部**。只想要独立公式时，勾选 **只看独立公式**，再点 **复制可见公式**。本页没有行内公式时无需勾选。

如果漏了一条，在原图上按住鼠标拖出矩形框，只圈这条公式。选区会单独识别，原来那一页还在左侧「最近 12 张」里。自动检测每次最多展示前 16 个区域，密集页面建议分段拍。

退出前请先保存需要的结果。点右上角 **退出 → 确认退出** 会断开手机并清空本次工作台中的照片和修改。

## 5. 遇到问题

| 现象 | 先这样处理 |
| --- | --- |
| 解压后只有 Start.cmd，找不到 MathLink.exe | 下载到了源码。请改下 [Windows 完整版](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Windows-x64.zip)，无需旧版本或额外补丁。 |
| 演示里无法上传自己的照片 | HTML 只体验示例。请打开电脑端 MathLink.exe，点「导入图片」。 |
| 提示缺少 qrcode、找不到 runtime 或需要选旧版本 | 将新版 ZIP 完整解压到一个空文件夹。保留 runtime、desktop 和 models，不要再解压内部的 mathlink_qr.zip。 |
| 启动后没有窗口、模型加载失败 | 关闭旧版及重复进程，双击同目录的 Diagnose.cmd 查看错误。若明确提示缺少 MSVCP140 相关 DLL，再检查 [微软 VC++ x64 运行库](https://aka.ms/vs/17/release/vc_redist.x64.exe)。Windows 版未经代码签名，请核实来源，勿关闭系统防护。 |
| 连了同一 Wi-Fi 但扫码打不开 | 先在工作台检查网卡。校园网或访客网络可能隔离设备，可改连同一个私人热点，再切换网络并重新扫码。检查专用网络是否允许 MathLink 通信，勿关闭防火墙。 |
| iPhone 遇到证书警告 | 无法核验指纹就停止，改在电脑上导入照片。 |
| 正文也被识别、公式合并或遗漏 | 整页先选多公式，拍平、减少反光；再用原图拖框补识别。纯文字页显示零条是正常结果。 |

<a name="source"></a>

## 6. macOS、Linux 或源码启动

[下载源码 ZIP](https://github.com/LovableWind/MathLink/archive/refs/heads/main.zip) 并完整解压。安装 64 位 Python 3.12，打开包含 `start.sh` 的目录，在终端运行 `sh start.sh`。Windows 源码版保留 Python Launcher 后双击 `Start.cmd`。首次启动会安装依赖并从 Hugging Face 下载约 200 MB 的模型，需保持联网。随后工作台在默认浏览器中打开。这条路径需要能访问依赖和模型下载地址。

## 隐私与使用边界

- 识别在电脑上完成。配对时请保护二维码、配对码、工作台地址和插件连接码。电脑端可切换「仅本机」关闭手机入口。
- 服务只在内存中保留最近 12 张，可随时清空。手机相册、剪贴板及粘贴后的内容由各自应用管理。
- 当前侧重印刷体数学公式。手写、模糊、密集推导及跨栏排版都可能误识别，请以原图为准。

[返回首页](../README.md) · [下载与版本记录](https://github.com/LovableWind/MathLink/releases)
