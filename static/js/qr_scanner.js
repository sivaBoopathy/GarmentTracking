/**
 * QR Code Scanner Interface Engine
 * Supports Camera Stream Scan, Hardware USB Reader, File Upload, and Operation START / COMPLETE API Triggers
 */

let html5QrCode = null;
let currentBundleId = null;

document.addEventListener('DOMContentLoaded', function () {
    const scanRegion = document.getElementById('qr-reader');

    if (scanRegion && typeof Html5Qrcode !== 'undefined') {
        html5QrCode = new Html5Qrcode("qr-reader");
    }

    // Camera Scan Toggle Button
    const startCamBtn = document.getElementById('btnStartCamera');
    const stopCamBtn = document.getElementById('btnStopCamera');

    if (startCamBtn) {
        startCamBtn.addEventListener('click', startWebcamScanner);
    }
    if (stopCamBtn) {
        stopCamBtn.addEventListener('click', stopWebcamScanner);
    }

    // Manual Scan / USB Form Handler
    const scanForm = document.getElementById('formManualScan');
    if (scanForm) {
        scanForm.addEventListener('submit', function (e) {
            e.preventDefault();
            const qrVal = document.getElementById('manualQrInput').value.strip();
            if (qrVal) {
                processScannedQR(qrVal);
            }
        });
    }

    // Start Operation Button Event Listener
    const btnStartOp = document.getElementById('btnStartOperation');
    if (btnStartOp) {
        btnStartOp.addEventListener('click', handleStartOperation);
    }

    // Complete Operation Button Event Listener
    const btnCompleteOp = document.getElementById('btnCompleteOperation');
    if (btnCompleteOp) {
        btnCompleteOp.addEventListener('click', handleCompleteOperation);
    }
});

function startWebcamScanner() {
    if (!html5QrCode) return;

    const qrRegion = document.getElementById('qr-reader');
    qrRegion.style.display = 'block';

    const config = { fps: 10, qrbox: { width: 250, height: 250 } };

    html5QrCode.start(
        { facingMode: "environment" },
        config,
        onScanSuccess,
        onScanFailure
    ).then(() => {
        document.getElementById('btnStartCamera').classList.add('d-none');
        document.getElementById('btnStopCamera').classList.remove('d-none');
    }).catch(err => {
        console.error("Camera access failed:", err);
        alert("Camera permission denied or camera not available. Use manual input or USB reader.");
    });
}

function stopWebcamScanner() {
    if (html5QrCode && html5QrCode.isScanning) {
        html5QrCode.stop().then(() => {
            document.getElementById('btnStartCamera').classList.remove('d-none');
            document.getElementById('btnStopCamera').classList.add('d-none');
            document.getElementById('qr-reader').style.display = 'none';
        });
    }
}

function onScanSuccess(decodedText, decodedResult) {
    console.log("QR Code Decoded:", decodedText);
    playAudioFeedback('success');
    stopWebcamScanner();
    processScannedQR(decodedText);
}

function onScanFailure(error) {
    // Silent polling failures
}

/**
 * Send scanned QR payload to backend API
 */
function processScannedQR(qrDataString) {
    const feedbackBox = document.getElementById('scanAlertFeedback');
    feedbackBox.className = 'alert d-none';

    fetch('/api/bundle/scan', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ qr_data: qrDataString })
    })
    .then(res => res.json())
    .then(data => {
        if (!data.success) {
            playAudioFeedback('error');
            feedbackBox.className = 'alert alert-danger mb-4';
            feedbackBox.innerHTML = `<i class="fa-solid fa-triangle-exclamation me-2"></i>${data.message}`;
            document.getElementById('bundleDetailsCard').classList.add('d-none');
            return;
        }

        renderBundleScanDetails(data);
    })
    .catch(err => {
        console.error("Scan API error:", err);
    });
}

