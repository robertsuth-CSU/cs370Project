const API_BASE_URL = "/api/expenses";
const CATEGORY_URL = "/api/categories";

async function getExpenses(month = "") {
    const query = month ? `?month=${encodeURIComponent(month)}` : "";
    const response = await fetch(`${API_BASE_URL}${query}`);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to load expenses.");
    }
    return data;
}

async function saveExpense(expense) {
    const response = await fetch(API_BASE_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(expense),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to save expense.");
    }
    return data;
}

async function updateExpense(expenseId, expense) {
    const response = await fetch(`${API_BASE_URL}/${encodeURIComponent(expenseId)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(expense),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to update expense.");
    }
    return data;
}

async function deleteExpense(expenseId) {
    const response = await fetch(`${API_BASE_URL}/${encodeURIComponent(expenseId)}`, {
        method: "DELETE",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to delete expense.");
    }
    return true;
}

async function fetchCategories() {
    const response = await fetch(CATEGORY_URL);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to load categories.");
    }
    return data.categories || [];
}