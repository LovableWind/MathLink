package local.mathlink.camera;
import android.app.Activity;
import android.os.Bundle;
import android.net.Uri;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.webkit.*;
import android.util.Base64;
import android.view.WindowInsets;
import java.io.*;
import java.net.*;
import java.security.MessageDigest;
import java.security.cert.X509Certificate;
import java.security.cert.CertificateException;
import java.util.concurrent.*;
import javax.net.ssl.*;
import org.json.JSONObject;

public class Main extends Activity {
    private static final String ROOT="https://appassets.androidplatform.net/";
    private final ExecutorService pool=Executors.newSingleThreadExecutor();
    private WebView web;
    private PermissionRequest camera;
    private ValueCallback<Uri[]> chooser;
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        web=new WebView(this);
        web.setBackgroundColor(0xff102d28);
        if(android.os.Build.VERSION.SDK_INT>=35)web.setOnApplyWindowInsetsListener((v,i)->{
            android.graphics.Insets pad=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
            v.setPadding(pad.left,pad.top,pad.right,pad.bottom);return i;
        });
        setContentView(web);
        WebSettings s=web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.setWebViewClient(new WebViewClient(){
            public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){return true;}
            public WebResourceResponse shouldInterceptRequest(WebView v,WebResourceRequest r){
                String url=r.getUrl().toString();
                if(url.matches("https://appassets\\.androidplatform\\.net/(mobile\\.html|mobile\\.css|mobile\\.js|jsQR\\.js)")){
                    String mime=url.endsWith(".html")?"text/html":url.endsWith(".js")?"text/javascript":"text/css";
                    try{return new WebResourceResponse(mime,"UTF-8",getAssets().open(url.substring(ROOT.length())));}
                    catch(Exception ignored){}
                }
                return new WebResourceResponse("text/plain","UTF-8",null);
            }
        });
        web.setWebChromeClient(new WebChromeClient(){
            public void onPermissionRequest(PermissionRequest req){
                if(!"https".equals(req.getOrigin().getScheme())||!"appassets.androidplatform.net".equals(req.getOrigin().getHost())||camera!=null){req.deny();return;}
                if(checkSelfPermission("android.permission.CAMERA")==PackageManager.PERMISSION_GRANTED)
                    req.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
                else{
                    camera=req;
                    requestPermissions(new String[]{"android.permission.CAMERA"},10);
                }
            }
            public void onPermissionRequestCanceled(PermissionRequest req){if(camera==req)camera=null;}
            public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> callback,FileChooserParams p){
                if(chooser!=null)chooser.onReceiveValue(null);
                chooser=callback;
                Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("image/*");
                try{startActivityForResult(i,11);}catch(Exception e){chooser.onReceiveValue(null);chooser=null;}
                return true;
            }
        });
        web.addJavascriptInterface(new Bridge(),"MathLinkNative");
        web.loadUrl(ROOT+"mobile.html");
    }
    @Override public void onRequestPermissionsResult(int n,String[] names,int[] results){
        super.onRequestPermissionsResult(n,names,results);
        if(camera==null)return;
        if(n==10 && results.length>0 && results[0]==PackageManager.PERMISSION_GRANTED)
            camera.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
        else camera.deny();
        camera=null;
    }
    @Override protected void onActivityResult(int n,int result,Intent data){
        super.onActivityResult(n,result,data);
        if(n==11&&chooser!=null){
            Uri u=(data!=null&&result==RESULT_OK)?data.getData():null;
            chooser.onReceiveValue(u!=null&&"content".equals(u.getScheme())?new Uri[]{u}:null);
            chooser=null;
        }
    }
    @Override protected void onDestroy(){pool.shutdownNow();web.destroy();super.onDestroy();}
    class Bridge {
        @JavascriptInterface public void postMessage(String text){
            if(text.length()>8000000)return;
            pool.execute(()->perform(text));
        }
    }
    void reply(int id,int status,String msg){
        runOnUiThread(()->{if(!isDestroyed())web.evaluateJavascript("window.receive("+id+","+status+","+JSONObject.quote(msg)+")",null);});
    }
    private static SSLSocketFactory pinned(String hash)throws Exception {
        X509TrustManager trust=new X509TrustManager(){
            public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
            public void checkClientTrusted(X509Certificate[] chain,String auth)throws CertificateException{throw new CertificateException();}
            public void checkServerTrusted(X509Certificate[] chain,String auth)throws CertificateException{
                try{
                    chain[0].checkValidity();
                    byte[] digest=MessageDigest.getInstance("SHA-256").digest(chain[0].getEncoded());
                    StringBuilder out=new StringBuilder();
                    for(byte b:digest)out.append(String.format(java.util.Locale.US,"%02x",b&255));
                    if(!out.toString().equals(hash))throw new CertificateException();
                }catch(Exception ex){throw new CertificateException(ex);}
            }
        };
        SSLContext ctx=SSLContext.getInstance("TLS");
        ctx.init(null,new TrustManager[]{trust},null);
        return ctx.getSocketFactory();
    }
    void perform(String text){
        int id=0;
        HttpsURLConnection conn=null;
        try{
            JSONObject req=new JSONObject(text);
            id=req.getInt("id");
            String base=req.getString("server"),act=req.getString("action");
            if(!base.matches("https://[0-9]{1,3}(\\.[0-9]{1,3}){3}:8473")||!(act.equals("pair")||act.equals("photo")))throw new IOException();
            URL url=new URL(base+"/"+act);
            InetAddress a=InetAddress.getByName(url.getHost());
            if(!a.isSiteLocalAddress()||!url.getHost().equals(a.getHostAddress()))throw new IOException();
            conn=(HttpsURLConnection)url.openConnection(Proxy.NO_PROXY);
            conn.setSSLSocketFactory(pinned(req.getString("pin")));
            conn.setInstanceFollowRedirects(false);
            conn.setUseCaches(false);
            conn.setConnectTimeout(6000);conn.setReadTimeout(180000);
            conn.setRequestMethod("POST");conn.setDoOutput(true);
            byte[] body=new byte[0];
            if(act.equals("pair")){
                conn.setRequestProperty("X-Ticket",req.getString("ticket"));
                conn.setRequestProperty("X-Code",req.getString("code"));
            }else{
                conn.setRequestProperty("X-Key",req.getString("key"));
                conn.setRequestProperty("X-Mode",req.getString("mode"));
                conn.setRequestProperty("Content-Type","image/jpeg");
                body=Base64.decode(req.getString("jpeg"),Base64.DEFAULT);
            }
            conn.setFixedLengthStreamingMode(body.length);
            try(OutputStream out=conn.getOutputStream()){out.write(body);}
            int code=conn.getResponseCode();
            try(InputStream in=code>=400?conn.getErrorStream():conn.getInputStream()){
                ByteArrayOutputStream out=new ByteArrayOutputStream();
                byte[] buf=new byte[4096];int n;
                while((n=in.read(buf))!=-1){
                    if(out.size()+n>262144)throw new IOException();
                    out.write(buf,0,n);
                }
                reply(id,code,out.toString("UTF-8"));
            }
        }catch(Exception ex){reply(id,0,"无法连接，请检查同一 Wi-Fi、电脑防火墙与二维码有效性。");}
        finally{if(conn!=null)conn.disconnect();}
    }
}
