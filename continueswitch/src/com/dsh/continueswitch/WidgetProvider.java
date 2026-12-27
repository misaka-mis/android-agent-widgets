package com.dsh.continueswitch;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.widget.RemoteViews;

/** 「继续开关」桌面小部件：显示当前状态，点击切换开/关。 */
public final class WidgetProvider extends AppWidgetProvider {
    @Override
    public void onUpdate(Context context, AppWidgetManager manager, int[] appWidgetIds) {
        final PendingResult pending = goAsync();
        final Context app = context.getApplicationContext();
        new Thread(() -> {
            try {
                Boolean state = Core.queryState();
                boolean on;
                if (state != null) {
                    on = state;
                    Core.save(app, on);
                } else {
                    on = Core.cachedOn(app);
                }
                Core.updateWidgets(app, on);
            } finally {
                pending.finish();
            }
        }, "cs-widget-update").start();
    }

    static RemoteViews build(Context context, boolean on) {
        RemoteViews views = new RemoteViews(context.getPackageName(),
                on ? R.layout.widget_switch_on : R.layout.widget_switch_off);
        Intent intent = new Intent(context, ToggleReceiver.class);
        intent.setAction(Core.ACTION_TOGGLE);
        PendingIntent pi = PendingIntent.getBroadcast(context, 0, intent,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        views.setOnClickPendingIntent(R.id.widget_root, pi);
        return views;
    }
}
