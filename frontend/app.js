/**
 * Slearnt – Frontend Application Logic
 * Handles chat, PDF upload, session management, and score rendering.
 */

// ── Session ──────────────────────────────────────────────────────────────────
/** Generate a UUID v4 to identify this browser session. */
function generateSessionId() {
    return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
        const r = (Math.random() * 16) | 0;
        const v = c === 'x' ? r : (r & 0x3) | 0x8;
        return v.toString(16);
    });
}

const SESSION_ID = generateSessionId();
let cvText = null;      // Extracted CV text (null until PDF uploaded)
let cvFilename = null;  // Original filename of uploaded CV
let isTyping = false;   // Prevent double-send while bot is replying
let scoreShown = false; // Show score card only once

// ── DOM refs ──────────────────────────────────────────────────────────────────
const messageList = document.getElementById('message-list');
const messageInput = document.getElementById('message-input');
const sendBtn = document.getElementById('send-btn');
const typingIndicator = document.getElementById('typing-indicator');
const cvFileInput = document.getElementById('cv-file-input');
const attachLabel = document.getElementById('attach-label');
const cvSection = document.getElementById('cv-section');
const cvBadge = document.getElementById('cv-badge');
const cvFilenameEl = document.getElementById('cv-filename');
const cvRemoveBtn = document.getElementById('cv-remove-btn');
const statusBadge = document.getElementById('status-badge');
const scoreCard = document.getElementById('score-card');
const scoreMeterFill = document.getElementById('score-meter-fill');
const scoreValueEl = document.getElementById('score-value');
const verdictBadge = document.getElementById('verdict-badge');
const scoreJustEl = document.getElementById('score-justification');
const suggestionChips = document.getElementById('suggestion-chips');

// ── Startup ───────────────────────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
    checkServerStatus();
    setupInput();
    setupFileUpload();
    setupChips();
});

/** Ping the server health and update the status badge. */
async function checkServerStatus() {
    try {
        const res = await fetch('/api/chat', { method: 'HEAD' });
        // Any response (even 405) means server is up
        setStatus('online');
    } catch {
        setStatus('offline');
    }
}

function setStatus(state) {
    statusBadge.textContent = '';
    const dot = document.createElement('span');
    dot.className = 'status-dot';
    statusBadge.appendChild(dot);
    statusBadge.appendChild(
        document.createTextNode(state === 'online' ? ' Online' : ' Offline')
    );
    statusBadge.className = `badge badge-status ${state === 'online' ? 'online' : ''}`;
}

// ── Input setup ───────────────────────────────────────────────────────────────
function setupInput() {
    messageInput.addEventListener('input', () => {
        // Auto-grow textarea
        messageInput.style.height = 'auto';
        messageInput.style.height = Math.min(messageInput.scrollHeight, 140) + 'px';
        // Enable send button only when non-empty
        sendBtn.disabled = messageInput.value.trim().length === 0 || isTyping;
    });

    messageInput.addEventListener('keydown', e => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            if (!sendBtn.disabled) sendMessage();
        }
    });

    sendBtn.addEventListener('click', sendMessage);
}

function setupChips() {
    suggestionChips.querySelectorAll('.chip').forEach(chip => {
        chip.addEventListener('click', () => {
            const msg = chip.dataset.msg;
            messageInput.value = msg;
            messageInput.dispatchEvent(new Event('input'));
            sendMessage();
        });
    });
}

// ── File upload ───────────────────────────────────────────────────────────────
function setupFileUpload() {
    cvFileInput.addEventListener('change', async () => {
        const file = cvFileInput.files[0];
        if (!file) return;
        await uploadCV(file);
        // Reset input so the same file can be re-uploaded if needed
        cvFileInput.value = '';
    });

    cvRemoveBtn.addEventListener('click', () => {
        cvText = null;
        cvFilename = null;
        cvSection.style.display = 'none';
        attachLabel.classList.remove('has-file');
        appendMessage('bot', '📄 CV removed. You can upload a new one at any time.');
    });
}

/** Upload the selected PDF to /api/upload and store extracted text. */
async function uploadCV(file) {
    const formData = new FormData();
    formData.append('file', file);

    appendMessage('bot', `📎 Uploading <strong>${escapeHtml(file.name)}</strong>…`);

    try {
        const res = await fetch('/api/upload', { method: 'POST', body: formData });
        const data = await res.json();

        if (!res.ok) {
            appendMessage('bot', `❌ Upload failed: ${data.detail || 'Unknown error'}`);
            return;
        }

        cvText = data.cv_text;
        cvFilename = data.filename;

        // Update sidebar CV badge
        cvFilenameEl.textContent = data.filename;
        cvSection.style.display = 'block';
        attachLabel.classList.add('has-file');

        appendMessage(
            'bot',
            `✅ CV uploaded successfully (${data.page_count} page${data.page_count !== 1 ? 's' : ''}). ` +
            `I'll now incorporate your background into our conversation. ` +
            `Tell me a bit about your startup idea!`
        );
    } catch (err) {
        appendMessage('bot', `❌ Upload error: ${err.message}`);
    }
}

