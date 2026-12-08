const GOAL_API_URL = "/api/goals";

async function getGoals() {
    const response = await fetch(GOAL_API_URL);
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to load goals.");
    }
    return data;
}

async function createGoal(goal) {
    const response = await fetch(GOAL_API_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(goal),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to create goal.");
    }
    return data;
}

async function updateGoal(goalId, goal) {
    const response = await fetch(`${GOAL_API_URL}/${encodeURIComponent(goalId)}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(goal),
    });
    const data = await response.json();
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to update goal.");
    }
    return data;
}

async function deleteGoal(goalId) {
    const response = await fetch(`${GOAL_API_URL}/${encodeURIComponent(goalId)}`, {
        method: "DELETE",
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
        throw new Error(data.error?.message || "Unable to delete goal.");
    }
    return true;
}


