document.addEventListener("DOMContentLoaded", () => {
    const pollBtn = document.getElementById("pollBtn");
    const tabsContainer = document.getElementById("segmentTabs");
    const tableHeadRow = document.getElementById("tableHeadRow");
    const tableBody = document.getElementById("tableBody");
    const statsBar = document.getElementById("statsBar");

    let segments = [];
    let activeSegment = null;

    init();

    async function init() {
        const res = await fetch("/config");
        const config = await res.json();
        segments = config.segments || [];
        renderTabs();
        if (segments.length > 0) {
            activeSegment = segments[0].key;
            highlightTab(activeSegment);
            await fetchStandings(activeSegment);
        }
    }

    pollBtn.addEventListener("click", async () => {
        pollBtn.textContent = "Polling...";
        pollBtn.disabled = true;
        await fetch("/poll", { method: "POST" });
        if (activeSegment) await fetchStandings(activeSegment);
        pollBtn.textContent = "Poll & Sync";
        pollBtn.disabled = false;
    });

    function renderTabs() {
        tabsContainer.innerHTML = "";
        segments.forEach(seg => {
            const tab = document.createElement("button");
            tab.className = "segment-tab";
            tab.dataset.key = seg.key;
            tab.textContent = seg.name;
            tab.addEventListener("click", async () => {
                activeSegment = seg.key;
                highlightTab(activeSegment);
                await fetchStandings(activeSegment);
            });
            tabsContainer.appendChild(tab);
        });
    }

    function highlightTab(key) {
        document.querySelectorAll(".segment-tab").forEach(t =>
            t.classList.toggle("active", t.dataset.key === key)
        );
    }

    async function fetchStandings(segmentKey) {
        const res = await fetch(`/standings?segment=${encodeURIComponent(segmentKey)}`);
        const data = await res.json();
        renderTable(data.problems, data.participants);
        updateAllBadges();
    }

    async function updateAllBadges() {
        for (const seg of segments) {
            const res = await fetch(`/standings?segment=${encodeURIComponent(seg.key)}`);
            const data = await res.json();
            let pending = 0;
            for (const h of Object.values(data.participants)) {
                for (const p of Object.values(h)) {
                    if (p.status === "pending") pending++;
                }
            }
            const tab = document.querySelector(`.segment-tab[data-key="${seg.key}"]`);
            if (tab) {
                let badge = tab.querySelector(".tab-badge");
                if (!badge) {
                    badge = document.createElement("span");
                    tab.appendChild(badge);
                }
                badge.className = `tab-badge ${pending === 0 ? "zero" : ""}`;
                badge.textContent = pending;
            }
        }
    }

    function renderTable(problems, participants) {
        tableHeadRow.innerHTML = '<th>Participant</th>';
        problems.forEach(p => {
            const th = document.createElement("th");
            th.textContent = p;
            tableHeadRow.appendChild(th);
        });

        tableBody.innerHTML = '';
        const handles = Object.keys(participants).sort();
        let totalPending = 0, totalDone = 0;

        for (const handle of handles) {
            const solvedMap = participants[handle];
            const tr = document.createElement("tr");

            const tdHandle = document.createElement("td");
            tdHandle.className = "participant-name";
            tdHandle.textContent = handle;
            tr.appendChild(tdHandle);

            problems.forEach(p => {
                const td = document.createElement("td");
                const info = solvedMap[p];
                const dot = document.createElement("div");
                dot.className = "status-indicator";

                if (!info) {
                    dot.classList.add("status-empty");
                } else if (info.status === "done") {
                    dot.classList.add("status-done");
                    dot.textContent = "✓";
                    totalDone++;
                } else {
                    dot.classList.add("status-pending");
                    totalPending++;
                    td.classList.add("balloon-cell");

                    const dropdown = document.createElement("div");
                    dropdown.className = "dropdown";
                    const btn = document.createElement("button");
                    btn.textContent = "Assigned?";
                    btn.onclick = async (e) => {
                        e.stopPropagation();
                        await markDone(info.id);
                        dot.classList.remove("status-pending");
                        dot.classList.add("status-done");
                        dot.textContent = "✓";
                        dropdown.remove();
                        td.classList.remove("balloon-cell");
                        td.onclick = null;
                        totalPending--; totalDone++;
                        renderStats(totalPending, totalDone, handles.length);
                        updateAllBadges();
                    };
                    dropdown.appendChild(btn);
                    td.appendChild(dropdown);

                    td.onclick = () => {
                        document.querySelectorAll(".dropdown.active").forEach(d => {
                            if (d !== dropdown) d.classList.remove("active");
                        });
                        dropdown.classList.toggle("active");
                    };
                }

                td.appendChild(dot);
                tr.appendChild(td);
            });
            tableBody.appendChild(tr);
        }
        renderStats(totalPending, totalDone, handles.length);
    }

    function renderStats(pending, done, participants) {
        statsBar.innerHTML = `
            <div class="stat-item"><span class="stat-dot yellow"></span> Pending: <strong>${pending}</strong></div>
            <div class="stat-item"><span class="stat-dot green"></span> Delivered: <strong>${done}</strong></div>
            <div class="stat-item">👥 Participants: <strong>${participants}</strong></div>
        `;
    }

    async function markDone(taskId) {
        await fetch(`/tasks/${taskId}/done`, { method: "POST" });
    }

    document.addEventListener("click", (e) => {
        if (!e.target.closest(".balloon-cell")) {
            document.querySelectorAll(".dropdown.active").forEach(d => d.classList.remove("active"));
        }
    });

    setInterval(() => { if (activeSegment) fetchStandings(activeSegment); }, 15000);
});
