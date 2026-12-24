# MathLink

用手机拍下有正文、有公式的教材页，在电脑上逐条拿到可编辑、可复制的 LaTeX。识别在本机 CPU 上运行，无需云端识别 API。

![MathLink 图文混排示例。左侧原图有一条行内公式、两条独立公式，右侧是对应的预览与代码框。](docs/preview.png)

## 先看效果

**[下载单文件演示](https://github.com/LovableWind/MathLink/raw/refs/heads/main/MathLink-Demo.html)**，保存后用浏览器打开，不需要安装 Python。也可以[下载项目](https://github.com/LovableWind/MathLink/archive/refs/heads/main.zip)，完整解压后打开 [index.html](index.html)。四个示例涵盖微积分、线性代数、多条独立公式和纯文字。示例结果已由本地模型预先生成，断网也能查看。

- 点击原图中的编号可定位到对应的代码框，修改后立即预览，也能还原。
- 紫色代表行内公式，绿色代表独立公式。选择「只看独立公式」后，批量复制会跳过行内公式。
- 复制格式可选纯 LaTeX、行内 `$…$` 或独立 `$$…$$`。

## 识别自己的照片

准备 64 位 Python 3.12。Windows 安装时请保留 Python Launcher，首次运行需要联网。

1. Windows 双击 **Start.cmd**，macOS 或 Linux 在项目目录执行 `sh start.sh`。脚本会创建虚拟环境、安装依赖（含 qrcode），从 Hugging Face 下载约 200 MB 的 Pix2Text 模型并校验。首次启动请等模型就绪。
2. 默认浏览器会打开本地工作台。先点「试试图文混排」，或拖入照片、按 Ctrl+V 粘贴截图。图文混排用「多公式」，只含一条公式的截图可用单式模式。
3. 手机和电脑连入同一可信 Wi-Fi。工作台里选「更换网络」可以切换网卡。扫码后输入电脑上显示的六位配对码，再拍照或选择相册图片，识别结果会自动显示在电脑上。
4. 对照原图核对上下标、负号、分式和矩阵。漏掉的公式可以在工作台原图上拖框单独识别。使用完毕请在工作台退出，单独关闭网页可能留下本地服务。

**手机端**可在支持核验证书的浏览器中扫码试用。服务使用临时自签名 HTTPS 证书，若浏览器警告且无法与电脑「连接信息」中的 SHA-256 核对，请停止并使用配套客户端，或直接在电脑导入照片。校园网、访客 Wi-Fi 可能禁止设备互访，必要时可改用个人热点。

- [Android](android/) 提供客户端源码。安装 JDK 17、Android SDK Platform 35、Build Tools 35.0.0 与 zip，配置 ANDROID_HOME 后在 Bash 运行 `bash android/build.sh`，按提示创建自己的测试签名。
- [iOS](ios/README.md) 提供面向 iOS 16+ 的 Xcode 工程，需要 Mac 和自己的签名。尚未在 iPhone 真机验证。仓库不含已签名安装包。

## 配对与隐私

电脑工作台只监听 `127.0.0.1:8472`，手机服务在所选内网地址的 8473 端口运行。选择「仅本机」可关闭手机入口。原生客户端会根据二维码核对服务器证书指纹。

二维码含随机一次性凭据，还需输入六位码。两分钟内有效，连续输错五次失效，每次只配对一台手机。会话最长八小时，重新配对可撤销旧连接。请保管好二维码、工作台地址和插件连接码。

最近 12 张照片和结果暂存在服务内存，可在工作台清空。识别过程不向外部 OCR 服务发送图片。手机相册、剪贴板及粘贴后的文档由各自应用管理。

## Typora 可选功能

直接复制粘贴即可使用。实验性 [MathLink Bridge](mathlink-bridge/) 需要兼容的 Typora Plugin Core v2（最低 2.10.42）。Windows 用户先退出 Typora，确认已安装插件框架，再检查并运行 `Install-Typora.ps1`。安装脚本会备份框架配置。重启后在工作台点击「连接 Typora」，在编辑器按 Ctrl+Alt+M 连接。此集成尚未在真实 Typora 环境验证。

## 开发和测试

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
- 公式检测和识别分别使用 [Pix2Text MFD 1.5](https://huggingface.co/breezedeus/pix2text-mfd-1.5) 和 [MFR 1.5](https://huggingface.co/breezedeus/pix2text-mfr-1.5)，见 [上游许可](models/LICENSE)。模型权重在首次启动时获取。
- 预览使用 [KaTeX](static/katex/LICENSE)，扫码使用 [jsQR](static/jsQR-LICENSE)。其余 Python 依赖列于 [requirements.txt](requirements.txt)。
