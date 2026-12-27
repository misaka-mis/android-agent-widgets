package com.dsh.continueswitch;

import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.SharedPreferences;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import android.widget.Toast;

import java.io.BufferedReader;
import java.io.File;
import java.io.InputStreamReader;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/** 通过 root 脚本 /data/adb/dotapprove.sh 控制容器内的 Dot 权限自动确认 watcher。 */
final class ApproveCore {
    private static final String TAG = "ApproveSwitch";
    private static final String SCRIPT = "/data/adb/dotapprove.sh";
    static final String ACTION_TOGGLE = "com.dsh.continueswitch.APPROVE_TOGGLE";
    private static final String PREFS = "approve_state";
    private static final String KEY_ON = "on";
    private static final AtomicBoolean BUSY = new AtomicBoolean(false);
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    static final class Result {
        final boolean ok;
        final boolean on;
        final String message;

        Result(boolean ok, boolean on, String message) {
            this.ok = ok;
            this.on = on;
            this.message = message;
        }
    }

    private static final class ExecResult {
        final int code;
        final String out;

        ExecResult(int code, String out) {
            this.code = code;
            this.out = out;
        }
    }

    private ApproveCore() {
    }

    private static ExecResult runRoot(String arg) {
        String su = "su";
        for (String candidate : new String[]{
                "/product/bin/su", "/debug_ramdisk/su", "/system/bin/su", "/system/xbin/su"}) {
            if (new File(candidate).exists()) {
                su = candidate;
                break;
            }
        }
        Process p = null;
        try {
            p = new ProcessBuilder(su, "-c", SCRIPT + " " + arg)
                    .redirectErrorStream(true)
                    .start();
            final Process proc = p;
            final StringBuilder out = new StringBuilder();
            Thread reader = new Thread(() -> {
                try (BufferedReader br = new BufferedReader(
                        new InputStreamReader(proc.getInputStream()))) {
                    String line;
                    while ((line = br.readLine()) != null) {
                        out.append(line).append('\n');
                    }
                } catch (Exception ignored) {
                }
            }, "approve-reader");
            reader.setDaemon(true);
            reader.start();
            if (!p.waitFor(20, TimeUnit.SECONDS)) {
                p.destroyForcibly();
                return new ExecResult(-1, "执行超时");
            }
            reader.join(1500);
            return new ExecResult(p.exitValue(), out.toString().trim());
        } catch (Exception e) {
            if (p != null) {
                p.destroyForcibly();
            }
            return new ExecResult(-1, "执行失败: " + e.getMessage());
        }
    }

    private static String resultToken(String text) {
        if (text == null) {
            return "";
        }
        String token = "";
        for (String line : text.split("\n")) {
            line = line.trim();
            if ("ON".equals(line) || "OFF".equals(line)) {
                token = line;
            }
        }
        return token;
    }

    /** 返回 true=自动确认运行中, false=已关闭, null=无法确定。 */
    static Boolean queryState() {
        ExecResult r = runRoot("status");
        if (r.code == 0) {
            return Boolean.TRUE;
        }
        if (r.code == 3) {
            return Boolean.FALSE;
        }
        Log.w(TAG, "status failed code=" + r.code + " out=" + r.out);
        return null;
    }

    static boolean cachedOn(Context context) {
        SharedPreferences sp = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
        return sp.getBoolean(KEY_ON, false);
    }

    static void save(Context context, boolean on) {
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
                .edit().putBoolean(KEY_ON, on).apply();
    }

    static Result toggle(Context context) {
        if (!BUSY.compareAndSet(false, true)) {
            return new Result(false, cachedOn(context), "正在切换，请稍候");
        }
        try {
            ExecResult r = runRoot("toggle");
            String token = resultToken(r.out);
            if (r.code == 0 && !token.isEmpty()) {
                boolean on = "ON".equals(token);
                save(context, on);
                updateWidgets(context, on);
                Log.i(TAG, "toggle ok -> " + token);
                return new Result(true, on,
                        on ? "Dot 权限自动确认：已开启" : "Dot 权限自动确认：已关闭");
            }
            Log.w(TAG, "toggle failed code=" + r.code + " out=" + r.out);
            String detail = r.out.isEmpty() ? ("退出码 " + r.code) : r.out;
            return new Result(false, cachedOn(context), "权限开关失败：" + detail);
        } finally {
            BUSY.set(false);
        }
    }

    static void updateWidgets(Context context, boolean on) {
        AppWidgetManager manager = AppWidgetManager.getInstance(context);
        ComponentName name = new ComponentName(context, ApproveWidgetProvider.class);
        int[] ids = manager.getAppWidgetIds(name);
        if (ids == null || ids.length == 0) {
            return;
        }
        for (int id : ids) {
            manager.updateAppWidget(id, ApproveWidgetProvider.build(context, on));
        }
    }

    static void toast(Context context, String message) {
        final Context app = context.getApplicationContext();
        MAIN.post(() -> Toast.makeText(app, message, Toast.LENGTH_SHORT).show());
    }
}
