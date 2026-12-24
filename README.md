# MathLink

用手机拍一页教材，在电脑上拿到可编辑、可复制的 LaTeX。自动区分说明文字、行内公式与独立公式，照片在电脑本地识别。

## 快速下载

### [⬇ Windows 10 / 11 完整版 · x64 · 约 236 MB](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Windows-x64.zip)

**第一次用 Windows，点上面这一项就够了。** 已含 Python、二维码组件和识别模型。下载后右键「全部解压」，打开 MathLink 文件夹，双击 **MathLink.exe**。无需安装 Python、Codex 或 Typora。

| 我还想…… | 点这里 | 怎么打开 |
| --- | --- | --- |
| 用安卓手机拍照 | [下载安卓 APK](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Android.apk) | 在安卓 8.0+ 手机上安装，打开后扫电脑二维码 |
| 用 iPhone 拍照 | [看 iPhone 扫码说明](docs/guide.md#iphone) | 不用下 APK。用系统相机扫码，Safari 可能受证书限制 |
| 只体验示例 | [下载单文件演示 · 约 1 MB](https://github.com/LovableWind/MathLink/releases/download/v0.2.0/MathLink-Demo.html) | 保存后用浏览器打开，可试四个示例，不能上传新照片 |
| 在 Mac 或 Linux 上运行 | [下载源码 ZIP](https://github.com/LovableWind/MathLink/archive/refs/heads/main.zip) · [启动说明](docs/guide.md#source) | 需 Python 3.12，首次联网安装依赖和模型 |

**[完整图文教程与常见问题](docs/guide.md)**　·　[备用下载入口与校验文件](https://github.com/LovableWind/MathLink/releases/tag/v0.2.0)

> 手机负责拍照，电脑负责识别。使用手机前也要先启动电脑端。GitHub 的「Code → Download ZIP」和「Source code」只提供源码，Windows 直接用上面的完整版。

## 第一次使用

1. **先在电脑试一下。** 右上角显示「本地模型就绪」后，点「试试图文混排」。也能拖入图片，或按 Ctrl+V 粘贴截图。
2. **需要拍照再连手机。** 两端连接同一可信 Wi-Fi，扫码后输入电脑显示的 6 位配对码。拍整页选「多公式」，拍一条特写选「单公式 · 快速」。二维码过期可在电脑刷新。
3. **核对并复制。** 点原图编号定位代码框，修改后实时预览。每条都能单独复制。勾选「只看独立公式」后，批量复制会跳过行内公式。漏识别时可在原图上拖框重试。

![从正文中找出 1 条行内公式和 2 条独立公式，右侧可逐条编辑和复制。](docs/preview.png)

在 Typora 的公式框里选 **LaTeX**，在正文中选 **行内 $**，单独成段选 **独立 $$**。直接粘贴即可，不必安装插件。

## 使用前请留意

这是测试版。Windows 程序未做代码签名，安卓 APK 使用测试签名。请从本仓库发布页下载。iOS 原生端目前只提供 [Xcode 工程](ios/README.md)。浏览器无法核对临时证书指纹时，请停止并改为在电脑上导入照片。手写、反光、密集推导和矩阵可能误识别，复制前请对照原图。

## 配对与隐私

电脑工作台只监听 `127.0.0.1:8472`，手机服务在所选内网地址的 8473 端口运行。选择「仅本机」可关闭手机入口。原生客户端会根据二维码核对服务器证书指纹。

二维码含随机一次性凭据，还需输入六位码。两分钟内有效，连续输错五次失效，每次只配对一台手机。会话最长八小时，重新配对可撤销旧连接。请保管好二维码、工作台地址和插件连接码。

最近 12 张照片和结果暂存在服务内存，可在工作台清空。识别过程不向外部 OCR 服务发送图片。手机相册、剪贴板及粘贴后的文档由各自应用管理。

## Typora 可选功能

直接复制粘贴即可使用。实验性 [MathLink Bridge](mathlink-bridge/) 需要兼容的 Typora Plugin Core v2（最低 2.10.42）。Windows 用户先退出 Typora，确认已安装插件框架，再检查并运行 `Install-Typora.ps1`。安装脚本会备份框架配置。重启后在工作台点击「连接 Typora」，在编辑器按 Ctrl+Alt+M 连接。此集成尚未在真实 Typora 环境验证。

## 从源码构建与测试

[Android 构建脚本](android/build.sh) 需要 JDK 17、Android SDK Platform 35、Build Tools 35.0.0 和 zip。配置 ANDROID_HOME 后在 Bash 运行 `bash android/build.sh`，按提示创建自己的测试签名。Windows 便携版内附原生窗口的 C 源码和构建说明，源码版默认使用系统浏览器。

在项目根目录执行以下命令。已有虚拟环境时可直接使用其中的 Python。

```sh
python -m pip install --only-binary=:all: -r requirements.txt
python setup_models.py
python -m unittest discover -s tests -v
python run.py
```

运行 `python scripts/samples.py` 可重新识别示例。运行 `python scripts/standalone.py MathLink-Demo.html` 可导出单文件离线演示。静态演示不接收新照片。

当前重点是印刷体数学公式。手写、模糊、反光、密集排版、跨行推导可能漏检、合并或误分，部分 LaTeX 命令也可能无法预览。请以原图为准。

## 参考与依赖

- 使用场景参考 [Latex-plugin-for-Typora](https://github.com/Winston2351/Latex-plugin-for-Typora)。
- 公式检测和识别分别使用 [Pix2Text MFD 1.5](https://huggingface.co/breezedeus/pix2text-mfd-1.5) 和 [MFR 1.5](https://huggingface.co/breezedeus/pix2text-mfr-1.5)，见 [上游许可](models/LICENSE)。Windows 完整版已含模型，源码版在首次启动时获取权重。
- 预览使用 [KaTeX](static/katex/LICENSE)，扫码使用 [jsQR](static/jsQR-LICENSE)。其余 Python 依赖列于 [requirements.txt](requirements.txt)。
