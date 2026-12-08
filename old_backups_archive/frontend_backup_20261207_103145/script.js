"use strict";

const API_BASE = "http://127.0.0.1:8000";
let conversationId = null;
let selectedFile = null;
let toastTimer = null;

const $ = (id) => document.getElementById(id);

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
    })[char]);
}

function showToast(message) {
    const toast = $("toast");
    toast.textContent = message;
    toast.classList.add("show");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toast.classList.remove("show"), 3000);
}

async function apiRequest(endpoint, options = {}) {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 60000);
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, {
            ...options,
            signal: controller.signal
        });
        const contentType = response.headers.get("content-type") || "";
        let data;
        if (contentType.includes("application/json")) {
            data = await response.json();
        } else {
            data = await response.text();
        }
        if (!response.ok) {
            const detail = typeof data === "object" && data !== null
                ? (data.detail || data.message || JSON.stringify(data))
                : data;
            throw new Error(detail || `Request failed (${response.status})`);
        }
        return data;
    } catch (error) {
        if (error.name === "AbortError") {
            throw new Error("Request timed out. Please try again.");
        }
        if (error instanceof TypeError) {
            throw new Error("Cannot reach the backend. Check that FastAPI is running at 127.0.0.1:8000.");
        }
        throw error;
    } finally {
        clearTimeout(timeout);
    }
}

function setDot(element, state) {
    if (!element) return;
    element.classList.remove("online", "offline");
    if (state === true) element.classList.add("online");
    else if (state === false) element.classList.add("offline");
}

function setText(id, value) {
    const element = $(id);
    if (element) element.textContent = value;
}

function showView(name) {
    document.querySelectorAll(".view").forEach((view) => {
        view.classList.toggle("active", view.id === `view-${name}`);
    });
    document.querySelectorAll(".nav-item").forEach((item) => {
        item.classList.toggle("active", item.dataset.view === name);
    });
    const labels = {
        dashboard: "Overview",
        documents: "Documents",
        search: "Knowledge Search",
        assistant: "AI Assistant",
        agent: "AI Agent"
    };
    setText("pageTitle", labels[name] || "Overview");
    setText("breadcrumbCurrent", labels[name] || "Overview");
    $("sidebar").classList.remove("open");
    window.scrollTo({ top: 0, behavior: "smooth" });
}

async function checkHealth() {
    try {
        const data = await apiRequest("/health");
        const healthy = data.status === "healthy";
        const connected = data.database === "connected";

        setText("apiStatus", healthy ? "API Connected" : "API Unhealthy");
        setDot($("apiDot"), healthy);
        setText("backendValue", healthy ? "Online" : "Unhealthy");
        setText("backendMessage", data.message || "Backend response received");
        setDot($("backendDot"), healthy);

        setText("databaseValue", connected ? "Connected" : "Disconnected");
        setText("databaseMessage", connected ? "Database connection active" : "Database unavailable");
        setDot($("databaseDot"), connected);

        setText("sidebarStatus", healthy ? "Backend online" : "Backend issue");
        setDot($("sidebarStatusDot"), healthy);
        setText("lastChecked", `Last checked: ${new Date().toLocaleTimeString()}`);

        if (!healthy || !connected) showToast("Backend or database reported an unhealthy status.");
    } catch (error) {
        setText("apiStatus", "API Offline");
        setDot($("apiDot"), false);
        setText("backendValue", "Offline");
        setText("backendMessage", error.message);
        setDot($("backendDot"), false);
        setText("databaseValue", "Unknown");
        setText("databaseMessage", "Backend unavailable");
        setDot($("databaseDot"), false);
        setText("sidebarStatus", "Backend offline");
        setDot($("sidebarStatusDot"), false);
        setText("lastChecked", "Backend health check failed.");
    }
}

