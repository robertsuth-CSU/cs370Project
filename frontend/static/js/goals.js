const goalForm = document.getElementById("goal-form");
const goalList = document.getElementById("goal-list");
const goalError = document.getElementById("goal-error");

const formHeading = document.getElementById("form-heading");
const goalSubmit = document.getElementById("goal-submit");
const cancelEdit = document.getElementById("cancel-edit");

const goalName = document.getElementById("name");
const targetAmount = document.getElementById("target_amount_text");
const currentAmount = document.getElementById("current_amount_text");
const targetDate = document.getElementById("target_date");

const totalGoals = document.getElementById("total-goals");
const completedGoals = document.getElementById("completed-goals");
const totalSaved = document.getElementById("total-saved");

let editingGoalId = null;
let liveGoals = [];

function formatMoney(cents) {
    const num = Number(cents) || 0;
    const absStr = (Math.abs(num) / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    });
    return `${num < 0 ? "-" : ""}$${absStr}`;
}

function parseDollarInput(rawValue) {
    const cleaned = String(rawValue || "").replace(/,/g, "").trim();
    return Number(cleaned);
}

function displayGoals() {
    goalList.innerHTML = "";

    const completed = liveGoals.filter(
        (goal) =>
            Number(goal.target_amount_cents) > 0 &&
            Number(goal.current_amount_cents) >= Number(goal.target_amount_cents)
    ).length;

    const savedTotal = liveGoals.reduce(
        (total, goal) => total + Number(goal.current_amount_cents),
        0
    );

    totalGoals.textContent = liveGoals.length;
    completedGoals.textContent = completed;
    totalSaved.textContent = formatMoney(savedTotal);

    if (liveGoals.length === 0) {
        goalList.innerHTML = "<p>No financial goals yet. Create one on the left!</p>";
        return;
    }

    liveGoals.forEach((goal) => {
        const target = formatMoney(goal.target_amount_cents);
        const saved = formatMoney(goal.current_amount_cents);
        const remaining = formatMoney(goal.remaining_amount_cents);

        const progressPercentage =
            Number(goal.target_amount_cents) > 0
                ? Math.min(
                      (Number(goal.current_amount_cents) /
                          Number(goal.target_amount_cents)) *
                          100,
                      100
                  )
                : 0;

        const isCompleted = progressPercentage >= 100;

        let goalIcon = "target";
        const nameLower = goal.name.toLowerCase();
        if (nameLower.includes("car")) {
            goalIcon = "car-front";
        } else if (nameLower.includes("home") || nameLower.includes("house")) {
            goalIcon = "house";
        } else if (nameLower.includes("vacation") || nameLower.includes("travel")) {
            goalIcon = "plane";
        }

        const safeId = String(goal.goal_id).replace(/'/g, "\\'");

        goalList.innerHTML += `
            <div class="goal-card">
                <div class="goal-card-icon">
                    <i data-lucide="${goalIcon}"></i>
                </div>

                <div class="goal-card-details">
                    <h3>${goal.name}</h3>
                    <p class="goal-description">
                        ${isCompleted ? "You've reached your goal!" : "Keep working toward your goal."}
                    </p>

                    <div class="goal-progress-container">
                        <div class="goal-progress-fill" style="width: ${progressPercentage}%"></div>
                    </div>

                    <div class="goal-amounts">
                        <span>${saved} / ${target}</span>
                        <strong>${progressPercentage.toFixed(0)}%</strong>
                    </div>

                    <p class="goal-remaining">${remaining} remaining</p>
                </div>

                <div class="goal-card-actions">
                    <p class="goal-deadline">
                        <i data-lucide="calendar-days"></i>
                        ${goal.target_date}
                    </p>

                    <div class="goal-buttons">
                        <button type="button" onclick="editGoal('${safeId}')">
                            Edit
                        </button>
                        <button type="button" onclick="removeGoal('${safeId}')">
                            Delete
                        </button>
                    </div>
                </div>
            </div>
        `;
    });

    if (window.lucide) {
        window.lucide.createIcons();
    }
}

async function refreshGoalsPage() {
    const data = await getGoals();
    liveGoals = data.goals || [];
    displayGoals();
}

function editGoal(goalId) {
    const goal = liveGoals.find((item) => String(item.goal_id) === String(goalId));
    if (!goal) {
        return;
    }

    goalName.value = goal.name;
    targetAmount.value = (Number(goal.target_amount_cents) / 100).toFixed(2);
    currentAmount.value = (Number(goal.current_amount_cents) / 100).toFixed(2);
    targetDate.value = goal.target_date;

    editingGoalId = String(goal.goal_id);
    formHeading.textContent = "Edit Goal";
    goalSubmit.textContent = "Update Goal";
    cancelEdit.hidden = false;
    goalError.textContent = "";
    goalForm.scrollIntoView({ behavior: "smooth" });
}

async function removeGoal(goalId) {
    if (!confirm("Are you sure you want to delete this goal?")) {
        return;
    }

    try {
        await deleteGoal(goalId);
        await refreshGoalsPage();
    } catch (error) {
        goalError.textContent = error.message || "Unable to delete goal.";
    }
}

goalForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    goalError.textContent = "";

    const cleanedTarget = targetAmount.value.replace(/,/g, "").trim();
    const cleanedCurrent = currentAmount.value.replace(/,/g, "").trim() || "0";

    const payload = {
        name: goalName.value.trim(),
        target_amount_text: cleanedTarget,
        current_amount_text: cleanedCurrent,
        target_date: targetDate.value,
    };

    if (!payload.name) {
        goalError.textContent = "Please enter a goal name.";
        return;
    }

    const amount = parseDollarInput(cleanedTarget);
    if (!Number.isFinite(amount) || amount <= 0) {
        goalError.textContent = "Please enter a valid target amount greater than zero.";
        return;
    }

    const saved = parseDollarInput(cleanedCurrent);
    if (!Number.isFinite(saved) || saved < 0) {
        goalError.textContent = "Current saved amount cannot be negative.";
        return;
    }

    try {
        if (editingGoalId === null) {
            await createGoal(payload);
        } else {
            await updateGoal(editingGoalId, payload);
        }

        await refreshGoalsPage();
        goalForm.reset();
        currentAmount.value = "0.00";
        editingGoalId = null;
        formHeading.textContent = "Add a New Goal";
        goalSubmit.textContent = "Create Goal";
        cancelEdit.hidden = true;
    } catch (error) {
        goalError.textContent = error.message || "Unable to save goal.";
    }
});

cancelEdit.addEventListener("click", function () {
    goalForm.reset();
    currentAmount.value = "0.00";
    editingGoalId = null;
    formHeading.textContent = "Add a New Goal";
    goalSubmit.textContent = "Create Goal";
    cancelEdit.hidden = true;
    goalError.textContent = "";
});

refreshGoalsPage().catch((err) => {
    goalError.textContent = err.message || "Failed to load goals.";
});