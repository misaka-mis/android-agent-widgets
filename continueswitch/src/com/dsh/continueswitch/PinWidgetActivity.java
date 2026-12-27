package com.dsh.continueswitch;

import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;

/** 向桌面发起添加「继续开关」小部件的系统请求。 */
public final class PinWidgetActivity extends Activity {
    private boolean requested;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (requested) {
            return;
        }
        requested = true;
        AppWidgetManager manager = AppWidgetManager.getInstance(this);
        boolean ok = false;
        if (manager.isRequestPinAppWidgetSupported()) {
            ok = manager.requestPinAppWidget(
                    new ComponentName(this, WidgetProvider.class), null, null);
        }
        Core.toast(getApplicationContext(), ok
                ? "请在弹窗中点「添加」放置继续开关小部件"
                : "当前桌面不支持自动添加小部件，可长按桌面手动添加，或直接用桌面图标");
        new Handler(Looper.getMainLooper()).postDelayed(this::finish, 800);
    }
}
