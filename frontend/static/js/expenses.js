const SAMPLE_ACCOUNTS = [
    { account_id: 7, name: "Personal Checking" },
    { account_id: 8, name: "Savings" },
];

const SAMPLE_INCOME = [
    {
        transaction_id: "sample-inc-1",
        transaction_type: "income",
        account_id: 7,
        category_id: 1,
        amount_cents: 250000,
        posted_on: "2026-11-01",
        description: "Monthly paycheck",
    },
];

let liveExpenses = [];
let liveCategories = [];

const accountDropdown = document.getElementById("account_id");
const categoryDropdown = document.getElementById("category_id");
const expenseList = document.getElementById("expense-list");
const monthSelector = document.getElementById("expense-month");

const monthlyIncome = document.getElementById("monthly-income");
const monthlyExpenses = document.getElementById("monthly-expenses");
const netCashFlow = document.getElementById("net-cash-flow");

const incomeBar = document.getElementById("income-bar");
const expenseBar = document.getElementById("expense-bar");
const incomeBarAmount = document.getElementById("income-bar-amount");
const expenseBarAmount = document.getElementById("expense-bar-amount");

const transactionFilter = document.getElementById("transaction-filter");

const showTransactionButton = document.getElementById("show-transaction-form");
const transactionFormSection = document.getElementById("transaction-form-section");
const cancelTransactionButton = document.getElementById("cancel-transaction");
const transactionForm = document.getElementById("expense-form");
const transactionSubmit = document.getElementById("transaction-submit");

let editingTransactionId = null;

const errorMessage = document.getElementById("error-message");
const transactionType = document.getElementById("transaction-type");

function getCombinedTransactions() {
    const mappedExpenses = liveExpenses.map((exp) => ({
        transaction_id: String(exp.expense_id),
        transaction_type: "expense",
        account_id: Number(exp.account_id),
        category_id: Number(exp.category_id),
        amount_cents: Number(exp.amount_cents),
        posted_on: exp.posted_on,
        description: exp.description || "",
    }));
    return [...mappedExpenses, ...SAMPLE_INCOME];
}

function loadAccounts() {
    accountDropdown.innerHTML = `<option value="">Select an account</option>`;
    SAMPLE_ACCOUNTS.forEach((account) => {
        const option = document.createElement("option");
        option.value = account.account_id;
        option.textContent = account.name;
        accountDropdown.appendChild(option);
    });
}

function loadCategories() {
    const previous = categoryDropdown.value;
    categoryDropdown.innerHTML = `<option value="">Select a category</option>`;
    liveCategories.forEach((category) => {
        const option = document.createElement("option");
        option.value = category.category_id;
        option.textContent = category.name;
        categoryDropdown.appendChild(option);
    });
    if (previous) {
        categoryDropdown.value = previous;
    }
}

function displaySummary() {
    const selectedMonth = monthSelector.value;
    const rows = getCombinedTransactions().filter((t) =>
        t.posted_on.startsWith(selectedMonth)
    );

    let incomeTotal = 0;
    let expenseTotal = 0;

    rows.forEach((t) => {
        if (t.transaction_type === "income") {
            incomeTotal += t.amount_cents;
        } else {
            expenseTotal += t.amount_cents;
        }
    });

    const netTotal = incomeTotal - expenseTotal;

    monthlyIncome.textContent = `$${(incomeTotal / 100).toFixed(2)}`;
    monthlyExpenses.textContent = `$${(expenseTotal / 100).toFixed(2)}`;
    netCashFlow.textContent = `$${(netTotal / 100).toFixed(2)}`;

    incomeBarAmount.textContent = monthlyIncome.textContent;
    expenseBarAmount.textContent = monthlyExpenses.textContent;

    const largestTotal = Math.max(incomeTotal, expenseTotal, 1);
    incomeBar.style.width = `${(incomeTotal / largestTotal) * 100}%`;
    expenseBar.style.width = `${(expenseTotal / largestTotal) * 100}%`;
}

