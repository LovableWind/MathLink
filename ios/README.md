# MathLink iOS 测试工程

工程面向 iOS 16 及以上。此包是源代码，尚未在 macOS 或 iPhone 编译验证，不能直接安装。

1. 在 Mac 上完整解压。保留 ios 与 static 的相对位置，使用 Xcode 打开 ios/MathLink.xcodeproj。
2. 选择 MathLink target，在 Signing & Capabilities 中选择开发团队，改为自己可用的唯一 Bundle ID。
3. 选择已授权的 iPhone，使用 Xcode 运行。允许相机与本地网络权限。
4. 电脑启动工作台。在 App 内扫描配对二维码，输入六位数字。若无法使用实时相机，就用系统拍照或从相册选择，二维码尽量占满取景框。
5. 双端接入同一可信 Wi-Fi。扫码获取当前电脑临时证书的 SHA-256，App 内通过 URLSession 核对，证书变化后需重新扫码。

只需手机和 Windows 电脑时，另有浏览器测试入口。限能核对证书指纹的浏览器，详见电脑包说明。浏览器的配对和 App 的配对会相互占用，重新配对前先在电脑端断开。