function renderBundleScanDetails(data) {
    const bundle = data.bundle;
    currentBundleId = bundle.bundle_id;

    document.getElementById('bundleDetailsCard').classList.remove('d-none');
    document.getElementById('dispBundleId').textContent = bundle.bundle_id;
    document.getElementById('dispStyle').textContent = bundle.style_no;
    document.getElementById('dispPO').textContent = bundle.po_no;
    document.getElementById('dispBuyer').textContent = bundle.buyer;
    document.getElementById('dispColor').textContent = bundle.color;
    document.getElementById('dispSize').textContent = bundle.size;
    document.getElementById('dispQty').textContent = `${bundle.quantity} Pcs`;
    document.getElementById('dispFabric').textContent = bundle.fabric;
    document.getElementById('dispCurrentDept').textContent = bundle.current_department;
    
    const statusBadge = document.getElementById('dispCurrentStatus');
    statusBadge.textContent = bundle.current_status;
    statusBadge.className = `badge badge-${bundle.current_status.toLowerCase()}`;

    // Workflow Actions Buttons
    const btnStart = document.getElementById('btnStartOperation');
    const btnComplete = document.getElementById('btnCompleteOperation');
    const workflowAlert = document.getElementById('workflowAlertMessage');

    if (data.can_start) {
        btnStart.disabled = false;
        btnStart.classList.remove('d-none');
    } else {
        btnStart.disabled = true;
        btnStart.classList.add('d-none');
    }

    if (data.can_complete) {
        btnComplete.disabled = false;
        btnComplete.classList.remove('d-none');
    } else {
        btnComplete.disabled = true;
        btnComplete.classList.add('d-none');
    }

    workflowAlert.className = 'alert alert-info mt-3';
    workflowAlert.innerHTML = `<i class="fa-solid fa-circle-info me-2"></i>${data.workflow_message}`;

    if (data.workflow_message.includes('Invalid Process')) {
        playAudioFeedback('error');
        workflowAlert.className = 'alert alert-danger mt-3';
        workflowAlert.innerHTML = `<i class="fa-solid fa-triangle-exclamation me-2"></i><strong>Invalid Process:</strong> ${data.workflow_message}`;
    }

    // Render Operation Timeline History
    const historyTable = document.getElementById('tableOperationHistoryBody');
    historyTable.innerHTML = '';

    if (data.operations && data.operations.length > 0) {
        data.operations.forEach(op => {
            const tr = document.createElement('tr');
            const statusClass = op.status === 'Completed' ? 'badge-completed' : 'badge-running';
            const delayTag = op.is_delayed ? '<span class="badge badge-delay ms-1"><i class="fa-solid fa-clock"></i> Delayed</span>' : '';

            tr.innerHTML = `
                <td><strong>${op.department}</strong></td>
                <td>${op.supervisor}</td>
                <td>${op.start_time}</td>
                <td>${op.end_time || '<span class="text-warning">In Progress...</span>'}</td>
                <td>${op.duration ? op.duration + ' mins' : '--'}</td>
                <td><span class="badge ${statusClass}">${op.status}</span>${delayTag}</td>
            `;
            historyTable.appendChild(tr);
        });
    } else {
        historyTable.innerHTML = `<tr><td colspan="6" class="text-center text-muted">No operations logged yet for this bundle.</td></tr>`;
    }
}

/**
 * START button handler
 */
function handleStartOperation() {
    if (!currentBundleId) return;

    fetch('/api/operation/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ bundle_id: currentBundleId })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            playAudioFeedback('success');
            alert(data.message);
            processScannedQR(currentBundleId);
        } else {
            playAudioFeedback('error');
            alert(data.message);
        }
    });
}

/**
 * COMPLETE button handler
 */
function handleCompleteOperation() {
    if (!currentBundleId) return;

    fetch('/api/operation/complete', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ bundle_id: currentBundleId })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            playAudioFeedback('success');
            if (data.is_delayed && data.delay_alert) {
                alert(`⚠️ ${data.delay_alert}`);
            } else {
                alert(data.message);
            }
            processScannedQR(currentBundleId);
        } else {
            playAudioFeedback('error');
            alert(data.message);
        }
    });
}
