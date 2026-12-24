import SwiftUI
import WebKit
import CryptoKit
import Security

@main
struct MathLink: App {
    var body: some Scene {
        WindowGroup {
            CameraView().background(Color(red: 0.063, green: 0.176, blue: 0.157))
        }
    }
}

struct CameraView: UIViewRepresentable {
    func makeCoordinator() -> Coordinator { Coordinator() }
    func makeUIView(context: Context) -> WKWebView {
        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true
        config.mediaTypesRequiringUserActionForPlayback = []
        config.websiteDataStore = .nonPersistent()
        config.userContentController.add(context.coordinator, name: "mathlink")
        let view = WKWebView(frame: .zero, configuration: config)
        view.navigationDelegate = context.coordinator
        view.isOpaque = false
        if let page = Bundle.main.url(forResource: "mobile", withExtension: "html") {
            view.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
        }
        return view
    }
    func updateUIView(_ view: WKWebView, context: Context) {}
    static func dismantleUIView(_ view: WKWebView, coordinator: Coordinator) {
        view.configuration.userContentController.removeScriptMessageHandler(forName: "mathlink")
    }
}

final class PinnedConnection: NSObject, URLSessionDelegate, URLSessionTaskDelegate {
    let fingerprint: String
    init(_ digest: String) { fingerprint = digest; super.init() }

    func urlSession(_ session: URLSession, didReceive challenge: URLAuthenticationChallenge,
                    completionHandler: @escaping (URLSession.AuthChallengeDisposition, URLCredential?) -> Void) {
        guard challenge.protectionSpace.authenticationMethod == NSURLAuthenticationMethodServerTrust,
              let trust = challenge.protectionSpace.serverTrust,
              let chain = SecTrustCopyCertificateChain(trust) as? [SecCertificate],
              let leaf = chain.first else {
            completionHandler(.cancelAuthenticationChallenge, nil)
            return
        }
        let digest = SHA256.hash(data: SecCertificateCopyData(leaf) as Data)
            .map { String(format: "%02x", $0) }.joined()
        guard fingerprint == digest else {
            completionHandler(.cancelAuthenticationChallenge, nil)
            return
        }
        completionHandler(.useCredential, URLCredential(trust: trust))
    }
    func urlSession(_ session: URLSession, task: URLSessionTask,
                    willPerformHTTPRedirection response: HTTPURLResponse, newRequest request: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}

final class Coordinator: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction,
                 decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(action.request.url?.isFileURL == true ? .allow : .cancel)
    }
    func userContentController(_ userContentController: WKUserContentController,
                               didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, let view = message.webView, view.url?.isFileURL == true,
              let raw = message.body as? String,
              let data = raw.data(using: .utf8),
              let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let id = obj["id"] as? Int, let base = obj["server"] as? String,
              let pin = obj["pin"] as? String, let action = obj["action"] as? String,
              ["pair","photo"].contains(action) else { return }
        func reply(_ status: Int, _ body: String) {
            DispatchQueue.main.async {
                view.callAsyncJavaScript("window.receive(id, status, body)",
                    arguments: ["id": id, "status": status, "body": body], in: nil, in: .page,
                    completionHandler: nil)
            }
        }
        guard let url = URL(string: base + "/" + action), let host = url.host,
              base == "https://" + host + ":8473" else { reply(0, "地址不正确"); return }
        let parts = host.split(separator: ".").compactMap { UInt8($0) }
        guard parts.count == 4, parts.map({String($0)}).joined(separator: ".") == host,
              parts[0] == 10 || (parts[0] == 192 && parts[1] == 168) ||
              (parts[0] == 172 && (16...31).contains(parts[1])) else { reply(0, "需要局域网地址"); return }
        var r = URLRequest(url: url, timeoutInterval: 180)
        r.httpMethod = "POST"
        if action == "pair" {
            r.setValue(obj["ticket"] as? String, forHTTPHeaderField: "X-Ticket")
            r.setValue(obj["code"] as? String, forHTTPHeaderField: "X-Code")
        } else {
            r.setValue("image/jpeg", forHTTPHeaderField: "Content-Type")
            r.setValue(obj["key"] as? String, forHTTPHeaderField: "X-Key")
            r.setValue(obj["mode"] as? String, forHTTPHeaderField: "X-Mode")
            r.httpBody = Data(base64Encoded: obj["jpeg"] as? String ?? "")
        }
        let config = URLSessionConfiguration.ephemeral
        config.urlCache = nil
        config.httpCookieStorage = nil
        let session = URLSession(configuration: config, delegate: PinnedConnection(pin), delegateQueue: nil)
        session.dataTask(with: r) { data, response, _ in
            defer { session.finishTasksAndInvalidate() }
            guard let bytes = data, let res = response as? HTTPURLResponse else {
                reply(0, "请检查本地网络权限、电脑防火墙和配对二维码")
                return
            }
            reply(res.statusCode, String(decoding: bytes, as: UTF8.self))
        }.resume()
    }
}
