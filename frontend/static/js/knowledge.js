const knowledgeList = document.getElementById("knowledge-list");
const knowledgeStatus = document.getElementById("knowledge-status");
const knowledgeError = document.getElementById("knowledge-error");
const toggleAllBtn = document.getElementById("toggle-all-articles");

const searchForm = document.getElementById("knowledge-search-form");
const searchInput = document.getElementById("knowledge-search-input");
const sourceFilter = document.getElementById("knowledge-source-filter");
const resetBtn = document.getElementById("knowledge-reset-btn");

let currentFilteredArticles = [];
let allExpanded = false;

function formatParagraphs(text) {
    return String(text || "")
        .split(/\n+/)
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line) => {
            const formatted = line.replace(/^(Step\s+\d+:|Tip:)/i, "<strong>$1</strong>");
            return `<p>${formatted}</p>`;
        })
        .join("");
}

function renderArticles(articles) {
    knowledgeList.innerHTML = "";
    allExpanded = false;
    toggleAllBtn.textContent = "Expand All Step-by-Step Guides";

    const selectedSource = sourceFilter.value;
    currentFilteredArticles = (articles || []).filter(
        (article) => selectedSource === "all" || article.source === selectedSource
    );

    if (currentFilteredArticles.length === 0) {
        toggleAllBtn.hidden = true;
        knowledgeList.innerHTML = "<p>No matching guides or tips found. Try another keyword or click Reset.</p>";
        return;
    }

    toggleAllBtn.hidden = false;

    currentFilteredArticles.forEach((article, idx) => {
        const summaryText = article.contents || "";
        const fullText = article.full_contents || summaryText;
        const canExpand = fullText !== summaryText || Boolean(article.url);
        const isInvestor = String(article.source || "").toLowerCase().includes("investor");

        const card = document.createElement("article");
        card.className = `knowledge-card ${isInvestor ? "knowledge-card--investor" : ""}`;
        card.dataset.expanded = "false";

        card.innerHTML = `
            <div>
                <div class="knowledge-card-header">
                    <span class="knowledge-badge">${article.source || "Federal Reserve Education"}</span>
                    <h3>${article.title}</h3>
                </div>
                <div class="article-body" style="margin-top: 12px;">${formatParagraphs(summaryText)}</div>
                <div class="article-extra" style="display: none; margin-top: 12px;">
                    ${
                        article.url
                            ? `<p><a href="${article.url}" target="_blank" rel="noopener noreferrer">Open Official Resource &rarr;</a></p>`
                            : ""
                    }
                </div>
            </div>
            ${
                canExpand
                    ? `<div class="knowledge-card-footer">
                           <button type="button" class="toggle-article-btn" data-index="${idx}">Read How-To Steps</button>
                       </div>`
                    : ""
            }
        `;

        const toggleBtn = card.querySelector(".toggle-article-btn");
        if (toggleBtn) {
            toggleBtn.addEventListener("click", () => {
                const isExpanded = card.dataset.expanded === "true";
                const bodyEl = card.querySelector(".article-body");
                const extraEl = card.querySelector(".article-extra");
                card.dataset.expanded = String(!isExpanded);
                bodyEl.innerHTML = formatParagraphs(!isExpanded ? fullText : summaryText);
                if (extraEl) {
                    extraEl.style.display = !isExpanded ? "block" : "none";
                }
                toggleBtn.textContent = !isExpanded ? "Show Summary" : "Read How-To Steps";
            });
        }

        knowledgeList.appendChild(card);
    });
}

toggleAllBtn.addEventListener("click", () => {
    allExpanded = !allExpanded;
    const cards = knowledgeList.querySelectorAll("article.knowledge-card");
    cards.forEach((card, idx) => {
        const bodyEl = card.querySelector(".article-body");
        const extraEl = card.querySelector(".article-extra");
        const btn = card.querySelector(".toggle-article-btn");
        const article = currentFilteredArticles[idx];
        if (!article || !bodyEl) {
            return;
        }
        const summaryText = article.contents || "";
        const fullText = article.full_contents || summaryText;
        card.dataset.expanded = String(allExpanded);
        bodyEl.innerHTML = formatParagraphs(allExpanded ? fullText : summaryText);
        if (extraEl) {
            extraEl.style.display = allExpanded ? "block" : "none";
        }
        if (btn) {
            btn.textContent = allExpanded ? "Show Summary" : "Read How-To Steps";
        }
    });
    toggleAllBtn.textContent = allExpanded ? "Collapse All" : "Expand All Step-by-Step Guides";
});

async function loadKnowledge(query = "") {
    knowledgeError.textContent = "";
    const params = query ? `?q=${encodeURIComponent(query)}` : "";
    try {
        const response = await fetch(`/api/knowledge${params}`);
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error?.message || "Unable to load financial knowledge.");
        }
        knowledgeStatus.textContent = query
            ? `Showing results for "${query}" — click "Read How-To Steps" for the full walkthrough.`
            : 'Showing how-to guides & tips — search a topic or click "Read How-To Steps" to expand.';
        renderArticles(data.articles || []);
    } catch (error) {
        knowledgeError.textContent = error.message || "Failed to load financial knowledge.";
    }
}

searchForm.addEventListener("submit", function (event) {
    event.preventDefault();
    loadKnowledge(searchInput.value.trim());
});

sourceFilter.addEventListener("change", function () {
    loadKnowledge(searchInput.value.trim());
});

resetBtn.addEventListener("click", function () {
    searchInput.value = "";
    sourceFilter.value = "all";
    loadKnowledge("");
});

loadKnowledge("");