const knowledgeList = document.getElementById("knowledge-list");
const knowledgeStatus = document.getElementById("knowledge-status");
const knowledgeError = document.getElementById("knowledge-error");

const searchForm = document.getElementById("knowledge-search-form");
const searchInput = document.getElementById("knowledge-search-input");
const sourceFilter = document.getElementById("knowledge-source-filter");
const resetBtn = document.getElementById("knowledge-reset-btn");

function renderArticles(articles) {
    knowledgeList.innerHTML = "";

    const selectedSource = sourceFilter.value;
    const filtered = (articles || []).filter(
        (article) => selectedSource === "all" || article.source === selectedSource
    );

    if (filtered.length === 0) {
        knowledgeList.innerHTML = "<p>No matching financial articles found. Try another search term.</p>";
        return;
    }

    const controls = document.createElement("div");
    controls.style.marginBottom = "16px";
    controls.innerHTML = `
        <button type="button" id="toggle-all-articles">Expand All Full Articles</button>
    `;
    knowledgeList.appendChild(controls);

    filtered.forEach((article, idx) => {
        const summaryText = article.contents || "";
        const fullText = article.full_contents || summaryText;
        const canExpand = fullText.length > summaryText.length || Boolean(article.url);

        const card = document.createElement("article");
        card.className = "budget-card";
        card.dataset.expanded = "false";

        card.innerHTML = `
            <h3>${article.title}</h3>
            <small>Source: ${article.source || "FIN Guide"}</small>
            <p class="article-body">${summaryText}</p>
            <div class="article-extra" style="display: none; margin-top: 10px;">
                ${
                    article.url
                        ? `<p><a href="${article.url}" target="_blank" rel="noopener noreferrer">Open Original Reference</a></p>`
                        : ""
                }
            </div>
            ${
                canExpand
                    ? `<button type="button" class="toggle-article-btn" data-index="${idx}" style="margin-top: 10px;">Read Full Article</button>`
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
                bodyEl.textContent = !isExpanded ? fullText : summaryText;
                if (extraEl) {
                    extraEl.style.display = !isExpanded ? "block" : "none";
                }
                toggleBtn.textContent = !isExpanded ? "Show Summary" : "Read Full Article";
            });
        }

        knowledgeList.appendChild(card);
    });

    const toggleAllBtn = document.getElementById("toggle-all-articles");
    let allExpanded = false;
    toggleAllBtn.addEventListener("click", () => {
        allExpanded = !allExpanded;
        const cards = knowledgeList.querySelectorAll("article.budget-card");
        cards.forEach((card, idx) => {
            const bodyEl = card.querySelector(".article-body");
            const extraEl = card.querySelector(".article-extra");
            const btn = card.querySelector(".toggle-article-btn");
            const article = filtered[idx];
            if (!article || !bodyEl) {
                return;
            }
            const summaryText = article.contents || "";
            const fullText = article.full_contents || summaryText;
            card.dataset.expanded = String(allExpanded);
            bodyEl.textContent = allExpanded ? fullText : summaryText;
            if (extraEl) {
                extraEl.style.display = allExpanded ? "block" : "none";
            }
            if (btn) {
                btn.textContent = allExpanded ? "Show Summary" : "Read Full Article";
            }
        });
        toggleAllBtn.textContent = allExpanded ? "Collapse All" : "Expand All Full Articles";
    });
}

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
            ? `Showing results for "${query}" — click "Read Full Article" to expand complete text.`
            : "Showing financial guides & feeds — search a topic or click \"Read Full Article\" to expand.";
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