// ── Send message ──────────────────────────────────────────────────────────────
async function sendMessage() {
    const text = messageInput.value.trim();
    if (!text || isTyping) return;

    // Show user's message
    appendMessage('user', escapeHtml(text));

    // Clear and reset input
    messageInput.value = '';
    messageInput.style.height = 'auto';
    sendBtn.disabled = true;

    // Hide suggestion chips after first interaction
    if (suggestionChips) suggestionChips.style.display = 'none';

    isTyping = true;
    showTyping(true);

    try {
        const res = await fetch('/api/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                session_id: SESSION_ID,
                message: text,
                cv_text: cvText,
            }),
        });

        const data = await res.json();
        showTyping(false);

        if (!res.ok) {
            appendMessage('bot', `❌ Error: ${data.detail || 'Server error. Please try again.'}`);
        } else {
            appendMessage('bot', formatBotMessage(data.reply));

            // Reveal score card if score is returned (only first time)
            if (data.score !== null && data.score !== undefined && !scoreShown) {
                scoreShown = true;
                renderScoreCard(data.score, data.verdict, data.justification);
            }
        }
    } catch (err) {
        showTyping(false);
        appendMessage('bot', `❌ Connection error: ${err.message}`);
    } finally {
        isTyping = false;
        sendBtn.disabled = messageInput.value.trim().length === 0;
    }
}

// ── Message rendering ─────────────────────────────────────────────────────────
/**
 * Append a message bubble to the chat list.
 * @param {'user'|'bot'} role
 * @param {string} htmlContent – already-sanitised or trusted HTML
 */
function appendMessage(role, htmlContent) {
    // Remove welcome card on first real message
    const welcome = document.getElementById('welcome-card');
    if (welcome) welcome.remove();

    const wrapper = document.createElement('div');
    wrapper.className = `message ${role}`;

    const avatar = document.createElement('div');
    avatar.className = 'msg-avatar';
    avatar.textContent = role === 'bot' ? 'S' : 'Y';

    const bubble = document.createElement('div');
    bubble.className = 'msg-bubble';
    bubble.innerHTML = htmlContent;

    wrapper.appendChild(avatar);
    wrapper.appendChild(bubble);
    messageList.appendChild(wrapper);

    scrollToBottom();
}

/** Very lightweight markdown-like formatting for bot messages. */
function formatBotMessage(text) {
    return text
        // Bold **text**
        .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
        // Italic *text*
        .replace(/\*(.+?)\*/g, '<em>$1</em>')
        // Inline code `text`
        .replace(/`(.+?)`/g, '<code>$1</code>')
        // Bullet list lines
        .replace(/^[-•]\s+(.+)$/gm, '<li>$1</li>')
        // Wrap consecutive <li> in <ul>
        .replace(/(<li>.*<\/li>(\n|$))+/g, m => `<ul>${m.trim()}</ul>`)
        // Newlines → <br>
        .replace(/\n/g, '<br>');
}

/** Escape user input to prevent XSS. */
function escapeHtml(str) {
    return str
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}

function showTyping(visible) {
    typingIndicator.style.display = visible ? 'flex' : 'none';
    if (visible) scrollToBottom();
}

function scrollToBottom() {
    messageList.scrollTop = messageList.scrollHeight;
}

// ── Score card rendering ──────────────────────────────────────────────────────
/**
 * Reveal and populate the score card.
 * @param {number} score      0–100
 * @param {string} verdict    'Strong Fit' | 'Possible Fit' | 'Not a Fit'
 * @param {string} justification  Written explanation
 */
function renderScoreCard(score, verdict, justification) {
    // Meter fill
    scoreMeterFill.style.width = `${score}%`;

    // Gradient colour based on score
    if (score >= 75) {
        scoreMeterFill.style.background = 'linear-gradient(90deg, #34d399, #059669)';
    } else if (score >= 50) {
        scoreMeterFill.style.background = 'linear-gradient(90deg, #fbbf24, #d97706)';
    } else {
        scoreMeterFill.style.background = 'linear-gradient(90deg, #f87171, #dc2626)';
    }

    // Numeric score – animate count-up
    let current = 0;
    const step = Math.ceil(score / 40);
    const counter = setInterval(() => {
        current = Math.min(current + step, score);
        scoreValueEl.textContent = current;
        if (current >= score) clearInterval(counter);
    }, 30);

    // Verdict badge class
    verdictBadge.textContent = verdict || 'Possible Fit';
    verdictBadge.className = 'verdict-badge';
    if (verdict === 'Strong Fit') verdictBadge.classList.add('strong');
    else if (verdict === 'Not a Fit') verdictBadge.classList.add('notfit');
    else verdictBadge.classList.add('possible');

    // Justification
    scoreJustEl.textContent = justification || '';

    // Show card
    scoreCard.style.display = 'block';
    setTimeout(() => scoreCard.scrollIntoView({ behavior: 'smooth', block: 'nearest' }), 100);
}