async function checkAgentStatus() {
    const button = $("checkAgentStatus");
    if (button) button.disabled = true;
    try {
        const data = await apiRequest("/agent/status");
        setText("agentStatusValue", data.status || "Unknown");
        setText("agentStatusMessage", "Agent status endpoint responded");
        setText("agentIterations", data.max_iterations ?? "—");
        setText("agentServiceValue", data.status === "ready" ? "Ready" : (data.status || "Unknown"));
        setText("agentServiceMessage", "Agent status API available");
        setDot($("agentServiceDot"), data.status === "ready");
    } catch (error) {
        setText("agentStatusValue", "Unavailable");
        setText("agentStatusMessage", error.message);
        setText("agentIterations", "—");
        setText("agentServiceValue", "Offline");
        setText("agentServiceMessage", "Unable to reach agent API");
        setDot($("agentServiceDot"), false);
    } finally {
        if (button) button.disabled = false;
    }
}

function renderDonut(containerId, legendId, items, total, caption) {
    const container = $(containerId);
    const legend = $(legendId);
    if (!container || !legend) return;

    const circumference = 2 * Math.PI * 44;
    const colors = ["#4f46e5", "#0d9488", "#2563eb", "#d97706", "#db5b72"];
    const validItems = items.filter(item => Number(item.value) > 0);

    let offset = 0;
    let circles = "";

    validItems.forEach((item, index) => {
        const value = Math.max(0, Number(item.value) || 0);
        const percentage = total > 0 ? value / total : 0;
        const length = percentage * circumference;

        circles += `
            <circle
                cx="60" cy="60" r="44"
                fill="none"
                stroke="${colors[index % colors.length]}"
                stroke-width="11"
                stroke-dasharray="${length} ${circumference - length}"
                stroke-dashoffset="${-offset}"
                transform="rotate(-90 60 60)"
            />`;

        offset += length;
    });

    container.innerHTML = total > 0 ? `
        <svg viewBox="0 0 120 120" role="img" aria-label="${caption} distribution">
            <circle cx="60" cy="60" r="44"
                fill="none" stroke="#e8edf5" stroke-width="11"/>
            ${circles}
            <text x="60" y="56" text-anchor="middle"
                font-size="19" font-weight="700" fill="#172033">${total}</text>
            <text x="60" y="72" text-anchor="middle"
                font-size="8" fill="#64748b">${caption}</text>
        </svg>` :
        '<div class="chart-empty">No data available</div>';

    legend.innerHTML = validItems.map((item, index) => `
        <div class="chart-legend-item">
            <span class="legend-dot"
                style="background:${colors[index % colors.length]}"></span>
            <span>${escapeHTML(String(item.label))}</span>
            <strong>${Number(item.value)}</strong>
        </div>
    `).join("") || '<div class="chart-empty">No data available</div>';
}


function renderAreaChart(containerId, legendId, daily, total) {
    const container = $(containerId);
    const legend = $(legendId);
    if (!container || !legend) return;

    const points = Array.isArray(daily) ? daily : [];
    const width = 520;
    const height = 190;
    const left = 38;
    const right = 12;
    const top = 18;
    const bottom = 35;
    const chartWidth = width - left - right;
    const chartHeight = height - top - bottom;

    const values = points.map(p => Math.max(0, Number(p.count) || 0));
    const max = Math.max(1, ...values);

    const coordinates = values.map((value, index) => ({
        x: left + (points.length <= 1 ? chartWidth / 2 :
            index * chartWidth / (points.length - 1)),
        y: top + chartHeight - (value / max) * chartHeight,
        value,
        date: points[index]?.date || ""
    }));

    const line = coordinates.map((p, i) =>
        `${i === 0 ? "M" : "L"} ${p.x} ${p.y}`
    ).join(" ");

    const area = coordinates.length
        ? `${line} L ${coordinates[coordinates.length - 1].x} ${top + chartHeight} L ${coordinates[0].x} ${top + chartHeight} Z`
        : "";

    const grid = [0, 1, 2, 3].map(i => {
        const y = top + (chartHeight / 3) * i;
        return `<line x1="${left}" y1="${y}" x2="${width-right}" y2="${y}" stroke="#e8edf5" stroke-dasharray="4 4"/>`;
    }).join("");

    const labels = coordinates.map((p, i) => {
        if (points.length > 7 && i % 2 !== 0 && i !== points.length - 1) return "";
        const label = p.date ? p.date.slice(5) : "";
        return `<text x="${p.x}" y="${height-10}" text-anchor="middle" font-size="10" fill="#64748b">${escapeHTML(label)}</text>`;
    }).join("");

    const dots = coordinates.map(p => `
        <circle cx="${p.x}" cy="${p.y}" r="4"
            fill="#2563eb" stroke="white" stroke-width="2">
            <title>${escapeHTML(p.date)}: ${p.value}</title>
        </circle>
    `).join("");

    container.innerHTML = `
        <svg class="analytics-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="Daily search activity area chart">
            ${grid}
            <path d="${area}" fill="rgba(37,99,235,0.13)"/>
            <path d="${line}" fill="none" stroke="#2563eb" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
            ${dots}
            ${labels}
        </svg>`;

    legend.innerHTML = `
        <div class="chart-summary">
            <span><i class="legend-dot" style="background:#2563eb"></i> Daily searches</span>
            <strong>${Number(total) || 0} total</strong>
        </div>`;
}


