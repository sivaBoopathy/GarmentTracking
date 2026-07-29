/**
 * Garment Tracking Main Application JavaScript Helper
 * USB Barcode Scanner Auto Listener, AJAX Handlers, Dashboard Refresh
 */

document.addEventListener('DOMContentLoaded', function () {
    console.log("Garment Bundle Operation Tracking System Loaded.");

    // Flash Alert Auto Dismiss after 5 seconds
    const flashAlerts = document.querySelectorAll('.alert-dismissible');
    flashAlerts.forEach(function (alert) {
        setTimeout(function () {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Hardware USB Scanner Input Buffer Listener
    let scanBuffer = "";
    let lastKeyTime = Date.now();

    document.addEventListener('keydown', function (e) {
        const currentTime = Date.now();

        // If keypress interval is fast (< 40ms), it's likely a hardware USB QR/barcode scanner
        if (currentTime - lastKeyTime > 100) {
            scanBuffer = "";
        }

        lastKeyTime = currentTime;

        if (e.key === 'Enter') {
            if (scanBuffer.length > 3) {
                console.log("Hardware USB Scanner Code Detected:", scanBuffer);
                // Trigger auto-fill if on scan page
                const scanInput = document.getElementById('manualQrInput');
                if (scanInput) {
                    scanInput.value = scanBuffer;
                    const scanBtn = document.getElementById('btnSubmitScan');
                    if (scanBtn) scanBtn.click();
                }
            }
            scanBuffer = "";
        } else if (e.key.length === 1) {
            scanBuffer += e.key;
        }
    });
});

/**
 * Play Notification Audio Tone for Operations
 */
function playAudioFeedback(type) {
    try {
        const ctx = new (window.AudioContext || window.webkitAudioContext)();
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.connect(gain);
        gain.connect(ctx.destination);

        if (type === 'success') {
            osc.frequency.setValueAtTime(880, ctx.currentTime); // A5
            gain.gain.setValueAtTime(0.1, ctx.currentTime);
            osc.start();
            osc.stop(ctx.currentTime + 0.15);
        } else if (type === 'error') {
            osc.frequency.setValueAtTime(300, ctx.currentTime); // Low warning tone
            gain.gain.setValueAtTime(0.2, ctx.currentTime);
            osc.start();
            osc.stop(ctx.currentTime + 0.3);
        }
    } catch (e) {
        console.warn("Audio Context unavailable", e);
    }
}
