package com.dsh.sessionbubble;

import android.app.Activity;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private EditText token;
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(24), dp(32), dp(24), dp(24));
        root.setGravity(Gravity.CENTER_VERTICAL);
        root.setBackgroundColor(0xfff6f8fa);
        TextView title = new TextView(this);
        title.setText("任务小泡泡"); title.setTextSize(24); title.setTextColor(0xff202830);
        root.addView(title);
        TextView help = new TextView(this);
        help.setText("悬浮在手机桌面和其他应用上方，轻点查看实时任务状态，按住拖动。只连接本机 127.0.0.1:8792，不发送消息。");
        help.setTextSize(15); help.setTextColor(0xff596570); help.setPadding(0, dp(16), 0, dp(16));
        root.addView(help);
        token = new EditText(this);
        token.setSingleLine(true);
        token.setInputType(129);
        token.setHint(TokenStore.hasToken(this) ? "令牌已保存（输入可替换）" : "本机状态桥令牌");
        root.addView(token, new LinearLayout.LayoutParams(-1, -2));
        root.addView(button("保存令牌", () -> {
            TokenStore.save(this, token.getText().toString().trim()); token.setText(""); token.setHint("令牌已安全保存");
        }));
        root.addView(button("启动手机小泡泡", () -> {
            if (!Settings.canDrawOverlays(this)) {
                startActivity(new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + getPackageName())));
                return;
            }
            startForegroundService(new Intent(this, BubbleService.class));
        }));
        root.addView(button("关闭手机小泡泡", () -> stopService(new Intent(this, BubbleService.class))));
        setContentView(root);
    }
    private int dp(float d) { return (int)(d * getResources().getDisplayMetrics().density + .5f); }
    private Button button(String text, Runnable action) {
        Button b = new Button(this); b.setText(text); b.setAllCaps(false); b.setMinHeight(dp(48));
        b.setOnClickListener(v -> action.run()); return b;
    }
}