function renderColumnChart(containerId, legendId, daily, total) {
    const container = $(containerId);
    const legend = $(legendId);
    if (!container || !legend) return;

    const points = Array.isArray(daily) ? daily : [];
    const width = 520;
    const height = 190;
    const left = 35;
    const right = 12;
    const top = 18;
    const bottom = 35;
    const chartHeight = height - top - bottom;
    const chartWidth = width - left - right;
    const values = points.map(p => Math.max(0, Number(p.count) || 0));
    const max = Math.max(1, ...values);
    const slot = points.length ? chartWidth / points.length : chartWidth;
    const barWidth = Math.min(34, slot * 0.58);

    const grid = [0, 1, 2, 3].map(i => {
        const y = top + (chartHeight / 3) * i;
        return `<line x1="${left}" y1="${y}" x2="${width-right}" y2="${y}" stroke="#e8edf5" stroke-dasharray="4 4"/>`;
    }).join("");

    const bars = points.map((p, i) => {
        const value = values[i];
        const barHeight = value / max * chartHeight;
        const x = left + i * slot + (slot - barWidth) / 2;
        const y = top + chartHeight - barHeight;
        const label = p.date ? p.date.slice(5) : "";

        return `
            <rect x="${x}" y="${y}" width="${barWidth}"
                height="${Math.max(value > 0 ? 3 : 0, barHeight)}"
                rx="5" fill="#0d9488">
                <title>${escapeHTML(p.date || "")}: ${value}</title>
            </rect>
            ${points.length <= 7 || i % 2 === 0 || i === points.length - 1
                ? `<text x="${x + barWidth/2}" y="${height-10}" text-anchor="middle" font-size="10" fill="#64748b">${escapeHTML(label)}</text>`
                : ""}
        `;
    }).join("");

    container.innerHTML = `
        <svg class="analytics-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="Daily AI assistant activity bar chart">
            ${grid}
            ${bars}
        </svg>`;

    legend.innerHTML = `
        <div class="chart-summary">
            <span><i class="legend-dot" style="background:#0d9488"></i> Daily questions</span>
            <strong>${Number(total) || 0} total</strong>
        </div>`;
}


