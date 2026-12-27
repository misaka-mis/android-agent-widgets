package com.dsh.continueswitch;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;

/** 「Dot 权限自动确认」桌面小部件：显示开关状态，点击切换。 */
public final class ApproveWidgetProvider extends AppWidgetProvider {
    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] appWidgetIds) {
        final PendingResult pending = goAsync();
        final Context app = context.getApplicationContext();
        new Thread(() -> {
            try {
                Boolean state = ApproveCore.queryState();
                boolean on;
                if (state != null) {
                    on = state;
                    ApproveCore.save(app, on);
                } else {
                    on = ApproveCore.cachedOn(app);
                }
                ApproveCore.updateWidgets(app, on);
            } finally {
                pending.finish();
            }
        }, "approve-widget-update").start();
    }

    static RemoteViews build(Context context, boolean on) {
        RemoteViews views = new RemoteViews(context.getPackageName(),
                on ? R.layout.widget_approve_on : R.layout.widget_approve_off);
        Intent intent = new Intent(context, ApproveToggleReceiver.class);
        intent.setAction(ApproveCore.ACTION_TOGGLE);
        PendingIntent pi = PendingIntent.getBroadcast(context, 1, intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        views.setOnClickPendingIntent(R.id.approve_widget_root, pi);
        return views;
    }
}
