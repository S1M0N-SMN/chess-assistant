package org.test.chessbot;

import android.accessibilityservice.AccessibilityService;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.os.Build;
import android.view.Display;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;

import java.io.ByteArrayOutputStream;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

public class ChessAccessibilityService extends AccessibilityService {

    private WindowManager windowManager;
    private OverlayView overlayView;
    private final Executor executor = Executors.newSingleThreadExecutor();
    private long lastCaptureTime = 0;

    public static byte[] latestScreenBytes = null;
    public static String currentGamePackage = "";
    public static float[] arrowCoords = null;

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        windowManager = (WindowManager) getSystemService(WINDOW_SERVICE);
        overlayView = new OverlayView(this);

        WindowManager.LayoutParams params = new WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE,
            PixelFormat.TRANSLUCENT
        );
        windowManager.addView(overlayView, params);
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null || event.getPackageName() == null) return;
        String pkg = event.getPackageName().toString();

        if (!pkg.contains("chess")) {
            arrowCoords = null;
            if (overlayView != null) overlayView.postInvalidate();
            return;
        }

        currentGamePackage = pkg;
        long now = System.currentTimeMillis();
        if (now - lastCaptureTime > 1200) {
            lastCaptureTime = now;
            captureScreenToMemory();
        }
    }

    private void captureScreenToMemory() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            takeScreenshot(Display.DEFAULT_DISPLAY, executor, new TakeScreenshotCallback() {
                @Override
                public void onSuccess(ScreenshotResult result) {
                    Bitmap bitmap = Bitmap.wrapHardwareBuffer(
                        result.getHardwareBuffer(), result.getColorSpace()
                    );
                    if (bitmap != null) {
                        Bitmap copy = bitmap.copy(Bitmap.Config.ARGB_8888, false);
                        ByteArrayOutputStream stream = new ByteArrayOutputStream();
                        copy.compress(Bitmap.CompressFormat.PNG, 90, stream);
                        latestScreenBytes = stream.toByteArray();
                        copy.recycle();
                        bitmap.recycle();
                    }
                    result.getHardwareBuffer().close();
                    if (overlayView != null) overlayView.postInvalidate();
                }

                @Override
                public void onFailure(int errorCode) {}
            });
        }
    }

    @Override
    public void onInterrupt() {}

    @Override
    public void onDestroy() {
        super.onDestroy();
        if (windowManager != null && overlayView != null) {
            windowManager.removeView(overlayView);
        }
    }

    private static class OverlayView extends View {
        private final Paint paint = new Paint();

        public OverlayView(android.content.Context context) {
            super(context);
            paint.setColor(Color.argb(200, 0, 230, 118));
            paint.setStrokeWidth(16f);
            paint.setStyle(Paint.Style.STROKE);
            paint.setStrokeCap(Paint.Cap.ROUND);
            paint.setAntiAlias(true);
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            if (arrowCoords != null && arrowCoords.length == 4) {
                canvas.drawLine(arrowCoords[0], arrowCoords[1], arrowCoords[2], arrowCoords[3], paint);
                canvas.drawCircle(arrowCoords[2], arrowCoords[3], 22f, paint);
            }
        }
    }
}
