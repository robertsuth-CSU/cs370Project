const budgetForm = document.getElementById("budget-form");
const budgetList = document.getElementById("budget-list");
const budgetError = document.getElementById("budget-error");

const formHeading = document.getElementById("form-heading");
const budgetSubmit = document.getElementById("budget-submit");
const cancelEdit = document.getElementById("cancel-edit");

const budgetNameInput = document.getElementById("budget_name");
const categorySelect = document.getElementById("category_id");
const newCategoryInput = document.getElementById("new_category_name");
const budgetLimit = document.getElementById("limit_text");
const budgetPeriod = document.getElementById("period");

const budgetMonth = document.getElementById("budget-month");
const overviewPeriod = document.getElementById("overview-period");
const overviewHeading = document.getElementById("overview-heading");
const dateSelectorLabel = document.getElementById("date-selector-label");

const monthlySpent = document.getElementById("monthly-spent");
const monthlySpentTotal = document.getElementById("monthly-spent-total");
const monthlyBudgetTotal = document.getElementById("monthly-budget-total");
const monthlyRemaining = document.getElementById("monthly-remaining");
const monthlyBudgetStatus = document.getElementById("monthly-budget-status");
const monthlySpendingChart = document.getElementById("monthly-spending-chart");

let editingBudgetId = null;
let currentBudgets = [];
let currentCategories = [];
let currentExpenses = [];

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

function updateOverviewPeriod() {
    const period = overviewPeriod.value;

    if (period === "Weekly") {
        overviewHeading.textContent = "Weekly Overview";
        dateSelectorLabel.textContent = "Select Week";
        budgetMonth.type = "week";
    } else if (period === "Monthly") {
        overviewHeading.textContent = "Monthly Overview";
        dateSelectorLabel.textContent = "Select Month";
        budgetMonth.type = "month";
    } else if (period === "Yearly") {
        overviewHeading.textContent = "Yearly Overview";
        dateSelectorLabel.textContent = "Select Year";
        budgetMonth.type = "number";
        budgetMonth.min = "2000";
        budgetMonth.max = "2100";
    }
}

function getSelectedPeriodBounds(periodName, selectedDate) {
    let startDate;
    let endDate;

    if (periodName === "Monthly") {
        const [year, month] = String(selectedDate).split("-").map(Number);
        startDate = new Date(year, month - 1, 1);
        endDate = new Date(year, month, 1);
    } else if (periodName === "Weekly") {
        const [year, week] = String(selectedDate).split("-W").map(Number);
        startDate = new Date(year, 0, 1 + (week - 1) * 7);
        const day = startDate.getDay();
        startDate.setDate(startDate.getDate() - day + (day === 0 ? -6 : 1));
        endDate = new Date(startDate);
        endDate.setDate(endDate.getDate() + 7);
    } else {
        const year = Number(selectedDate);
        startDate = new Date(year, 0, 1);
        endDate = new Date(year + 1, 0, 1);
    }

    return {
        start: startDate.toISOString().split("T")[0],
        end: endDate.toISOString().split("T")[0],
    };
}

function getBudgetSpendingForSelection(budget) {
    if (typeof budget.spent_cents === "number" && !budgetMonth.value) {
        return budget.spent_cents;
    }

    const { start, end } = getSelectedPeriodBounds(budget.period, budgetMonth.value);
    const matching = currentExpenses.filter(
        (expense) =>
            Number(expense.category_id) === Number(budget.category_id) &&
            expense.posted_on >= start &&
            expense.posted_on < end
    );

    if (matching.length > 0) {
        return matching.reduce((total, expense) => total + Number(expense.amount_cents), 0);
    }

    return typeof budget.spent_cents === "number" ? budget.spent_cents : 0;
}

