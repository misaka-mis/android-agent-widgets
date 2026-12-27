package com.dsh.continueswitch;

import android.app.Activity;
import android.content.Context;
import android.os.Bundle;

/** 从桌面图标启动：透明界面，直接切换自动「继续」开关，然后退出。 */
public final class MainActivity extends Activity {
    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        final Context app = getApplicationContext();
        new Thread(() -> {
            Core.Result r = Core.toggle(app);
            Core.toast(app, r.message);
            runOnUiThread(this::finish);
        }, "cs-toggle").start();
    }
}
