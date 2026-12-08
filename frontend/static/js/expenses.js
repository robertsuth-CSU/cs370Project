let liveAccounts = [];
let liveTransactions = [];
let liveCategories = [];

const accountDropdown = document.getElementById("account_id");
const categoryDropdown = document.getElementById("category_id");
const newCategoryInput = document.getElementById("new_category_name");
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

function formatMoney(cents) {
    const num = Number(cents) || 0;
    const absStr = (Math.abs(num) / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    });
    return `${num < 0 ? "-" : ""}$${absStr}`;
}

function getCombinedTransactions() {
    return liveTransactions.map((tx) => ({
        transaction_id: String(tx.expense_id),
        transaction_type: tx.transaction_type || "expense",
        account_id: Number(tx.account_id),
        category_id: Number(tx.category_id),
        amount_cents: Number(tx.amount_cents),
        posted_on: tx.posted_on,
        description: tx.description || "",
    }));
}

function loadAccounts() {
    const previous = accountDropdown.value;
    accountDropdown.innerHTML = `<option value="">Select an account</option>`;
    liveAccounts.forEach((account) => {
        const option = document.createElement("option");
        option.value = String(account.account_id);
        option.textContent = account.name;
        accountDropdown.appendChild(option);
    });
    if (previous) {
        accountDropdown.value = previous;
    }
}

function loadCategories() {
    const previous = categoryDropdown.value;
    categoryDropdown.innerHTML = `<option value="">Select an existing category</option>`;
    liveCategories.forEach((category) => {
        const option = document.createElement("option");
        option.value = String(category.category_id);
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

    monthlyIncome.textContent = formatMoney(incomeTotal);
    monthlyExpenses.textContent = formatMoney(expenseTotal);
    netCashFlow.textContent = formatMoney(netTotal);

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
        const account = liveAccounts.find(
            (item) => Number(item.account_id) === Number(t.account_id)
        );
        const category = liveCategories.find(
            (item) => Number(item.category_id) === Number(t.category_id)
        );
        const isIncome = t.transaction_type === "income";
        const icon = isIncome ? "trending-up" : "shopping-bag";
        const sign = isIncome ? "+" : "-";
        const formattedAmount = `${sign}${formatMoney(t.amount_cents)}`;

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
            <strong class="transaction-amount">${formattedAmount}</strong>
            <div class="transaction-actions">
                <button type="button" class="edit-transaction" data-id="${t.transaction_id}">
                    Edit
                </button>
                <button type="button" class="delete-transaction" data-id="${t.transaction_id}">
                    Delete
                </button>
            </div>
        `;
        expenseList.appendChild(row);
    });

    if (window.lucide) {
        window.lucide.createIcons();
    }
}

async function refreshExpensesPage() {
    const [expData, cats, accData] = await Promise.all([
        getExpenses(""),
        fetchCategories(),
        typeof getAccounts === "function" ? getAccounts() : Promise.resolve({ accounts: [] }),
    ]);
    liveTransactions = expData.expenses || [];
    liveCategories = cats || [];
    liveAccounts = accData.accounts || [];
    loadAccounts();
    loadCategories();
    displaySummary();
    displayTransactions();
}

const today = new Date();
monthSelector.value = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;

refreshExpensesPage().catch((err) => {
    errorMessage.textContent = err.message || "Failed to load transactions.";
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
    const categoryId = categoryDropdown.value;
    const newCategoryName = newCategoryInput.value.trim();
    const amountText = document.getElementById("amount_text").value.replace(/,/g, "").trim();
    const postedOn = document.getElementById("posted_on").value;
    const description = document.getElementById("description").value.trim();

    if (!/^[0-9]{1,8}(?:\.[0-9]{1,2})?$/.test(amountText) || Number(amountText) <= 0) {
        errorMessage.textContent = "Please enter a valid amount.";
        return;
    }

    if (!accountId || !postedOn) {
        errorMessage.textContent = "Please choose an account and date.";
        return;
    }

    if (categoryId === "" && newCategoryName === "") {
        errorMessage.textContent = "Please select an existing category or enter a new category name.";
        return;
    }

    const amountCents = Math.round(Number(amountText) * 100);
    const payload = {
        transaction_type: type,
        account_id: accountId,
        category_id: categoryId !== "" ? Number(categoryId) : null,
        new_category_name: newCategoryName,
        amount_cents: amountCents,
        posted_on: postedOn,
        description,
    };

    try {
        if (editingTransactionId !== null) {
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
        const txId = editButton.dataset.id;
        const tx = liveTransactions.find((item) => String(item.expense_id) === txId);
        if (!tx) {
            return;
        }

        editingTransactionId = txId;
        transactionSubmit.textContent = "Save Changes";
        transactionType.value = tx.transaction_type || "expense";
        accountDropdown.value = String(tx.account_id);
        categoryDropdown.value = String(tx.category_id);
        newCategoryInput.value = "";
        document.getElementById("amount_text").value = (tx.amount_cents / 100).toFixed(2);
        document.getElementById("posted_on").value = tx.posted_on;
        document.getElementById("description").value = tx.description || "";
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