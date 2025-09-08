// Listen for installation
chrome.runtime.onInstalled.addListener(function() {
    // Set default settings
    chrome.storage.sync.set({
        sensitivity: 'medium',
        action: 'highlight',
        notify: true
    });
});

// Listen for messages from content script
chrome.runtime.onMessage.addListener(function(request, sender, sendResponse) {
    if (request.type === 'scanResult') {
        // Update extension icon based on spoiler detection
        const iconPath = request.spoilersFound ? 
            'icons/icon_warning.png' : 
            'icons/icon_safe.png';
        
        chrome.action.setIcon({
            path: iconPath,
            tabId: sender.tab.id
        });
    }
}); 