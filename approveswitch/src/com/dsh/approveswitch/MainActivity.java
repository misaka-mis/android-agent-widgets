package com.dsh.approveswitch;

import android.app.Activity;
import android.content.Context;
import android.os.Bundle;

/** 从桌面图标启动：透明界面，一键切换 Dot 权限自动确认开关，然后退出。 */
public final class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        final Context app = getApplicationContext();
        new Thread(() -> {
            ToggleCore.Result r = ToggleCore.toggle(app);
            ToggleCore.toast(app, r.message);
            runOnUiThread(this::finish);
        }, "approve-toggle").start();
    }
}
