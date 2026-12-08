const knowledgeList = document.getElementById("knowledge-list");
const knowledgeStatus = document.getElementById("knowledge-status");
const knowledgeError = document.getElementById("knowledge-error");

function getExcerpt(text, maxLen = 110) {
    const cleaned = (text || "").trim();
    if (cleaned.length <= maxLen) {
        return cleaned;
    }
    return `${cleaned.slice(0, maxLen).trimEnd()}...`;
}

function renderArticles(articles) {
    knowledgeList.innerHTML = "";

    if (!articles || articles.length === 0) {
        knowledgeList.innerHTML = "<p>No financial articles available right now.</p>";
        return;
    }

    const controls = document.createElement("div");
    controls.style.marginBottom = "16px";
    controls.innerHTML = `
        <button type="button" id="toggle-all-articles">Expand All</button>
    `;
    knowledgeList.appendChild(controls);

    articles.forEach((article, idx) => {
        const fullText = article.contents || "";
        const previewText = getExcerpt(fullText);
        const hasMore = fullText.length > previewText.length;

        const card = document.createElement("article");
        card.className = "budget-card";
        card.dataset.expanded = "false";

        card.innerHTML = `
            <h3>${article.title}</h3>
            <small>Source: ${article.source || "FIN Guide"}</small>
            <p class="article-body">${hasMore ? previewText : fullText}</p>
            ${
                hasMore
                    ? `<button type="button" class="toggle-article-btn" data-index="${idx}">Read More</button>`
                    : ""
            }
        `;

        const toggleBtn = card.querySelector(".toggle-article-btn");
        if (toggleBtn) {
            toggleBtn.addEventListener("click", () => {
                const isExpanded = card.dataset.expanded === "true";
                const bodyEl = card.querySelector(".article-body");
                card.dataset.expanded = String(!isExpanded);
                bodyEl.textContent = !isExpanded ? fullText : previewText;
                toggleBtn.textContent = !isExpanded ? "Show Less" : "Read More";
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
            const btn = card.querySelector(".toggle-article-btn");
            const article = articles[idx];
            if (!article || !bodyEl) {
                return;
            }
            const fullText = article.contents || "";
            const previewText = getExcerpt(fullText);
            card.dataset.expanded = String(allExpanded);
            bodyEl.textContent = allExpanded ? fullText : previewText;
            if (btn) {
                btn.textContent = allExpanded ? "Show Less" : "Read More";
            }
        });
        toggleAllBtn.textContent = allExpanded ? "Collapse All" : "Expand All";
    });
}

async function loadKnowledge() {
    knowledgeError.textContent = "";
    try {
        const response = await fetch("/api/knowledge");
        const data = await response.json();
        if (!response.ok) {
            throw new Error(data.error?.message || "Unable to load financial knowledge.");
        }
        knowledgeStatus.textContent =
            data.source_mode === "external_api"
                ? "Showing articles from external financial knowledge source (click Read More to expand)."
                : "Showing built-in financial guides (click Read More to expand).";
        renderArticles(data.articles || []);
    } catch (error) {
        knowledgeError.textContent = error.message || "Failed to load financial knowledge.";
    }
}

loadKnowledge();