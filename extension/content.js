// Initialize state
let spoilersFound = false;
let currentSettings = {
    sensitivity: 'medium',
    action: 'highlight',
    notify: true
};

// Load settings
chrome.storage.sync.get({
    sensitivity: 'medium',
    action: 'highlight',
    notify: true
}, function(items) {
    currentSettings = items;
});

// Listen for messages from popup
chrome.runtime.onMessage.addListener(function(request, sender, sendResponse) {
    if (request.action === 'scanPage') {
        currentSettings = request.settings;
        scanPage();
        sendResponse({success: true});
    } else if (request.action === 'getStatus') {
        sendResponse({spoilersFound: spoilersFound});
    }
    return true;
});

// Main scanning function
async function scanPage() {
    const textNodes = getTextNodes(document.body);
    let spoilerCount = 0;

    for (const node of textNodes) {
        const text = node.textContent.trim();
        if (text.length > 10) { // Only analyze substantial text
            const result = await analyzeText(text);
            if (result.is_spoiler) {
                spoilerCount++;
                handleSpoiler(node, result);
            }
        }
    }

    spoilersFound = spoilerCount > 0;
    
    // Notify popup of results
    chrome.runtime.sendMessage({
        type: 'scanResult',
        spoilersFound: spoilersFound
    });

    // Show notification if enabled
    if (currentSettings.notify && spoilerCount > 0) {
        showNotification(spoilerCount);
    }
}

// Get all text nodes in the document
function getTextNodes(node) {
    const textNodes = [];
    if (node.nodeType === 3) { // Text node
        textNodes.push(node);
    } else {
        const children = node.childNodes;
        for (let i = 0; i < children.length; i++) {
            textNodes.push(...getTextNodes(children[i]));
        }
    }
    return textNodes;
}

// Analyze text using MovieShield backend
async function analyzeText(text) {
    try {
        const response = await fetch('http://localhost:5000/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                text: text,
                sensitivity: currentSettings.sensitivity
            })
        });

        if (!response.ok) {
            console.error('Error analyzing text:', response.statusText);
            return { is_spoiler: false };
        }

        const result = await response.json();
        return result;
    } catch (error) {
        console.error('Error calling backend:', error);
        return { is_spoiler: false };
    }
}

// Handle spoiler text based on settings
function handleSpoiler(node, result) {
    const parent = node.parentNode;
    
    switch (currentSettings.action) {
        case 'highlight':
            const span = document.createElement('span');
            span.style.backgroundColor = 'rgba(255, 0, 0, 0.2)';
            span.style.padding = '2px';
            span.style.borderRadius = '3px';
            span.title = `Spoiler detected (${(result.confidence * 100).toFixed(0)}% confidence)`;
            parent.replaceChild(span, node);
            span.appendChild(node);
            break;

        case 'blur':
            const blurSpan = document.createElement('span');
            blurSpan.style.filter = 'blur(5px)';
            blurSpan.style.transition = 'filter 0.3s';
            blurSpan.title = 'Hover to reveal (Spoiler detected)';
            blurSpan.onmouseover = () => blurSpan.style.filter = 'none';
            blurSpan.onmouseout = () => blurSpan.style.filter = 'blur(5px)';
            parent.replaceChild(blurSpan, node);
            blurSpan.appendChild(node);
            break;

        case 'hide':
            const hideSpan = document.createElement('span');
            hideSpan.style.display = 'none';
            hideSpan.title = 'Spoiler detected';
            parent.replaceChild(hideSpan, node);
            hideSpan.appendChild(node);
            break;
    }
}

// Show notification
function showNotification(spoilerCount) {
    const notification = document.createElement('div');
    notification.style.cssText = `
        position: fixed;
        top: 20px;
        right: 20px;
        background-color: #ff4444;
        color: white;
        padding: 15px;
        border-radius: 5px;
        z-index: 10000;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2);
        font-family: Arial, sans-serif;
    `;
    notification.textContent = `🚨 ${spoilerCount} potential spoiler${spoilerCount > 1 ? 's' : ''} detected on this page`;
    
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.style.opacity = '0';
        notification.style.transition = 'opacity 0.5s';
        setTimeout(() => notification.remove(), 500);
    }, 5000);
}

// Initial scan when page loads
window.addEventListener('load', () => {
    setTimeout(scanPage, 2000); // Wait for page to fully load
}); 