function renderHorizontalBars(containerId, legendId, items, total) {
    const container = $(containerId);
    const legend = $(legendId);
    if (!container || !legend) return;

    const data = (Array.isArray(items) ? items : [])
        .filter(item => Number(item.value) >= 0);

    const width = 520;
    const rowHeight = 42;
    const height = Math.max(100, data.length * rowHeight + 25);
    const left = 115;
    const right = 48;
    const chartWidth = width - left - right;
    const max = Math.max(1, ...data.map(item => Number(item.value) || 0));
    const colors = ["#4f46e5", "#0d9488", "#d97706", "#db5b72", "#2563eb"];

    const bars = data.map((item, index) => {
        const value = Number(item.value) || 0;
        const y = 14 + index * rowHeight;
        const barWidth = value / max * chartWidth;

        return `
            <text x="${left-12}" y="${y+17}" text-anchor="end"
                font-size="12" fill="#475569">${escapeHTML(String(item.label))}</text>
            <rect x="${left}" y="${y}" width="${chartWidth}" height="20"
                rx="6" fill="#edf1f7"/>
            <rect x="${left}" y="${y}" width="${barWidth}" height="20"
                rx="6" fill="${colors[index % colors.length]}"/>
            <text x="${left+chartWidth+9}" y="${y+15}"
                font-size="12" font-weight="700" fill="#172033">${value}</text>
        `;
    }).join("");

    container.innerHTML = `
        <svg class="analytics-svg" viewBox="0 0 ${width} ${height}" role="img" aria-label="AI agent request status horizontal bar chart">
            ${bars || '<text x="20" y="35" fill="#64748b">No agent data available</text>'}
        </svg>`;

    legend.innerHTML = `
        <div class="chart-summary">
            <span>Request status distribution</span>
            <strong>${Number(total) || 0} total</strong>
        </div>`;
}


async function initializeCharts() {
    const refreshButton = $("refreshAnalytics");
    if (refreshButton) refreshButton.disabled = true;

    try {
        const data = await apiRequest("/analytics/overview");

        const docs = data.documents || {};
        const searches = data.search || {};
        const assistant = data.assistant || {};
        const agent = data.agent || {};

        // 1. DOCUMENTS - DONUT
        setText("documentMetric",
            `${docs.total || 0} total | ${docs.indexed || 0} indexed`);

        renderDonut(
            "documentDonut",
            "documentLegend",
            docs.by_type || [],
            docs.total || 0,
            "FILES"
        );

        setText("documentNote",
            `${docs.indexed || 0} indexed | ${docs.other || 0} not indexed`);

        // 2. KNOWLEDGE SEARCH - AREA
        setText("searchMetric",
            `${searches.total || 0} successful searches`);

        renderAreaChart(
            "searchDonut",
            "searchLegend",
            searches.daily || [],
            searches.total || 0
        );

        // 3. AI ASSISTANT - VERTICAL BAR
        setText("assistantMetric",
            `${assistant.questions || 0} user questions`);

        renderColumnChart(
            "assistantDonut",
            "assistantLegend",
            assistant.daily || [],
            assistant.questions || 0
        );

        setText("assistantNote",
            `${assistant.conversations || 0} distinct conversations`);

        // 4. AI AGENT - HORIZONTAL BAR
        setText("agentMetric",
            `${agent.total || 0} submitted requests`);

        renderHorizontalBars(
            "agentDonut",
            "agentLegend",
            agent.by_status || [],
            agent.total || 0
        );

        setText("analyticsUpdated",
            `Live database metrics | Updated ${new Date(data.generated_at).toLocaleString()}`);

    } catch (error) {
        setText("analyticsUpdated",
            `Analytics unavailable: ${error.message}`);

        ["documentMetric", "searchMetric", "assistantMetric", "agentMetric"]
            .forEach(id => setText(id, "Unable to load live metrics"));
    } finally {
        if (refreshButton) refreshButton.disabled = false;
    }
}
function resultCard(message, type = "info", details = "") {
    return `<div class="result-card ${type}"><strong>${escapeHTML(message)}</strong>${details ? `<p>${escapeHTML(details)}</p>` : ""}</div>`;
}

