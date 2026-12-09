const API_BASE = "http://127.0.0.1:8000";
const $ = (id) => document.getElementById(id);

async function apiRequest(endpoint, options = {}) {
    const response = await fetch(`${API_BASE}${endpoint}`, options);
    const contentType = response.headers.get("content-type") || "";
    const data = contentType.includes("application/json") ? await response.json() : await response.text();
    if (!response.ok) {
        const detail = typeof data === "object" ? (data.detail || JSON.stringify(data)) : data;
        throw new Error(detail || `HTTP ${response.status}`);
    }
    return data;
}

function escapeHTML(value) {
    return String(value ?? "").replace(/[&<>"']/g, char => ({
        "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"
    })[char]);
}


// Safely render AI Markdown responses
function renderAssistantMarkdown(value) {
    const lines = escapeHTML(String(value ?? "")).split(/\r?\n/);
    const output = [];
    let inList = false;

    function closeList() {
        if (inList) {
            output.push("</ul>");
            inList = false;
        }
    }

    function formatInline(text) {
        return text.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    }

    function getCells(line) {
        return line
            .replace(/\\\|/g, "|")
            .trim()
            .replace(/^\|/, "")
            .replace(/\|$/, "")
            .split("|")
            .map(cell => cell.trim());
    }

    function isTableSeparator(line) {
        return /^\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?$/.test(line);
    }

    for (let i = 0; i < lines.length; i++) {
        const line = lines[i].trim();

        // Markdown table
        if (
            line.includes("|") &&
            i + 1 < lines.length &&
            isTableSeparator(lines[i + 1].trim())
        ) {
            closeList();

            const headers = getCells(line);

            output.push("<div class=\"markdown-table-wrap\"><table class=\"markdown-table\"><thead><tr>");

            headers.forEach(cell => {
                output.push("<th>" + formatInline(cell) + "</th>");
            });

            output.push("</tr></thead><tbody>");

            i += 2;

            while (i < lines.length && lines[i].trim().includes("|")) {
                const row = getCells(lines[i]);

                output.push("<tr>");

                headers.forEach((_, index) => {
                    output.push("<td>" + formatInline(row[index] || "") + "</td>");
                });

                output.push("</tr>");
                i++;
            }

            output.push("</tbody></table></div>");
            i--;
            continue;
        }

        // Bullet lists
        if (/^[-*]\s+/.test(line)) {
            if (!inList) {
                output.push("<ul>");
                inList = true;
            }

            output.push(
                "<li>" + formatInline(line.replace(/^[-*]\s+/, "")) + "</li>"
            );
            continue;
        }

        closeList();

        if (!line) continue;

        // Markdown headings
        if (/^###\s+/.test(line)) {
            output.push("<h4>" + formatInline(line.replace(/^###\s+/, "")) + "</h4>");
        } else if (/^##\s+/.test(line)) {
            output.push("<h3>" + formatInline(line.replace(/^##\s+/, "")) + "</h3>");
        } else if (/^#\s+/.test(line)) {
            output.push("<h2>" + formatInline(line.replace(/^#\s+/, "")) + "</h2>");
        } else {
            output.push("<p>" + formatInline(line) + "</p>");
        }
    }

    closeList();

    return output.join("");
}
function setStatus(id, value, good = true) {
    const el = $(id);
    if (!el) return;
    el.textContent = value;
    el.style.color = good ? "#15966b" : "#dc4545";
}

async function checkHealth() {
    try {
        const data = await apiRequest("/health");
        setStatus("backendStat", "Online");
        setStatus("databaseStat", data.database === "connected" ? "Connected" : (data.database || "Unknown"), data.database === "connected");
        const badge = $("apiStatus");
        if (badge) {
            badge.innerHTML = '<i class="status-dot"></i> Backend Online';
            badge.style.background = "#e9f8f1";
            badge.style.color = "#13875d";
        }
        setStatus("searchStat", "Ready");
    } catch (error) {
        setStatus("backendStat", "Offline", false);
        setStatus("databaseStat", "Unavailable", false);
        const badge = $("apiStatus");
        if (badge) {
            badge.innerHTML = '<i class="status-dot"></i> Backend Offline';
            badge.style.background = "#fff0ed";
            badge.style.color = "#dc4545";
        }
    }
}

async function checkAgentDashboard() {
    try {
        const data = await apiRequest("/agent/status");
        setStatus("agentStat", data.status || "Available", true);
    } catch (error) {
        setStatus("agentStat", "Unavailable", false);
    }
}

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
        const data = await apiRequest("/documents/upload", { method:"POST", body:formData });
        output.innerHTML = `<div class="result-card"><strong>Document Upload Result</strong>
            <p>Status: ${escapeHTML(data.status || "success")}</p>
            <p>${escapeHTML(data.message || "Upload request completed.")}</p>
            <p>Chunks created: ${Number(data.chunks_created ?? data.chunks_inserted ?? 0)}</p></div>`;
    } catch (error) {
        output.textContent = "Upload error: " + error.message;
    }
}

async function searchDocuments() {
    const input = $("searchQuery");
    const output = $("searchResults");
    const query = input.value.trim();
    if (!query) {
        output.textContent = "Please enter a search query.";
        return;
    }
    output.textContent = "Searching knowledge base...";
    try {
        const data = await apiRequest(`/search/?query=${encodeURIComponent(query)}&top_k=5`);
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
            </div>`).join("");
    } catch (error) {
        output.textContent = "Search error: " + error.message;
    }
}

async function sendChat() {
    const input = $("chatInput");
    const messages = $("chatMessages");
    const message = input.value.trim();
    if (!message) return;

    const userMessage = document.createElement("div");
    userMessage.className = "message user";
    userMessage.textContent = message;
    messages.appendChild(userMessage);
    input.value = "";

    const loading = document.createElement("div");
    loading.className = "message assistant";
    loading.textContent = "Thinking...";
    messages.appendChild(loading);
    messages.scrollTop = messages.scrollHeight;

    try {
        const data = await apiRequest("/chat/", {
            method:"POST",
            headers:{"Content-Type":"application/json"},
            body:JSON.stringify({message})
        });
        loading.innerHTML = renderAssistantMarkdown(data.answer || data.response || data.message || "No answer returned.");
        if (Array.isArray(data.sources) && data.sources.length) {
            const sources = document.createElement("div");
            sources.className = "result-card";
            const uniqueSources = [...new Set(data.sources.map(source =>
                typeof source === "string" ? source : source.source || source.file_name || JSON.stringify(source)
            ))];
            sources.textContent = "Sources: " + uniqueSources.join(", ");
            messages.appendChild(sources);
        }
    } catch (error) {
        loading.textContent = "Chat error: " + error.message;
    }
    messages.scrollTop = messages.scrollHeight;
}

async function runAgent() {
    const goal = $("agentGoal").value.trim();
    const output = $("agentResult");

    if (!goal) {
        output.textContent = "Please enter an agent goal.";
        return;
    }

    output.textContent = "AI Agent is executing your goal...";

    try {
        const data = await apiRequest("/agent/run", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({goal})
        });

        const status = escapeHTML(data.status || "unknown");
        const runId = Number(data.id);
        const result = data.result || {};
        const answerData = result.result || result;
        const answer = answerData.answer || result.message || data.message || "No answer returned.";
        const sources = answerData.sources || [];

        let html = `
            <div class="result-card agent-execution-card">
                <strong>AI Agent Execution Report</strong>
                <p>Run ID: ${runId}</p>
                <p>Status: <strong>${status.toUpperCase()}</strong></p>
                <p>Selected Tool: ${escapeHTML(data.planned_tool || result.tool_name || "Knowledge")}</p>
                <div class="agent-answer">
                    <h3>AI Generated Answer</h3>
                    ${renderAssistantMarkdown(answer)}
                </div>
        `;

        if (sources.length) {
            html += `
                <div class="agent-sources">
                    <strong>Source Documents</strong>
                    <ul>
                        ${sources.map(source => `<li>${escapeHTML(source)}</li>`).join("")}
                    </ul>
                </div>
            `;
        }

        if (answerData.model) {
            html += `<small>AI Model: ${escapeHTML(answerData.model)}</small>`;
        }

        if (result.reason || data.reason) {
            html += `<p>${escapeHTML(result.reason || data.reason)}</p>`;
        }

        html += "</div>";
        output.innerHTML = html;

        checkAgentDashboard();

    } catch (error) {
        output.textContent = "Agent error: " + error.message;
    }
}

async function checkAgentStatus() {
    const output = $("agentResult");
    output.textContent = "Checking agent service status...";

    try {
        const data = await apiRequest("/agent/status");

        output.innerHTML = `
            <div class="result-card">
                <strong>Agent Service Status</strong>
                <p>Status: ${escapeHTML(data.status)}</p>
                <p>Maximum iterations: ${Number(data.max_iterations)}</p>
                <p>Available tools: ${(data.available_tools || []).map(escapeHTML).join(", ")}</p>
            </div>
        `;

        setStatus("agentStat", data.status || "Available", true);

    } catch (error) {
        output.textContent = "Status error: " + error.message;
        setStatus("agentStat", "Unavailable", false);
    }
}

function loadChartLibrary() {
    if (window.Chart) return Promise.resolve(true);
    if (window.__chartLibraryPromise) return window.__chartLibraryPromise;

    window.__chartLibraryPromise = (async () => {
        const sources = [
            "https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js",
            "https://unpkg.com/chart.js@4.4.7/dist/chart.umd.min.js"
        ];

        for (const source of sources) {
            const loaded = await new Promise(resolve => {
                const script = document.createElement("script");
                script.src = source;
                script.onload = () => resolve(true);
                script.onerror = () => {
                    script.remove();
                    resolve(false);
                };
                document.head.appendChild(script);
            });

            if (loaded && window.Chart) return true;
        }

        return false;
    })();

    return window.__chartLibraryPromise;
}

async function initializeAnalytics() {
    try {
        if (!window.Chart) {
            const loaded = await loadChartLibrary();
            if (!loaded || !window.Chart) {
                console.error("Chart.js could not be loaded.");
                return;
            }
        }

        const analytics = await apiRequest("/analytics/overview");
        const ChartJS = window.Chart;

        ChartJS.defaults.font.family = "Inter, Arial, sans-serif";
        ChartJS.defaults.color = "#77718b";

        if (!window.analyticsCharts) window.analyticsCharts = {};

        Object.values(window.analyticsCharts).forEach(chart => {
            if (chart) chart.destroy();
        });

        window.analyticsCharts = {};

        const documents = analytics.documents || {};
        const search = analytics.search || {};
        const assistant = analytics.assistant || {};
        const agent = analytics.agent || {};

        // 1. DOCUMENT INTELLIGENCE
        const documentTypes = documents.by_type || [];
        const documentCanvas = $("documentChart");

        if (documentCanvas) {
            window.analyticsCharts.documents = new ChartJS(documentCanvas, {
                type: "doughnut",
                data: {
                    labels: documentTypes.length
                        ? documentTypes.map(item => item.label)
                        : ["No documents"],
                    datasets: [{
                        data: documentTypes.length
                            ? documentTypes.map(item => Number(item.value || 0))
                            : [1],
                        backgroundColor: [
                            "#713bd0", "#ff8b2c", "#22aa7d",
                            "#4384e8", "#e7b84c"
                        ],
                        borderWidth: 3,
                        borderColor: "#ffffff",
                        hoverOffset: 7
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "68%",
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: {
                                usePointStyle: true,
                                pointStyle: "circle",
                                padding: 13,
                                boxWidth: 7,
                                font: { size: 9 }
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: ctx => `${ctx.label}: ${ctx.raw} documents`
                            }
                        }
                    }
                }
            });
        }

        const documentLabel = $("documentTotalLabel");
        if (documentLabel) {
            documentLabel.textContent =
                `${documents.total || 0} uploaded documents · ${documents.indexed || 0} indexed status records`;
        }

        // 2. AI AGENT
        const agentStatuses = agent.by_status || [];
        const agentCanvas = $("agentChart");

        if (agentCanvas) {
            window.analyticsCharts.agent = new ChartJS(agentCanvas, {
                type: "doughnut",
                data: {
                    labels: agentStatuses.length
                        ? agentStatuses.map(item => item.label)
                        : ["No runs"],
                    datasets: [{
                        data: agentStatuses.length
                            ? agentStatuses.map(item => Number(item.value || 0))
                            : [1],
                        backgroundColor: [
                            "#22aa7d", "#7c42d1", "#ed852a", "#4384e8"
                        ],
                        borderWidth: 3,
                        borderColor: "#ffffff",
                        hoverOffset: 7
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "68%",
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: {
                                usePointStyle: true,
                                pointStyle: "circle",
                                padding: 13,
                                boxWidth: 7,
                                font: { size: 9 }
                            }
                        },
                        tooltip: {
                            callbacks: {
                                label: ctx => `${ctx.label}: ${ctx.raw} runs`
                            }
                        }
                    }
                }
            });
        }

        const agentCount = $("agentRunCount");
        const agentLabel = $("agentRunLabel");
        const agentFootnote = $("agentRunFootnote");

        if (agentCount) agentCount.textContent = agent.total || 0;
        if (agentLabel) agentLabel.textContent = "Total recorded agent runs";

        if (agentFootnote) {
            const completed = agentStatuses
                .filter(item => item.label.toLowerCase() === "completed")
                .reduce((sum, item) => sum + Number(item.value || 0), 0);

            const accepted = agentStatuses
                .filter(item => item.label.toLowerCase() === "accepted")
                .reduce((sum, item) => sum + Number(item.value || 0), 0);

            agentFootnote.textContent =
                `${completed} completed · ${accepted} accepted`;
        }

        // 3. KNOWLEDGE SEARCH
        const searchDaily = search.daily || [];
        const searchCanvas = $("searchChart");

        if (searchCanvas) {
            window.analyticsCharts.search = new ChartJS(searchCanvas, {
                type: "line",
                data: {
                    labels: searchDaily.map(item => item.date.slice(5)),
                    datasets: [{
                        label: "Searches",
                        data: searchDaily.map(item => Number(item.count || 0)),
                        borderColor: "#ed852a",
                        backgroundColor: "rgba(237,133,42,0.13)",
                        fill: true,
                        tension: 0.38,
                        pointRadius: 4,
                        pointHoverRadius: 6,
                        pointBackgroundColor: "#ed852a"
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            grid: { color: "#f1edf6" }
                        },
                        x: { grid: { display: false } }
                    }
                }
            });
        }

        const searchLabel = $("searchTotalLabel");
        if (searchLabel) {
            searchLabel.textContent =
                `${search.total || 0} total searches · ${search.last_7_days || 0} in the last 7 days`;
        }

        // 4. AI ASSISTANT
        const assistantDaily = assistant.daily || [];
        const assistantCanvas = $("assistantChart");

        if (assistantCanvas) {
            window.analyticsCharts.assistant = new ChartJS(assistantCanvas, {
                type: "bar",
                data: {
                    labels: assistantDaily.map(item => item.date.slice(5)),
                    datasets: [{
                        label: "Questions",
                        data: assistantDaily.map(item => Number(item.count || 0)),
                        backgroundColor: "#22aa7d",
                        borderRadius: 6,
                        maxBarThickness: 28
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: { precision: 0 },
                            grid: { color: "#f1edf6" }
                        },
                        x: { grid: { display: false } }
                    }
                }
            });
        }

        const assistantLabel = $("assistantTotalLabel");
        if (assistantLabel) {
            assistantLabel.textContent =
                `${assistant.questions || 0} questions · ${assistant.replies || 0} replies · ${assistant.conversations || 0} conversations`;
        }

        console.log("All four live analytics charts loaded successfully.");

    } catch (error) {
        console.error("Analytics loading failed:", error);

        [
            "documentTotalLabel",
            "searchTotalLabel",
            "assistantTotalLabel"
        ].forEach(id => {
            const element = $(id);
            if (element) element.textContent = "Analytics temporarily unavailable";
        });
    }
}
function setupNavigation() {
    const links = document.querySelectorAll(".nav-item");
    function updateActive() {
        const current = location.hash || "#dashboard";
        links.forEach(link => link.classList.toggle("active", link.getAttribute("href") === current));
    }
    links.forEach(link => link.addEventListener("click", () => {
        links.forEach(item => item.classList.remove("active"));
        link.classList.add("active");
    }));
    window.addEventListener("hashchange", updateActive);
    updateActive();
}

function setupGlobalSearch() {
    const global = $("globalSearch");
    const searchInput = $("searchQuery");
    if (!global || !searchInput) return;

    global.addEventListener("keydown", event => {
        if (event.key === "Enter" && global.value.trim()) {
            searchInput.value = global.value.trim();
            location.hash = "#search";
            searchDocuments();
        }
    });
    document.addEventListener("keydown", event => {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
            event.preventDefault();
            global.focus();
        }
    });
}

document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    checkAgentDashboard();
    initializeAnalytics();
    setInterval(initializeAnalytics, 60000);
    setupNavigation();
    setupGlobalSearch();
    setInterval(checkHealth, 30000);
    setInterval(checkAgentDashboard, 60000);
    if (window.lucide) lucide.createIcons();
});







// ===== HUMAN-IN-THE-LOOP APPROVAL =====

async function requestEmailApproval() {
    const recipient = $("approvalRecipient").value.trim();
    const subject = $("approvalSubject").value.trim();
    const message = $("approvalMessage").value.trim();
    const output = $("approvalResult");

    if (!recipient || !subject || !message) {
        output.textContent = "Please complete all email draft fields.";
        return;
    }

    output.textContent = "Submitting approval request...";

    try {
        const data = await apiRequest("/agent/email-draft/request", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({recipient, subject, message})
        });

        output.innerHTML = `
            <div class="result-card">
                <h3>Approval Request Created</h3>
                <p>Status: ${escapeHTML(data.status)}</p>
                <p>Action ID: ${escapeHTML(data.action_id || "")}</p>
                <p>Human approval is required before draft creation.</p>
                <button class="primary-btn"
                    onclick="approveEmailAction('${escapeHTML(data.action_id || "")}')">
                    Approve
                </button>
                <button class="secondary-btn"
                    onclick="rejectEmailAction('${escapeHTML(data.action_id || "")}')">
                    Reject
                </button>
            </div>`;
    } catch (error) {
        output.textContent = "Approval request failed: " + error.message;
    }
}

async function approveEmailAction(actionId) {
    const output = $("approvalResult");
    output.textContent = "Processing approval...";

    try {
        const data = await apiRequest(
            `/agent/approvals/${encodeURIComponent(actionId)}/approve`,
            {method: "POST"}
        );

        output.innerHTML = `
            <div class="result-card">
                <h3>Approval Processed</h3>
                <p>Status: ${escapeHTML(data.status || "completed")}</p>
                <p>Approval: ${escapeHTML(data.approval_status || "")}</p>
                <p>Email draft created: ${escapeHTML(data.result?.status || "Check result")}</p>
                <p><strong>Note:</strong> This creates a draft only. It does not send an email.</p>
            </div>`;
    } catch (error) {
        output.textContent = "Approval failed: " + error.message;
    }
}

async function rejectEmailAction(actionId) {
    const output = $("approvalResult");
    output.textContent = "Rejecting request...";

    try {
        const data = await apiRequest(
            `/agent/approvals/${encodeURIComponent(actionId)}/reject`,
            {method: "POST"}
        );

        output.textContent = "Approval request rejected. Status: " + data.status;
    } catch (error) {
        output.textContent = "Rejection failed: " + error.message;
    }
}

async function loadPendingApprovals() {
    const output = $("approvalResult");
    output.textContent = "Loading pending approvals...";

    try {
        const data = await apiRequest("/agent/approvals/pending");
        const pending = data.pending || [];

        if (!pending.length) {
            output.textContent = "No pending approvals.";
            return;
        }

        output.innerHTML = pending.map(action => `
            <div class="result-card">
                <h3>Pending Approval</h3>
                <p>Task: ${escapeHTML(action.task)}</p>
                <p>Tool: ${escapeHTML(action.tool_name)}</p>
                <button class="primary-btn"
                    onclick="approveEmailAction('${escapeHTML(action.action_id)}')">Approve</button>
                <button class="secondary-btn"
                    onclick="rejectEmailAction('${escapeHTML(action.action_id)}')">Reject</button>
            </div>
        `).join("");
    } catch (error) {
        output.textContent = "Could not load approvals: " + error.message;
    }
}
