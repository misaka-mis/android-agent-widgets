package com.dsh.continueswitch;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** 「Dot 权限自动确认」小部件点击后的切换入口。 */
public final class ApproveToggleReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null || !ApproveCore.ACTION_TOGGLE.equals(intent.getAction())) {
            return;
        }
        final PendingResult pending = goAsync();
        final Context app = context.getApplicationContext();
        new Thread(() -> {
            try {
                ApproveCore.Result r = ApproveCore.toggle(app);
                ApproveCore.toast(app, r.message);
            } finally {
                pending.finish();
            }
        }, "approve-widget-toggle").start();
    }
}
