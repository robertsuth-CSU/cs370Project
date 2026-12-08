const knowledgeList = document.getElementById("knowledge-list");
const knowledgeStatus = document.getElementById("knowledge-status");
const knowledgeError = document.getElementById("knowledge-error");

function renderArticles(articles) {
    knowledgeList.innerHTML = "";

    if (!articles || articles.length === 0) {
        knowledgeList.innerHTML = "<p>No financial articles available right now.</p>";
        return;
    }

    articles.forEach((article) => {
        const card = document.createElement("article");
        card.className = "budget-card";
        card.innerHTML = `
            <h3>${article.title}</h3>
            <p>${article.contents}</p>
            <small>Source: ${article.source || "FIN Guide"}</small>
        `;
        knowledgeList.appendChild(card);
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
                ? "Showing articles from external financial knowledge source."
                : "Showing built-in financial guides (set FIN_KNOWLEDGE_API_URL to use an external API).";
        renderArticles(data.articles || []);
    } catch (error) {
        knowledgeError.textContent = error.message || "Failed to load financial knowledge.";
    }
}

loadKnowledge();