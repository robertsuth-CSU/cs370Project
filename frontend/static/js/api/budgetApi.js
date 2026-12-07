const BUDGET_API_URL = "/api/budgets";
const CATEGORY_API_URL = "/api/categories";

async function getCategories() {
    const response = await fetch(CATEGORY_API_URL);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to load categories.");
    }
    return data.categories || [];
}

async function getBudgets() {
    const response = await fetch(BUDGET_API_URL);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to load budgets.");
    }
    return data;
}

async function createBudget(budget) {
    const response = await fetch(BUDGET_API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(budget),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to create budget.");
    }
    return data;
}

async function updateBudget(budgetId, budget) {
    const response = await fetch(`${BUDGET_API_URL}/${encodeURIComponent(budgetId)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(budget),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to update budget.");
    }
    return data;
}

async function deleteBudget(budgetId) {
    const response = await fetch(`${BUDGET_API_URL}/${encodeURIComponent(budgetId)}`, {
        method: "DELETE",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to delete budget.");
    }
    return true;
}