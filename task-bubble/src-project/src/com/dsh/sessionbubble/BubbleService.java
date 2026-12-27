package com.dsh.sessionbubble;

import android.annotation.SuppressLint;
import android.app.*;
import android.content.*;
import android.content.pm.ServiceInfo;
import android.graphics.PixelFormat;
import android.os.*;
import android.view.*;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import org.json.JSONObject;
import java.net.HttpURLConnection;
import java.net.URL;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.concurrent.*;

/** A system-level window showing live task status from the local 8792 status bridge. */
public final class BubbleService extends Service {
    private static final String CHANNEL = "session_bubble_status";
    private static final int ORB = 68, CARD = 300, CARD_HEIGHT = 220;
    private final Handler main = new Handler(Looper.getMainLooper());
    private WindowManager wm;
    private WindowManager.LayoutParams window;
    private WebView page;
    private ScheduledExecutorService worker;
    private boolean expanded, moved;
    private int anchorX, anchorY;
    private String state = "idle", label = "任务待命", detail = "", progress = "", updated = "";

    @Override public void onCreate() {
        super.onCreate();
        TokenStore.importPrivateToken(this);
        NotificationManager notifications = getSystemService(NotificationManager.class);
        notifications.createNotificationChannel(new NotificationChannel(CHANNEL, "任务小泡泡", NotificationManager.IMPORTANCE_LOW));
        PendingIntent settings = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class),
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification notification = new Notification.Builder(this, CHANNEL)
                .setSmallIcon(android.R.drawable.ic_dialog_info).setContentTitle("任务小泡泡正在运行")
                .setContentText("点按可打开设置或关闭小泡泡").setContentIntent(settings).setOngoing(true).build();
        if (Build.VERSION.SDK_INT >= 34) startForeground(1, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        else startForeground(1, notification);
        showBubble();
        worker = Executors.newSingleThreadScheduledExecutor();
        worker.scheduleWithFixedDelay(this::poll, 0, 5, TimeUnit.SECONDS);
    }
    @Override public int onStartCommand(Intent intent, int flags, int startId) { return START_NOT_STICKY; }
    private int dp(float value) { return (int)(value * getResources().getDisplayMetrics().density + .5f); }

