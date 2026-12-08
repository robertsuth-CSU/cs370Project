let liveAccounts = [];
let liveRecentActivity = [];
let liveTotalBalanceCents = 0;

const accountForm = document.getElementById("account-form");
const accountList = document.getElementById("account-list");
const totalBalance = document.getElementById("total-balance");
const accountError = document.getElementById("account-error");
const formHeading = document.getElementById("form-heading");
const accountSubmit = document.getElementById("account-submit");
const cancelEdit = document.getElementById("cancel-edit");

const accountName = document.getElementById("name");
const accountType = document.getElementById("account_type");
const accountNumberInput = document.getElementById("account_number");
const initialBalance = document.getElementById("initial_balance_text");

const balanceAdjustRow = document.getElementById("balance-adjust-row");
const adjustMode = document.getElementById("adjust_mode");
const adjustAmountInput = document.getElementById("adjust_amount_text");
const applyBalanceAdjustBtn = document.getElementById("apply-balance-adjust");

let editingAccountId = null;

function formatCurrencyCents(cents, showSign = false) {
    const numCents = Number(cents) || 0;
    const absDollars = (Math.abs(numCents) / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
    });
    if (showSign) {
        return `${numCents >= 0 ? "+" : "-"}$${absDollars}`;
    }
    return `${numCents < 0 ? "-" : ""}$${absDollars}`;
}

function parseCurrencyInput(rawValue) {
    const cleaned = String(rawValue || "").replace(/,/g, "").trim();
    return Number(cleaned);
}

function displayAccounts() {
    accountList.innerHTML = "";

    if (liveAccounts.length === 0) {
        accountList.innerHTML = "<p>No accounts added yet. Create your first account below.</p>";
        return;
    }

    liveAccounts.forEach((account) => {
        let accountIcon = "wallet";
        if (account.account_type === "Savings") {
            accountIcon = "piggy-bank";
        } else if (account.account_type === "Credit") {
            accountIcon = "credit-card";
        }

        const maskedLabel = account.account_number_masked
            ? ` · ${account.account_number_masked}`
            : "";

        const accountItem = document.createElement("div");
        accountItem.classList.add("account-item");
        accountItem.innerHTML = `
            <span class="account-icon ${account.account_type.toLowerCase()}-icon">
                <i data-lucide="${accountIcon}"></i>
            </span>
            <h4>${account.name}</h4>
            <p>Account Type: ${account.account_type}${maskedLabel}</p>
            <p class="account-balance">
                ${formatCurrencyCents(account.balance_cents)}
            </p>
            <button type="button" onclick="editAccount(${account.account_id})">
                Edit
            </button>
            <button type="button" onclick="removeAccount(${account.account_id})">
                Delete
            </button>
        `;
        accountList.appendChild(accountItem);
    });

    if (window.lucide) {
        window.lucide.createIcons();
    }
}

function displayTotalBalance() {
    totalBalance.textContent = formatCurrencyCents(liveTotalBalanceCents);
}

function displayRecentActivity() {
    const activityList = document.getElementById("recent-activity-list");
    activityList.innerHTML = "";

    if (liveRecentActivity.length === 0) {
        activityList.innerHTML = "<p>No recent transactions yet.</p>";
        return;
    }

    liveRecentActivity.forEach((activity) => {
        const activityItem = document.createElement("div");
        activityItem.classList.add("activity-item");

        const cents = Number(activity.amount_cents) || 0;
        activityItem.innerHTML = `
            <p>${activity.date}</p>
            <p>${activity.description}</p>
            <p>${activity.account_name}</p>
            <p class="${cents >= 0 ? "positive-amount" : "negative-amount"}">
                ${formatCurrencyCents(cents, true)}
            </p>
        `;
        activityList.appendChild(activityItem);
    });
}

async function refreshAccountsPage() {
    const data = await getAccounts();
    liveAccounts = data.accounts || [];
    liveTotalBalanceCents = data.total_balance_cents || 0;
    liveRecentActivity = data.recent_activity || [];
    displayAccounts();
    displayTotalBalance();
    displayRecentActivity();
}

applyBalanceAdjustBtn.addEventListener("click", function () {
    accountError.textContent = "";
    const delta = parseCurrencyInput(adjustAmountInput.value);
    if (!Number.isFinite(delta) || delta <= 0) {
        accountError.textContent = "Enter a positive adjustment amount to add or subtract.";
        return;
    }

    const currentVal = parseCurrencyInput(initialBalance.value);
    const baseDollars = Number.isFinite(currentVal) ? currentVal : 0;
    const currentCents = Math.round(baseDollars * 100);
    const deltaCents = Math.round(delta * 100);

    const updatedCents =
        adjustMode.value === "subtract"
            ? currentCents - deltaCents
            : currentCents + deltaCents;

    initialBalance.value = (updatedCents / 100).toFixed(2);
    adjustAmountInput.value = "";
});

accountForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    accountError.textContent = "";

    const rawName = accountName.value.trim();
    const rawType = accountType.value;
    const rawNum = accountNumberInput.value.trim();
    const balance = parseCurrencyInput(initialBalance.value);

    if (!rawName) {
        accountError.textContent = "Please enter an account name.";
        return;
    }

    if (!rawType) {
        accountError.textContent = "Please select an account type.";
        return;
    }

    if (String(initialBalance.value).trim() === "" || !Number.isFinite(balance)) {
        accountError.textContent = "Please enter a valid balance.";
        return;
    }

    const payload = {
        name: rawName,
        account_type: rawType,
        account_number: rawNum,
        initial_balance_text: String(balance),
    };

    try {
        if (editingAccountId !== null) {
            await updateAccount(editingAccountId, payload);
        } else {
            await createAccount(payload);
        }

        await refreshAccountsPage();
        editingAccountId = null;
        balanceAdjustRow.hidden = true;
        adjustAmountInput.value = "";
        formHeading.textContent = "Add an Account";
        accountSubmit.textContent = "Add Account";
        cancelEdit.hidden = true;
        accountForm.reset();
    } catch (error) {
        accountError.textContent = error.message || "Unable to save account.";
    }
});

cancelEdit.addEventListener("click", function () {
    accountForm.reset();
    editingAccountId = null;
    balanceAdjustRow.hidden = true;
    adjustAmountInput.value = "";
    formHeading.textContent = "Add an Account";
    accountSubmit.textContent = "Add Account";
    cancelEdit.hidden = true;
    accountError.textContent = "";
});

function editAccount(accountId) {
    const account = liveAccounts.find(
        (item) => Number(item.account_id) === Number(accountId)
    );
    if (!account) {
        return;
    }

    editingAccountId = Number(account.account_id);
    accountName.value = account.name;
    accountType.value = account.account_type;
    accountNumberInput.value = "";
    initialBalance.value = (Number(account.balance_cents) / 100).toFixed(2);

    balanceAdjustRow.hidden = false;
    adjustAmountInput.value = "";
    adjustMode.value = "add";

    formHeading.textContent = "Edit Account";
    accountSubmit.textContent = "Update Account";
    cancelEdit.hidden = false;
    accountError.textContent = "";
    accountForm.scrollIntoView({ behavior: "smooth" });
}

async function removeAccount(accountId) {
    if (!confirm("Are you sure you want to delete this account?")) {
        return;
    }

    try {
        await deleteAccount(accountId);
        await refreshAccountsPage();
    } catch (error) {
        accountError.textContent = error.message || "Unable to delete account.";
    }
}

refreshAccountsPage().catch((err) => {
    accountError.textContent = err.message || "Failed to load accounts.";
});