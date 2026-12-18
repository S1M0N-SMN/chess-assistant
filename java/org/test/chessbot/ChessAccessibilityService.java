package org.test.chessbot;

import android.accessibilityservice.AccessibilityService;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.drawable.GradientDrawable;
import android.os.Build;
import android.util.TypedValue;
import android.view.Display;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.widget.LinearLayout;
import android.widget.TextView;

import java.io.ByteArrayOutputStream;
import java.util.concurrent.Executor;
import java.util.concurrent.Executors;

public class ChessAccessibilityService extends AccessibilityService {

    private WindowManager windowManager;
    private OverlayView arrowOverlay;
    private LinearLayout floatingPanel;
    private WindowManager.LayoutParams panelParams;
    private TextView moveTextView;
    private TextView pauseBtn;
    private TextView sideBtn;
    private TextView minBtn;

    private final Executor executor = Executors.newSingleThreadExecutor();
    private long lastCaptureTime = 0;
    private boolean isMinimized = false;

    public static byte[] latestScreenBytes = null;
    public static String currentGamePackage = "";
    public static float[] arrowCoords = null;
    public static String latestMoveText = "Ожидание...";
    public static boolean isPaused = false;
    public static String currentTurn = "w";

    @Override
    protected void onServiceConnected() {
        super.onServiceConnected();
        windowManager = (WindowManager) getSystemService(WINDOW_SERVICE);

        arrowOverlay = new OverlayView(this);
        WindowManager.LayoutParams arrowParams = new WindowManager.LayoutParams(
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE,
            PixelFormat.TRANSLUCENT
        );
        windowManager.addView(arrowOverlay, arrowParams);
        createFloatingPanel();
    }

    private void createFloatingPanel() {
        floatingPanel = new LinearLayout(this);
        floatingPanel.setOrientation(LinearLayout.HORIZONTAL);
        floatingPanel.setGravity(Gravity.CENTER_VERTICAL);
        floatingPanel.setPadding(dp(10), dp(6), dp(10), dp(6));

        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.argb(235, 22, 22, 26));
        bg.setCornerRadius(dp(20));
        bg.setStroke(dp(1), Color.parseColor("#E8B968"));
        floatingPanel.setBackground(bg);

        moveTextView = new TextView(this);
        moveTextView.setText("♞ Готов");
        moveTextView.setTextColor(Color.parseColor("#F5F0E6"));
        moveTextView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 13);
        moveTextView.setPadding(0, 0, dp(8), 0);

        pauseBtn = makeChipButton("⏸");
        pauseBtn.setOnClickListener(v -> {
            isPaused = !isPaused;
            pauseBtn.setText(isPaused ? "▶" : "⏸");
            if (isPaused) {
                arrowCoords = null;
                arrowOverlay.postInvalidate();
            }
        });

        sideBtn = makeChipButton("♔");
        sideBtn.setOnClickListener(v -> {
            currentTurn = currentTurn.equals("w") ? "b" : "w";
            sideBtn.setText(currentTurn.equals("w") ? "♔" : "♚");
        });

        minBtn = makeChipButton("—");
        minBtn.setOnClickListener(v -> toggleMinimize());

        floatingPanel.addView(moveTextView);
        floatingPanel.addView(pauseBtn);
        floatingPanel.addView(sideBtn);
        floatingPanel.addView(minBtn);

        panelParams = new WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        );
        panelParams.gravity = Gravity.TOP | Gravity.START;
        panelParams.x = dp(16);
        panelParams.y = dp(90);

        setupDragListener();
        windowManager.addView(floatingPanel, panelParams);
    }
    private TextView makeChipButton(String label) {
        TextView btn = new TextView(this);
        btn.setText(label);
        btn.setTextColor(Color.parseColor("#E8B968"));
        btn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        btn.setPadding(dp(8), dp(4), dp(8), dp(4));
        return btn;
    }

    private void toggleMinimize() {
        isMinimized = !isMinimized;
        int vis = isMinimized ? View.GONE : View.VISIBLE;
        moveTextView.setVisibility(vis);
        pauseBtn.setVisibility(vis);
        sideBtn.setVisibility(vis);
        minBtn.setText(isMinimized ? "♞" : "—");
    }

    private void setupDragListener() {
        floatingPanel.setOnTouchListener(new View.OnTouchListener() {
            private int initialX, initialY;
            private float initialTouchX, initialTouchY;

            @Override
            public boolean onTouch(View v, MotionEvent event) {
                switch (event.getAction()) {
                    case MotionEvent.ACTION_DOWN:
                        initialX = panelParams.x;
                        initialY = panelParams.y;
                        initialTouchX = event.getRawX();
                        initialTouchY = event.getRawY();
                        return false;
                    case MotionEvent.ACTION_MOVE:
                        panelParams.x = initialX + (int) (event.getRawX() - initialTouchX);
                        panelParams.y = initialY + (int) (event.getRawY() - initialTouchY);
                        windowManager.updateViewLayout(floatingPanel, panelParams);
                        return true;
                }
                return false;
            }
        });
    }

    private int dp(int val) {
        return (int) TypedValue.applyDimension(
            TypedValue.COMPLEX_UNIT_DIP, val, getResources().getDisplayMetrics()
        );
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event == null || event.getPackageName() == null) return;
        String pkg = event.getPackageName().toString();

        if (!pkg.contains("chess")) {
            arrowCoords = null;
            if (arrowOverlay != null) arrowOverlay.postInvalidate();
            return;
        }

        currentGamePackage = pkg;
        if (moveTextView != null && latestMoveText != null) {
            moveTextView.post(() -> moveTextView.setText(latestMoveText));
        }

        if (isPaused) return;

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
                    if (arrowOverlay != null) arrowOverlay.postInvalidate();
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
        if (windowManager != null) {
            if (arrowOverlay != null) windowManager.removeView(arrowOverlay);
            if (floatingPanel != null) windowManager.removeView(floatingPanel);
        }
    }

    private static class OverlayView extends View {
        private final Paint linePaint = new Paint();
        private final Paint headPaint = new Paint();

        public OverlayView(android.content.Context context) {
            super(context);
            int goldColor = Color.argb(220, 232, 185, 104);
            linePaint.setColor(goldColor);
            linePaint.setStrokeWidth(14f);
            linePaint.setStyle(Paint.Style.STROKE);
            linePaint.setStrokeCap(Paint.Cap.ROUND);
            linePaint.setAntiAlias(true);

            headPaint.setColor(goldColor);
            headPaint.setStyle(Paint.Style.FILL);
            headPaint.setAntiAlias(true);
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            if (arrowCoords != null && arrowCoords.length == 4) {
                float sx = arrowCoords[0], sy = arrowCoords[1];
                float ex = arrowCoords[2], ey = arrowCoords[3];
                canvas.drawLine(sx, sy, ex, ey, linePaint);

                double angle = Math.atan2(ey - sy, ex - sx);
                float headLen = 36f;
                Path path = new Path();
                path.moveTo(ex, ey);
                path.lineTo((float) (ex - headLen * Math.cos(angle - Math.PI / 6)),
                            (float) (ey - headLen * Math.sin(angle - Math.PI / 6)));
                path.lineTo((float) (ex - headLen * Math.cos(angle + Math.PI / 6)),
                            (float) (ey - headLen * Math.sin(angle + Math.PI / 6)));
                path.close();
                canvas.drawPath(path, headPaint);
            }
        }
    }
}
