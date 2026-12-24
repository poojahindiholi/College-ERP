/**
 * AI Chatbot Widget for Student Support
 * Handles UI interactions, AJAX calls, and message rendering.
 */

(function() {
    'use strict';

    // DOM Elements
    const toggleBtn = document.getElementById('chatbot-toggle');
    const chatbotContainer = document.getElementById('chatbot-container');
    const messagesArea = document.getElementById('chatbot-messages');
    const inputField = document.getElementById('chatbot-input');
    const sendBtn = document.getElementById('chatbot-send');

    // State
    let isOpen = false;
    let isLoading = false;

    // Initialize
    document.addEventListener('DOMContentLoaded', function() {
        if (!toggleBtn || !chatbotContainer) return;

        toggleBtn.addEventListener('click', toggleChat);
        sendBtn.addEventListener('click', handleSend);
        inputField.addEventListener('keydown', function(e) {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
            }
        });

        // Quick action chips
        document.querySelectorAll('.quick-chip').forEach(function(chip) {
            chip.addEventListener('click', function() {
                const query = this.getAttribute('data-query');
                if (query) {
                    inputField.value = query;
                    handleSend();
                }
            });
        });
    });

    function toggleChat() {
        isOpen = !isOpen;
        chatbotContainer.classList.toggle('open', isOpen);
        toggleBtn.classList.toggle('open', isOpen);

        if (isOpen) {
            inputField.focus();
            scrollToBottom();
        }
    }

    function handleSend() {
        const query = inputField.value.trim();
        if (!query || isLoading) return;

        // Add user message
        addMessage(query, 'user');
        inputField.value = '';

        // Show loading
        showLoading();

        // Send API request
        sendQuery(query)
            .then(function(data) {
                hideLoading();
                if (data.success) {
                    addMessage(data.response, 'bot');
                } else {
                    addMessage('⚠️ ' + (data.message || 'Something went wrong. Please try again.'), 'bot');
                }
            })
            .catch(function(error) {
                hideLoading();
                console.error('Chatbot error:', error);
                addMessage('⚠️ Unable to reach the server. Please check your connection and try again.', 'bot');
            });
    }

    function sendQuery(query) {
        return fetch('/api/chatbot/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ query: query })
        }).then(function(response) {
            return response.json();
        });
    }

    function addMessage(text, sender) {
        const msgDiv = document.createElement('div');
        msgDiv.className = 'chat-message ' + sender;

        // Convert markdown-style bold to HTML
        const formattedText = escapeHtml(text)
            .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
            .replace(/\n/g, '<br>');

        msgDiv.innerHTML = formattedText;

        // Add timestamp
        const timeDiv = document.createElement('div');
        timeDiv.className = 'message-time';
        timeDiv.textContent = getCurrentTime();
        msgDiv.appendChild(timeDiv);

        messagesArea.appendChild(msgDiv);
        scrollToBottom();
    }

    function showLoading() {
        isLoading = true;
        sendBtn.disabled = true;

        const loadingDiv = document.createElement('div');
        loadingDiv.className = 'chat-message loading';
        loadingDiv.id = 'chatbot-loading';

        const indicator = document.createElement('div');
        indicator.className = 'typing-indicator';
        indicator.innerHTML = '<span></span><span></span><span></span>';

        loadingDiv.appendChild(indicator);
        messagesArea.appendChild(loadingDiv);
        scrollToBottom();
    }

    function hideLoading() {
        isLoading = false;
        sendBtn.disabled = false;

        const loadingEl = document.getElementById('chatbot-loading');
        if (loadingEl) {
            loadingEl.remove();
        }
    }

    function scrollToBottom() {
        messagesArea.scrollTop = messagesArea.scrollHeight;
    }

    function getCurrentTime() {
        const now = new Date();
        let hours = now.getHours();
        const minutes = now.getMinutes().toString().padStart(2, '0');
        const ampm = hours >= 12 ? 'PM' : 'AM';
        hours = hours % 12;
        hours = hours ? hours : 12;
        return hours + ':' + minutes + ' ' + ampm;
    }

    function getCsrfToken() {
        const name = 'csrftoken';
        const cookies = document.cookie.split(';');
        for (let i = 0; i < cookies.length; i++) {
            let cookie = cookies[i].trim();
            if (cookie.indexOf(name + '=') === 0) {
                return cookie.substring(name.length + 1);
            }
        }
        // Fallback: try to get from hidden input
        const input = document.querySelector('input[name="csrfmiddlewaretoken"]');
        return input ? input.value : '';
    }

    function escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '<',
            '>': '>',
            '"': '"',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, function(m) { return map[m]; });
    }
})();

