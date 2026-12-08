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
    const colors = ["#7968e8", "#4b8ee8", "#29aa9a", "#e7a64a", "#dc6974"];
    const validItems = items.filter((item) => Number(item.value) > 0);
    let offset = 0;
    let circles = "";

    validItems.forEach((item) => {
        const value = Math.max(0, Number(item.value) || 0);
        const length = total > 0 ? (value / total) * circumference : 0;
        const colorIndex = items.indexOf(item);
        circles += `<circle class="donut-segment" cx="60" cy="60" r="44" stroke="${colors[colorIndex % colors.length]}" stroke-dasharray="${length} ${circumference - length}" stroke-dashoffset="${-offset}"></circle>`;
        offset += length;
    });

    container.innerHTML = `
        <svg viewBox="0 0 120 120" role="img" aria-label="${escapeHTML(caption)}">
            <circle class="donut-track" cx="60" cy="60" r="44"></circle>
            ${circles}
            <text class="donut-total" x="60" y="56">${Number(total) || 0}</text>
            <text class="donut-caption" x="60" y="72">${escapeHTML(caption)}</text>
        </svg>`;

    legend.innerHTML = items.length
        ? items.map((item, index) => `
            <div class="legend-item">
                <span class="legend-swatch" style="background:${colors[index % colors.length]}"></span>
                <span>${escapeHTML(item.label)}</span>
                <span class="legend-value">${Number(item.value) || 0}</span>
            </div>`).join("")
        : '<div class="chart-empty">No activity yet</div>';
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

        setText("documentMetric", `${docs.total || 0} total ? ${docs.indexed || 0} indexed`);
        renderDonut(
            "documentDonut", "documentLegend",
            (docs.by_type || []).map((item) => ({ label: item.label, value: item.value })),
            docs.total || 0, "FILES"
        );
        setText("documentNote", `${docs.indexed || 0} indexed ? ${docs.other || 0} not indexed`);

        setText("searchMetric", `${searches.total || 0} successful searches`);
        renderDonut("searchDonut", "searchLegend", [
            { label: "Last 7 days", value: searches.last_7_days || 0 },
            { label: "Earlier", value: searches.earlier || 0 }
        ], searches.total || 0, "SEARCHES");

        setText("assistantMetric", `${assistant.questions || 0} user questions`);
        renderDonut("assistantDonut", "assistantLegend", [
            { label: "Questions", value: assistant.questions || 0 },
            { label: "Replies", value: assistant.replies || 0 }
        ], (assistant.questions || 0) + (assistant.replies || 0), "MESSAGES");
        setText("assistantNote", `${assistant.conversations || 0} distinct conversations`);

        setText("agentMetric", `${agent.total || 0} submitted requests`);
        renderDonut("agentDonut", "agentLegend", agent.by_status || [], agent.total || 0, "REQUESTS");

        setText("analyticsUpdated", `Live database metrics ? Updated ${new Date(data.generated_at).toLocaleString()}`);
    } catch (error) {
        setText("analyticsUpdated", `Analytics unavailable: ${error.message}`);
        ["documentMetric", "searchMetric", "assistantMetric", "agentMetric"].forEach(
            (id) => setText(id, "Unable to load live metrics")
        );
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
