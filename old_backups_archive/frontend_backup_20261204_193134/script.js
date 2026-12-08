const API_BASE = "http://127.0.0.1:8000";

const $ = (id) => document.getElementById(id);

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json")
        ? await response.json()
        : await response.text();

    if (!response.ok) {
        const detail = typeof data === "object" ? (data.detail || JSON.stringify(data)) : data;
        throw new Error(detail || `HTTP ${response.status}`);
    }
    return data;
}

// BACKEND AND DATABASE HEALTH
async function checkHealth() {
    const apiStatus = $("apiStatus");
    const backendStat = $("backendStat");
    const databaseStat = $("databaseStat");

    try {
        const data = await apiRequest("/health");

        if (apiStatus) {
            apiStatus.textContent = "Backend Online";
            apiStatus.style.color = "#168b5b";
        }
        if (backendStat) backendStat.textContent = "Online";

        if (databaseStat) {
            databaseStat.textContent =
                data.database === "connected" ? "Connected" :
                data.database ? String(data.database) : "Unknown";
        }
    } catch (error) {
        if (apiStatus) {
            apiStatus.textContent = "Backend Offline";
            apiStatus.style.color = "#dc4545";
        }
        if (backendStat) backendStat.textContent = "Offline";
        if (databaseStat) databaseStat.textContent = "Unavailable";
    }
}

// DOCUMENT UPLOAD
async function uploadDocument() {
    const fileInput = $("documentFile");
    const output = $("uploadResult");

    if (!fileInput || !fileInput.files.length) {
        output.textContent = "Please select a document first.";
        return;
    }

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);
    output.textContent = "Uploading and indexing document...";

    try {
        const data = await apiRequest("/documents/upload", {
            method: "POST",
            body: formData
        });

        output.innerHTML = `
            <div class="result-card">
                <strong>Document Upload Result</strong>
                <p>Status: ${escapeHTML(data.status || "success")}</p>
                <p>${escapeHTML(data.message || "Upload request completed.")}</p>
                <p>Chunks created: ${Number(data.chunks_created ?? data.chunks_inserted ?? 0)}</p>
            </div>`;
    } catch (error) {
        output.textContent = "Upload error: " + error.message;
    }
}

// KNOWLEDGE SEARCH
async function searchDocuments() {
    const query = $("searchQuery").value.trim();
    const output = $("searchResults");

    if (!query) {
        output.textContent = "Please enter a search query.";
        return;
    }

    output.textContent = "Searching knowledge base...";

    try {
        const data = await apiRequest(
            `/search/?query=${encodeURIComponent(query)}&top_k=5`
        );

        const results = data.results || [];

        if (!results.length) {
            output.innerHTML = '<p class="empty-state">No matching results found.</p>';
            return;
        }

        output.innerHTML = results.map((item, index) => `
            <div class="result-card">
                <strong>Result ${index + 1}</strong>
                <p>${escapeHTML(item.content || item.text || item.chunk || "")}</p>
                <small>${escapeHTML(item.source || item.file_name || "Knowledge Base")}</small>
            </div>
        `).join("");
    } catch (error) {
        output.textContent = "Search error: " + error.message;
    }
}

// AI CHAT
async function sendChat() {
    const input = $("chatInput");
    const messages = $("chatMessages");
    const message = input.value.trim();

    if (!message) return;

    messages.innerHTML += `<div class="message user">${escapeHTML(message)}</div>`;
    input.value = "";

    const loading = document.createElement("div");
    loading.className = "message assistant";
    loading.textContent = "Thinking...";
    messages.appendChild(loading);
    messages.scrollTop = messages.scrollHeight;

    try {
        const data = await apiRequest("/chat/", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message })
        });

        loading.textContent = data.answer || data.response || data.message || "No answer returned.";

        if (Array.isArray(data.sources) && data.sources.length) {
            const sources = document.createElement("div");
            sources.className = "result-card";
            sources.textContent = "Sources: " + data.sources.map(source =>
                typeof source === "string" ? source :
                source.source || source.file_name || JSON.stringify(source)
            ).join(", ");
            messages.appendChild(sources);
        }
    } catch (error) {
        loading.textContent = "Chat error: " + error.message;
    }

    messages.scrollTop = messages.scrollHeight;
}

// AI AGENT RUN
async function runAgent() {
    const goal = $("agentGoal").value.trim();
    const output = $("agentResult");

    if (!goal) {
        output.textContent = "Please enter an agent goal.";
        return;
    }

    output.textContent = "Submitting agent request...";

    try {
        const data = await apiRequest("/agent/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ goal })
        });

        output.innerHTML = `
            <div class="result-card">
                <strong><i data-lucide="check-circle"></i> Agent request submitted</strong>
                <p>Run ID: ${Number(data.id)}</p>
                <p>Status: ${escapeHTML(data.status)}</p>
                <p>${escapeHTML(data.message || "")}</p>
            </div>`;

        if (window.lucide) lucide.createIcons();
    } catch (error) {
        output.textContent = "Agent error: " + error.message;
    }
}

// AGENT STATUS
async function checkAgentStatus() {
    const output = $("agentResult");
    output.textContent = "Checking agent status...";

    try {
        const data = await apiRequest("/agent/status");

        output.innerHTML = `
            <div class="result-card">
                <strong>Agent Service Status</strong>
                <p>Status: ${escapeHTML(data.status)}</p>
                <p>Maximum iterations: ${Number(data.max_iterations)}</p>
            </div>`;
    } catch (error) {
        output.textContent = "Status error: " + error.message;
    }
}

// SAFE HTML TEXT
function escapeHTML(value) {
    return String(value).replace(/[&<>"']/g, char => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;"
    })[char]);
}

// ANALYTICS CHARTS
function initializeAnalytics() {
    if (typeof Chart === "undefined") {
        console.warn("Chart.js library unavailable.");
        return;
    }

    const documentCanvas = $("documentChart");
    const agentCanvas = $("agentChart");

    if (!documentCanvas || !agentCanvas) return;

    if (window.documentChartInstance) window.documentChartInstance.destroy();
    if (window.agentChartInstance) window.agentChartInstance.destroy();

    window.documentChartInstance = new Chart(documentCanvas, {
        type: "doughnut",
        data: {
            labels: ["PDF", "TXT", "DOCX", "CSV"],
            datasets: [{
                data: [2, 4, 1, 1],
                backgroundColor: ["#705cf6", "#36a2eb", "#20bd83", "#f3a64a"],
                borderWidth: 0,
                hoverOffset: 9
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "68%",
            plugins: {
                legend: {
                    position: "bottom",
                    labels: { usePointStyle: true, padding: 17, font: { size: 10 } }
                }
            }
        }
    });

    window.agentChartInstance = new Chart(agentCanvas, {
        type: "doughnut",
        data: {
            labels: ["Accepted"],
            datasets: [{
                data: [1],
                backgroundColor: ["#8269ef"],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            cutout: "68%",
            plugins: {
                legend: {
                    position: "bottom",
                    labels: { usePointStyle: true, font: { size: 10 } }
                }
            }
        }
    });
}

// NAVIGATION HIGHLIGHT
document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    initializeAnalytics();
    setInterval(checkHealth, 30000);

    document.querySelectorAll(".nav-item").forEach(link => {
        link.addEventListener("click", () => {
            document.querySelectorAll(".nav-item").forEach(item =>
                item.classList.remove("active")
            );
            link.classList.add("active");
        });
    });
});