function displayBudgets() {
    budgetList.innerHTML = "";

    if (currentBudgets.length === 0) {
        budgetList.innerHTML = "<p>No budgets created yet.</p>";
        return;
    }

    currentBudgets.forEach((budget) => {
        const spentCents =
            typeof budget.spent_cents === "number"
                ? budget.spent_cents
                : getBudgetSpendingForSelection(budget);
        const remainingCents =
            typeof budget.remaining_cents === "number"
                ? budget.remaining_cents
                : budget.limit_cents - spentCents;

        const limit = formatMoney(budget.limit_cents);
        const spent = formatMoney(spentCents);
        const remaining = formatMoney(remainingCents);

        const spendingPercentage =
            budget.limit_cents > 0 ? (spentCents / budget.limit_cents) * 100 : 0;

        let budgetStatus = "On Track";
        if (spendingPercentage >= 100) {
            budgetStatus = "Budget Reached";
        } else if (spendingPercentage >= 80) {
            budgetStatus = "Almost at Limit";
        }

        const safeId = String(budget.budget_id).replace(/'/g, "\\'");
        const title = budget.name || budget.category_name || "Untitled Budget";
        const catLabel = budget.category_name || "Uncategorized";

        budgetList.innerHTML += `
            <div class="budget-card">
                <h3>${title}</h3>
                <p>Category: <strong>${catLabel}</strong> · Period: ${budget.period}</p>

                <div class="budget-card-amounts">
                    <div>
                        <span>Spent</span>
                        <strong>${spent}</strong>
                    </div>
                    <div>
                        <span>Budget Limit</span>
                        <strong>${limit}</strong>
                    </div>
                    <div>
                        <span>Remaining</span>
                        <strong>${remaining}</strong>
                    </div>
                </div>

                <p class="budget-usage">${spendingPercentage.toFixed(1)}% used</p>
                <p class="budget-status-label">${budgetStatus}</p>

                <button type="button" onclick="editBudget('${safeId}')">Edit</button>
                <button type="button" onclick="removeBudget('${safeId}')">Delete</button>
            </div>
        `;
    });
}

function displayMonthlyOverview() {
    const selectedPeriod = overviewPeriod.value;
    const selectedDate = budgetMonth.value;

    const selectedBudgets = currentBudgets.filter(
        (budget) => budget.period === selectedPeriod
    );

    const totalBudget = selectedBudgets.reduce(
        (total, budget) => total + Number(budget.limit_cents),
        0
    );

    const { start, end } = getSelectedPeriodBounds(selectedPeriod, selectedDate);
    const totalSpent = currentExpenses
        .filter(
            (expense) =>
                expense.posted_on >= start &&
                expense.posted_on < end &&
                selectedBudgets.some(
                    (budget) => Number(budget.category_id) === Number(expense.category_id)
                )
        )
        .reduce((total, expense) => total + Number(expense.amount_cents), 0);

    const remaining = totalBudget - totalSpent;
    const percentage =
        totalBudget > 0 ? Math.min((totalSpent / totalBudget) * 100, 100) : 0;

    monthlySpent.textContent = formatMoney(totalSpent);
    monthlySpentTotal.textContent = formatMoney(totalSpent);
    monthlyBudgetTotal.textContent = formatMoney(totalBudget);
    monthlyRemaining.textContent = formatMoney(remaining);

    monthlySpendingChart.style.background = `conic-gradient(#D9A62E ${percentage}%, #EDE7D8 ${percentage}% 100%)`;

    if (totalBudget === 0) {
        monthlyBudgetStatus.textContent = `Create a ${selectedPeriod.toLowerCase()} budget to get started.`;
    } else if (totalSpent > totalBudget) {
        monthlyBudgetStatus.textContent = `You've exceeded your ${selectedPeriod.toLowerCase()} budget.`;
    } else if (percentage >= 80) {
        monthlyBudgetStatus.textContent = "You're getting close to your spending limit.";
    } else {
        monthlyBudgetStatus.textContent = "You're doing great! Keep managing your spending.";
    }
}

function displayCategories() {
    const previousValue = categorySelect.value;
    categorySelect.innerHTML = `<option value="">Select an existing category</option>`;
    currentCategories.forEach((category) => {
        const option = document.createElement("option");
        option.value = category.category_id;
        option.textContent = category.name;
        categorySelect.appendChild(option);
    });
    if (previousValue) {
        categorySelect.value = previousValue;
    }
}

function editBudget(budgetId) {
    const budget = currentBudgets.find(
        (item) => String(item.budget_id) === String(budgetId)
    );
    if (!budget) {
        return;
    }

    budgetNameInput.value = budget.name || budget.category_name || "";
    if (budget.category_id != null) {
        categorySelect.value = String(budget.category_id);
    }
    newCategoryInput.value = "";
    budgetLimit.value = (budget.limit_cents / 100).toFixed(2);
    budgetPeriod.value = budget.period;

    editingBudgetId = String(budget.budget_id);
    formHeading.textContent = "Edit Budget";
    budgetSubmit.textContent = "Update Budget";
    cancelEdit.hidden = false;
    budgetError.textContent = "";
    budgetForm.scrollIntoView({ behavior: "smooth" });
}

async function removeBudget(budgetId) {
    const confirmDelete = confirm("Are you sure you want to delete this budget?");
    if (!confirmDelete) {
        return;
    }

    try {
        await deleteBudget(budgetId);
        await refreshBudgetPageData();
    } catch (error) {
        budgetError.textContent = error.message || "Unable to delete budget.";
    }
}

async function refreshBudgetPageData() {
    const data = await getBudgets();
    currentBudgets = data.budgets || [];
    currentCategories = data.categories || [];
    currentExpenses = data.expenses || [];
    displayCategories();
    displayBudgets();
    displayMonthlyOverview();
}

const today = new Date();
budgetMonth.value = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;

budgetMonth.addEventListener("change", function () {
    displayBudgets();
    displayMonthlyOverview();
});

overviewPeriod.addEventListener("change", function () {
    updateOverviewPeriod();
    displayBudgets();
    displayMonthlyOverview();
});

budgetForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const cleanedLimit = budgetLimit.value.replace(/,/g, "").trim();
    const budget = {
        name: budgetNameInput.value.trim(),
        category_id: categorySelect.value,
        new_category_name: newCategoryInput.value.trim(),
        limit_text: cleanedLimit,
        period: budgetPeriod.value,
    };

    budgetError.textContent = "";

    if (!budget.name) {
        budgetError.textContent = "Please enter a budget name.";
        return;
    }

    if (budget.category_id === "" && budget.new_category_name === "") {
        budgetError.textContent = "Please select an existing category or enter a new category name.";
        return;
    }

    if (budget.period === "") {
        budgetError.textContent = "Please select a budget period.";
        return;
    }

    const limit = parseDollarInput(cleanedLimit);
    if (cleanedLimit === "" || !Number.isFinite(limit) || limit <= 0) {
        budgetError.textContent = "Please enter a valid budget limit.";
        return;
    }

    try {
        if (editingBudgetId !== null) {
            await updateBudget(editingBudgetId, budget);
        } else {
            await createBudget(budget);
        }

        await refreshBudgetPageData();
        budgetForm.reset();
        editingBudgetId = null;
        formHeading.textContent = "Create a Budget";
        budgetSubmit.textContent = "Create Budget";
        cancelEdit.hidden = true;
    } catch (error) {
        budgetError.textContent =
            error.message || "Something went wrong. Please try again.";
    }
});

cancelEdit.addEventListener("click", function () {
    budgetForm.reset();
    editingBudgetId = null;
    formHeading.textContent = "Create a Budget";
    budgetSubmit.textContent = "Create Budget";
    cancelEdit.hidden = true;
    budgetError.textContent = "";
});

refreshBudgetPageData().catch((err) => {
    budgetError.textContent = err.message || "Failed to load budget data.";
});