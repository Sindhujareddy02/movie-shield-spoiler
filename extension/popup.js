document.addEventListener('DOMContentLoaded', function() {
    const statusDiv = document.getElementById('status');
    const scanButton = document.getElementById('scanButton');
    const sensitivitySelect = document.getElementById('sensitivity');
    const actionSelect = document.getElementById('action');
    const notifyCheckbox = document.getElementById('notify');

    // Load saved settings
    chrome.storage.sync.get({
        sensitivity: 'medium',
        action: 'highlight',
        notify: true
    }, function(items) {
        sensitivitySelect.value = items.sensitivity;
        actionSelect.value = items.action;
        notifyCheckbox.checked = items.notify;
    });

    // Save settings when changed
    sensitivitySelect.addEventListener('change', saveSettings);
    actionSelect.addEventListener('change', saveSettings);
    notifyCheckbox.addEventListener('change', saveSettings);

    function saveSettings() {
        chrome.storage.sync.set({
            sensitivity: sensitivitySelect.value,
            action: actionSelect.value,
            notify: notifyCheckbox.checked
        });
    }

    // Scan button click handler
    scanButton.addEventListener('click', function() {
        chrome.tabs.query({active: true, currentWindow: true}, function(tabs) {
            chrome.tabs.sendMessage(tabs[0].id, {
                action: 'scanPage',
                settings: {
                    sensitivity: sensitivitySelect.value,
                    action: actionSelect.value,
                    notify: notifyCheckbox.checked
                }
            });
        });
    });

    // Listen for scan results
    chrome.runtime.onMessage.addListener(function(request, sender, sendResponse) {
        if (request.type === 'scanResult') {
            updateStatus(request.spoilersFound);
        }
    });

    function updateStatus(spoilersFound) {
        if (spoilersFound) {
            statusDiv.textContent = '🚨 Spoilers detected!';
            statusDiv.className = 'status inactive';
        } else {
            statusDiv.textContent = '✅ No spoilers detected';
            statusDiv.className = 'status active';
        }
    }

    // Initial status check
    chrome.tabs.query({active: true, currentWindow: true}, function(tabs) {
        chrome.tabs.sendMessage(tabs[0].id, {action: 'getStatus'}, function(response) {
            if (response) {
                updateStatus(response.spoilersFound);
            }
        });
    });
}); 