    @SuppressLint({"SetJavaScriptEnabled", "JavascriptInterface"})
    private void showBubble() {
        if (!android.provider.Settings.canDrawOverlays(this)) { stopSelf(); return; }
        wm = (WindowManager)getSystemService(WINDOW_SERVICE);
        page = new WebView(this);
        page.setBackgroundColor(0x00000000);
        page.setVerticalScrollBarEnabled(false); page.setHorizontalScrollBarEnabled(false);
        WebSettings settings = page.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setAllowFileAccess(false); settings.setAllowContentAccess(false);
        settings.setBlockNetworkLoads(true); settings.setDomStorageEnabled(false);
        page.addJavascriptInterface(new BubbleActions(), "Android");
        page.setWebViewClient(new WebViewClient() {
            @Override public void onPageFinished(WebView view, String url) { pushState(); }
        });
        page.setOnTouchListener(new View.OnTouchListener() {
            private float x, y; private int startX, startY;
            @Override public boolean onTouch(View view, MotionEvent event) {
                switch (event.getActionMasked()) {
                    case MotionEvent.ACTION_DOWN:
                        x=event.getRawX(); y=event.getRawY(); startX=anchorX; startY=anchorY; moved=false;
                        break;
                    case MotionEvent.ACTION_MOVE:
                        if (Math.abs(event.getRawX()-x)+Math.abs(event.getRawY()-y)>dp(8)) moved=true;
                        if (moved) {
                            android.util.DisplayMetrics m=getResources().getDisplayMetrics();
                            anchorX=Math.max(0,Math.min(m.widthPixels-dp(ORB),startX+(int)(event.getRawX()-x)));
                            anchorY=Math.max(0,Math.min(m.heightPixels-dp(ORB),startY+(int)(event.getRawY()-y)));
                            position();
                        }
                        break;
                    default: break;
                }
                return false; // WebView still receives the original orb's click and CSS effects.
            }
        });
        window = new WindowManager.LayoutParams(dp(ORB), dp(ORB), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
                PixelFormat.TRANSLUCENT);
        window.gravity = Gravity.TOP | Gravity.START;
        android.util.DisplayMetrics m=getResources().getDisplayMetrics();
        anchorX=Math.max(0,m.widthPixels-dp(ORB+12)); anchorY=Math.max(0,m.heightPixels-dp(ORB+300));
        positionValues(); wm.addView(page,window);
        try (InputStream html=getAssets().open("bubble.html"); InputStream css=getAssets().open("original-pod.css");
                InputStream demo=getAssets().open("demo-prism.css")) {
            String source=new String(html.readAllBytes(),StandardCharsets.UTF_8);
            String stylesheet=new String(css.readAllBytes(),StandardCharsets.UTF_8);
            String theme=new String(demo.readAllBytes(),StandardCharsets.UTF_8);
            page.loadDataWithBaseURL("https://bubble.invalid/",source.replace("/* ORIGINAL_DSH_CSS */",stylesheet)
                            .replace("/* DEMO_CSS */",theme),
                    "text/html","UTF-8",null);
        } catch (Exception e) {
            android.util.Log.e("SessionBubble","无法加载小泡泡界面",e); stopSelf();
        }
    }
    public final class BubbleActions {
        @JavascriptInterface public void resize(boolean value) { main.post(() -> { expanded=value; position(); }); }
        @JavascriptInterface public boolean consumeDrag() {
            boolean result=moved; moved=false; return result;
        }
    }
    private void positionValues() {
        window.width=dp(expanded?CARD:ORB); window.height=dp(expanded?CARD_HEIGHT+ORB+12:ORB);
        if (expanded) {
            window.x=Math.max(0,anchorX-dp(CARD-ORB));
            window.y=Math.max(0,anchorY-dp(CARD_HEIGHT+12));
        } else { window.x=anchorX; window.y=anchorY; }
    }
    private void position() { positionValues(); if (wm!=null && page!=null) wm.updateViewLayout(page,window); }
    private static String cleanText(String value, int limit) {
        if (value == null) return "";
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < value.length(); i++) {
            char c = value.charAt(i);
            out.append(c < 32 || c == 127 ? ' ' : c);
        }
        String text = out.toString().trim().replaceAll("\\s+", " ");
        if (text.length() > limit) text = text.substring(0, Math.max(1, limit - 1)) + "…";
        return text;
    }
    private void pushState() {
        if (page == null) return;
        page.evaluateJavascript("window.setBubbleState && window.setBubbleState("+
                JSONObject.quote(state)+","+JSONObject.quote(label)+","+JSONObject.quote(detail)+","+
                JSONObject.quote(progress)+","+JSONObject.quote(updated)+");",null);
    }
    private void update(String next, String text, String detailText, String progressText, String updatedText) {
        main.post(() -> {
            if (!next.equals(state) || !text.equals(label)) android.util.Log.i("SessionBubble","status="+next);
            state=next; label=text; detail=detailText; progress=progressText; updated=updatedText;
            pushState();
        });
    }
    private void poll() {
        HttpURLConnection conn=null;
        try {
            String token=TokenStore.load(this);
            if (token.isEmpty()) { update("idle","请在小泡泡设置中保存令牌","","",""); return; }
            conn=(HttpURLConnection)new URL("http://127.0.0.1:8792/status").openConnection();
            conn.setConnectTimeout(2500); conn.setReadTimeout(2500);
            conn.setRequestProperty("Authorization","Bearer "+token);
            int code=conn.getResponseCode();
            if (code!=200) { update("failed","状态接口返回 "+code,"","",""); return; }
            try (InputStream input=conn.getInputStream()) {
                byte[] bytes=input.readNBytes(8193);
                if (bytes.length>8192) throw new IllegalStateException("响应过长");
                JSONObject obj=new JSONObject(new String(bytes,StandardCharsets.UTF_8));
                String next=obj.optString("state","idle");
                if (!next.equals("running") && !next.equals("waiting") && !next.equals("completed") && !next.equals("failed")) next="idle";
                String text=cleanText(obj.optString("label",""),64);
                String detailText=cleanText(obj.optString("detail",""),120);
                String progressText=cleanText(obj.optString("progress",""),16);
                String updatedText=cleanText(obj.optString("updated",""),24);
                update(next,text.isEmpty()?"任务待命":text,detailText,progressText,updatedText);
            }
        } catch (Exception e) { update("failed","本机状态接口暂不可用","","",""); }
        finally { if (conn!=null) conn.disconnect(); }
    }
    @Override public void onDestroy() {
        if (worker!=null) worker.shutdownNow();
        if (page!=null && wm!=null) { wm.removeView(page); page.destroy(); page=null; }
        super.onDestroy();
    }
    @Override public IBinder onBind(Intent intent) { return null; }
}
