package com.dsh.continueswitch;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** 桌面小部件点击后的切换入口。 */
public final class ToggleReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null || !Core.ACTION_TOGGLE.equals(intent.getAction())) {
            return;
        }
        final PendingResult pending = goAsync();
        final Context app = context.getApplicationContext();
        new Thread(() -> {
            try {
                Core.Result r = Core.toggle(app);
                Core.toast(app, r.message);
            } finally {
                pending.finish();
            }
        }, "cs-widget-toggle").start();
    }
}