function displayTransactions() {
    expenseList.innerHTML = "";

    const selectedMonth = monthSelector.value;
    const selectedFilter = transactionFilter.value;

    const filtered = getCombinedTransactions()
        .filter((t) => t.posted_on.startsWith(selectedMonth))
        .filter((t) => selectedFilter === "all" || t.transaction_type === selectedFilter)
        .sort((a, b) => b.posted_on.localeCompare(a.posted_on));

    if (filtered.length === 0) {
        expenseList.textContent = "No transactions found for this month.";
        return;
    }

    filtered.forEach((t) => {
        const account = SAMPLE_ACCOUNTS.find(
            (item) => Number(item.account_id) === Number(t.account_id)
        );
        const category = liveCategories.find(
            (item) => Number(item.category_id) === Number(t.category_id)
        );
        const isIncome = t.transaction_type === "income";
        const icon = isIncome ? "trending-up" : "shopping-bag";
        const sign = isIncome ? "+" : "-";
        const amount = (t.amount_cents / 100).toFixed(2);

        const row = document.createElement("div");
        row.className = `transaction-item ${isIncome ? "income-item" : "expense-item"}`;
        row.innerHTML = `
            <div class="transaction-icon">
                <i data-lucide="${icon}"></i>
            </div>
            <div class="transaction-details">
                <strong>${t.description || "No description"}</strong>
                <span>${category?.name ?? `Category #${t.category_id}`} · ${account?.name ?? `Account #${t.account_id}`}</span>
            </div>
            <div class="transaction-date">${t.posted_on}</div>
            <strong class="transaction-amount">${sign}$${amount}</strong>
            <div class="transaction-actions">
                ${
                    isIncome
                        ? ""
                        : `
                <button type="button" class="edit-transaction" data-id="${t.transaction_id}">
                    Edit
                </button>
                <button type="button" class="delete-transaction" data-id="${t.transaction_id}">
                    Delete
                </button>`
                }
            </div>
        `;
        expenseList.appendChild(row);
    });

    if (window.lucide) {
        window.lucide.createIcons();
    }
}

async function refreshExpensesPage() {
    const [expData, cats] = await Promise.all([
        getExpenses(""),
        fetchCategories(),
    ]);
    liveExpenses = expData.expenses || [];
    liveCategories = cats || [];
    loadCategories();
    displaySummary();
    displayTransactions();
}

loadAccounts();
refreshExpensesPage().catch((err) => {
    errorMessage.textContent = err.message || "Failed to load expenses.";
});

monthSelector.addEventListener("change", function () {
    displaySummary();
    displayTransactions();
});
transactionFilter.addEventListener("change", displayTransactions);

showTransactionButton.addEventListener("click", function () {
    transactionFormSection.hidden = false;
    transactionFormSection.scrollIntoView({ behavior: "smooth", block: "start" });
});

cancelTransactionButton.addEventListener("click", function () {
    transactionFormSection.hidden = true;
    transactionForm.reset();
    editingTransactionId = null;
    transactionSubmit.textContent = "Add Transaction";
    errorMessage.textContent = "";
});

transactionForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    const type = transactionType.value;
    const accountId = Number(accountDropdown.value);
    const categoryId = Number(categoryDropdown.value);
    const amountText = document.getElementById("amount_text").value.trim();
    const postedOn = document.getElementById("posted_on").value;
    const description = document.getElementById("description").value.trim();

    if (!/^[0-9]{1,7}(?:\.[0-9]{1,2})?$/.test(amountText) || Number(amountText) <= 0) {
        errorMessage.textContent = "Please enter a valid amount.";
        return;
    }

    if (!accountId || !categoryId || !postedOn) {
        errorMessage.textContent = "Please choose an account, category, and date.";
        return;
    }

    const amountCents = Math.round(Number(amountText) * 100);
    const payload = {
        account_id: accountId,
        category_id: categoryId,
        amount_cents: amountCents,
        posted_on: postedOn,
        description,
    };

    try {
        if (type === "income") {
            SAMPLE_INCOME.push({
                transaction_id: `sample-inc-${Date.now()}`,
                transaction_type: "income",
                ...payload,
            });
        } else if (editingTransactionId !== null) {
            await updateExpense(editingTransactionId, payload);
            editingTransactionId = null;
            transactionSubmit.textContent = "Add Transaction";
        } else {
            await saveExpense(payload);
        }

        await refreshExpensesPage();
        monthSelector.value = postedOn.slice(0, 7);
        displaySummary();
        displayTransactions();
        transactionForm.reset();
        errorMessage.textContent = "";
    } catch (error) {
        errorMessage.textContent = error.message || "Unable to save transaction.";
    }
});

expenseList.addEventListener("click", async function (event) {
    const editButton = event.target.closest(".edit-transaction");
    if (editButton) {
        const expId = editButton.dataset.id;
        const expense = liveExpenses.find((item) => String(item.expense_id) === expId);
        if (!expense) {
            return;
        }

        editingTransactionId = expId;
        transactionSubmit.textContent = "Save Changes";
        transactionType.value = "expense";
        accountDropdown.value = String(expense.account_id);
        categoryDropdown.value = String(expense.category_id);
        document.getElementById("amount_text").value = (expense.amount_cents / 100).toFixed(2);
        document.getElementById("posted_on").value = expense.posted_on;
        document.getElementById("description").value = expense.description || "";
        transactionFormSection.hidden = false;
        transactionFormSection.scrollIntoView({ behavior: "smooth", block: "start" });
        return;
    }

    const deleteButton = event.target.closest(".delete-transaction");
    if (!deleteButton) {
        return;
    }

    if (!confirm("Are you sure you want to delete this transaction?")) {
        return;
    }

    try {
        await deleteExpense(deleteButton.dataset.id);
        await refreshExpensesPage();
    } catch (error) {
        errorMessage.textContent = error.message || "Unable to delete transaction.";
    }
});