// DOCUMENT UPLOAD
function setupUpload() {
    const input = $("documentFile");
    const button = $("uploadDocument");
    const zone = $("dropZone");

    function chooseFile(file) {
        if (!file) return;
        const allowed = [".pdf", ".docx", ".txt", ".csv"];
        const extension = "." + (file.name.split(".").pop() || "").toLowerCase();
        if (!allowed.includes(extension)) {
            selectedFile = null;
            button.disabled = true;
            setText("selectedFile", "Unsupported file type. Choose PDF, DOCX, TXT or CSV.");
            $("uploadResult").innerHTML = resultCard("Unsupported file format", "error");
            return;
        }
        selectedFile = file;
        setText("selectedFile", `Selected: ${file.name} · ${(file.size / 1024).toFixed(1)} KB`);
        button.disabled = false;
        $("uploadResult").innerHTML = "";
    }

    input.addEventListener("change", () => chooseFile(input.files[0]));
    zone.addEventListener("dragover", (event) => {
        event.preventDefault();
        zone.classList.add("dragover");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
    zone.addEventListener("drop", (event) => {
        event.preventDefault();
        zone.classList.remove("dragover");
        chooseFile(event.dataTransfer.files[0]);
    });

    button.addEventListener("click", async () => {
        if (!selectedFile) return;
        const formData = new FormData();
        formData.append("file", selectedFile);
        button.disabled = true;
        button.textContent = "Uploading...";
        $("uploadResult").innerHTML = "";
        try {
            const data = await apiRequest("/documents/upload", {
                method: "POST",
                body: formData
            });
            const status = data.status || "received";
            let details = "";
            if (data.filename) details += `File: ${data.filename}. `;
            if (data.document_id !== undefined) details += `Document ID: ${data.document_id}. `;
            if (data.indexing) {
                details += `Chunks created: ${data.indexing.chunks_created ?? "—"}. `;
                details += `Index status: ${data.indexing.status ?? "—"}.`;
            }
            if (status === "duplicate") {
                $("uploadResult").innerHTML = resultCard("Duplicate upload prevented", "info", data.message || details);
            } else if (status === "indexed") {
                $("uploadResult").innerHTML = resultCard("Document uploaded and indexed successfully", "success", details);
            } else {
                $("uploadResult").innerHTML = resultCard(`Upload status: ${status}`, "success", details || data.message || "Server accepted the file.");
            }
            showToast(`Upload response: ${status}`);
            selectedFile = null;
            $("documentFile").value = "";
            setText("selectedFile", "No file selected");
        } catch (error) {
            $("uploadResult").innerHTML = resultCard("Upload failed", "error", error.message);
        } finally {
            button.disabled = true;
            button.innerHTML = 'Upload document <span>→</span>';
        }
    });
}

// KNOWLEDGE SEARCH
function normalizeResult(item) {
    const metadata = item && typeof item.metadata === "object" && item.metadata ? item.metadata : {};
    const content = item?.text ?? item?.content ?? item?.page_content ?? item?.chunk ?? "";
    const source = item?.file_name ?? item?.source ?? metadata.file_name ?? metadata.source ?? metadata.filename ?? "Document source";
    const citation = item?.citation ?? item?.source_citation ?? item?.page ?? metadata.citation ?? "";
    const score = item?.score ?? item?.similarity ?? item?.rerank_score;
    return { content: String(content), source: String(source), citation: String(citation), score };
}

async function searchDocuments() {
    const query = $("searchQuery").value.trim();
    if (query.length < 2) {
        showToast("Please enter at least 2 characters.");
        $("searchQuery").focus();
        return;
    }
    const button = $("searchDocuments");
    button.disabled = true;
    button.textContent = "Searching...";
    $("searchResults").innerHTML = resultCard("Searching indexed documents...", "info");
    $("searchHeading").hidden = true;

    try {
        const data = await apiRequest(`/search/?query=${encodeURIComponent(query)}&top_k=5`);
        const results = Array.isArray(data.results) ? data.results : [];
        $("searchHeading").hidden = false;
        $("searchHeading").textContent = `${data.total_results ?? results.length} result(s) for “${query}”`;

        if (!results.length) {
            $("searchResults").innerHTML = resultCard("No matching documents found", "info", data.message || "Try different keywords or upload and index documents first.");
            return;
        }

        $("searchResults").innerHTML = results.map((item, index) => {
            const result = normalizeResult(item);
            const scoreText = Number.isFinite(Number(result.score)) ? ` · Score ${Number(result.score).toFixed(3)}` : "";
            return `<article class="search-result">
                <div class="result-top"><span class="source-name">${escapeHTML(result.source)}</span><span class="result-index">RESULT ${index + 1}${scoreText}</span></div>
                <div class="result-content">${escapeHTML(result.content || "No text content returned.")}</div>
                ${result.citation ? `<span class="result-citation">${escapeHTML(result.citation)}</span>` : ""}
            </article>`;
        }).join("");
    } catch (error) {
        $("searchResults").innerHTML = resultCard("Search request failed", "error", error.message);
    } finally {
        button.disabled = false;
        button.innerHTML = 'Search <span>⌕</span>';
    }
}

// AI ASSISTANT
function appendChatMessage(role, content, sources = []) {
    const isUser = role === "user";
    const wrapper = document.createElement("div");
    wrapper.className = `message ${isUser ? "user-message" : "assistant-message"}`;

    const avatar = document.createElement("div");
    avatar.className = "message-avatar";
    avatar.textContent = isUser ? "YOU" : "AI";

    const body = document.createElement("div");
    body.className = "message-body";

    const roleLabel = document.createElement("div");
    roleLabel.className = "message-role";
    roleLabel.textContent = isUser ? "You" : "Assistant";

    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    bubble.textContent = content;

    body.append(roleLabel, bubble);

    if (!isUser && Array.isArray(sources) && sources.length) {
        const sourceLine = document.createElement("div");
        sourceLine.className = "message-sources";
        sourceLine.textContent = "Sources: " + sources.filter(Boolean).join(" · ");
        body.appendChild(sourceLine);
    }

    wrapper.append(avatar, body);
    $("chatMessages").appendChild(wrapper);
    $("chatMessages").scrollTop = $("chatMessages").scrollHeight;
}

async function sendChat() {
    const input = $("chatInput");
    const message = input.value.trim();
    if (!message) return;

    const button = $("sendChat");
    appendChatMessage("user", message);
    input.value = "";
    button.disabled = true;

    const pending = document.createElement("div");
    pending.className = "result-card info";
    pending.textContent = "Assistant is searching your documents...";
    pending.id = "chatPending";
    $("chatMessages").appendChild(pending);
    $("chatMessages").scrollTop = $("chatMessages").scrollHeight;

    try {
        const payload = { message };
        if (conversationId) payload.conversation_id = conversationId;

        const data = await apiRequest("/chat/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        conversationId = data.conversation_id || conversationId;
        setText("conversationInfo", conversationId ? `Conversation ID: ${conversationId}` : "Conversation response received.");
        $("chatPending")?.remove();
        appendChatMessage("assistant", data.answer || data.response || "The API returned no answer text.", data.sources || []);
    } catch (error) {
        $("chatPending")?.remove();
        appendChatMessage("assistant", `Request failed: ${error.message}`);
    } finally {
        button.disabled = false;
        input.focus();
    }
}

// AGENT REQUEST
async function runAgent() {
    const goal = $("agentGoal").value.trim();
    if (!goal) {
        showToast("Enter an agent goal first.");
        $("agentGoal").focus();
        return;
    }
    const button = $("runAgent");
    button.disabled = true;
    button.textContent = "Submitting request...";
    $("agentResult").innerHTML = resultCard("Sending request to the agent API...", "info");

    try {
        const data = await apiRequest("/agent/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ goal })
        });

        const details = `Run ID: ${data.id ?? "Not provided"}. Status: ${data.status ?? "Unknown"}. ${data.message || ""}`;
        $("agentResult").innerHTML = resultCard("Agent request response received", "success", details);
        showToast(`Agent request status: ${data.status || "received"}`);
    } catch (error) {
        $("agentResult").innerHTML = resultCard("Agent request failed", "error", error.message);
    } finally {
        button.disabled = false;
        button.innerHTML = 'Submit agent request <span>→</span>';
    }
}

function initializeNavigation() {
    document.querySelectorAll(".nav-item").forEach((button) => {
        button.addEventListener("click", () => showView(button.dataset.view));
    });
    document.querySelectorAll("[data-goto]").forEach((button) => {
        button.addEventListener("click", () => showView(button.dataset.goto));
    });
    $("mobileMenu").addEventListener("click", () => $("sidebar").classList.toggle("open"));
}

function initializeEvents() {
    $("refreshHealth").addEventListener("click", checkHealth);
    $("refreshAnalytics")?.addEventListener("click", initializeCharts);
    $("checkAgentStatus").addEventListener("click", checkAgentStatus);
    $("searchDocuments").addEventListener("click", searchDocuments);
    $("searchQuery").addEventListener("keydown", (event) => {
        if (event.key === "Enter") searchDocuments();
    });
    $("sendChat").addEventListener("click", sendChat);
    $("chatInput").addEventListener("keydown", (event) => {
        if (event.key === "Enter" && !event.shiftKey) {
            event.preventDefault();
            sendChat();
        }
    });
    $("runAgent").addEventListener("click", runAgent);
    $("agentGoal").addEventListener("input", () => {
        setText("goalCounter", `${$("agentGoal").value.length} / 5000`);
    });
    setupUpload();
}

document.addEventListener("DOMContentLoaded", () => {
    initializeNavigation();
    initializeEvents();
    initializeCharts();
    checkHealth();
    checkAgentStatus();
    setInterval(checkHealth, 30000);
    setText("todayLabel", new Date().toLocaleDateString(undefined, {
        weekday: "short", month: "short", day: "numeric", year: "numeric"
    }).toUpperCase());
});



// ===== NEXUS AI BRANDING INITIALIZER =====
(function nexusBrandingInitializer() {
    function applyNexusBranding() {
        if (document.querySelector(".nexus-welcome-visual")) return;

        const emblem = `
            <svg viewBox="0 0 64 64" fill="none"
                 xmlns="http://www.w3.org/2000/svg">
                <path d="M32 5L53 17V41L32 57L11 41V17L32 5Z"
                      stroke="#D6B779" stroke-width="2.8"/>
                <path d="M21 42V22L43 42V22"
                      stroke="#F7E7C5" stroke-width="4"
                      stroke-linecap="round" stroke-linejoin="round"/>
                <circle cx="32" cy="12" r="3" fill="#D6B779"/>
            </svg>`;

        // Add emblem beside NEXUS AI brand text
        document.querySelectorAll("body *").forEach(element => {
            if (element.children.length > 0) return;

            const text = element.textContent.trim();
            if (text !== "NEXUS AI" || element.dataset.nexusLogo) return;

            const logo = document.createElement("span");
            logo.className = "nexus-brand-emblem";
            logo.innerHTML = emblem;

            element.parentElement?.insertBefore(logo, element);
            element.classList.add("nexus-brand-with-emblem");
            element.dataset.nexusLogo = "true";
        });

        // Add AI visual and style the welcome heading
        document.querySelectorAll("h1, h2, h3").forEach(heading => {
            const text = heading.textContent.trim();

            if (
                text === "Intelligence for a Smarter Enterprise" ||
                text === "Welcome to your AI workspace."
            ) {
                heading.classList.add("nexus-welcome-heading");

                const visual = document.createElement("div");
                visual.className = "nexus-welcome-visual";
                visual.innerHTML = emblem;

                heading.parentElement?.insertBefore(visual, heading);
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", applyNexusBranding);
    } else {
        applyNexusBranding();
    }
})();
// ===== END NEXUS AI BRANDING INITIALIZER =====


// ==========================================
// NEXUS AI - FRESH WELCOME HEADING
// ==========================================

(function nexusFreshWelcomeHeading() {

    function applyWelcomeHeading() {

        document.querySelectorAll("h1, h2, h3").forEach(heading => {

            const currentText = heading.textContent
                .replace(/\s+/g, " ")
                .trim();

            if (
                currentText === "Welcome to NEXUS AI" ||
                currentText === "Intelligence for a Smarter Enterprise" ||
                currentText === "Welcome to your AI workspace."
            ) {

                heading.classList.add("nexus-welcome-heading");

                heading.innerHTML =
                    '<span class="nexus-welcome">Welcome</span> ' +
                    '<span class="nexus-to">to</span> ' +
                    '<span class="nexus-name">NEXUS</span> ' +
                    '<span class="nexus-ai">AI</span>';
            }

        });
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            applyWelcomeHeading
        );
    } else {
        applyWelcomeHeading();
    }

})();

// END NEXUS AI FRESH WELCOME HEADING

