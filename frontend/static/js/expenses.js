// Sample data from our backend API contract

// Temporary sample data for the Transactions page
const transactionData = {
    month: "2026-11",

    accounts: [
        { account_id: 7, name: "Personal Checking" },
        { account_id: 8, name: "Savings" }
    ],

    categories: [
        { category_id: 1, name: "Salary" },
        { category_id: 2, name: "Food" },
        { category_id: 3, name: "Transportation" },
        { category_id: 4, name: "Housing" },
        { category_id: 5, name: "Other Income" }
    ],

    transactions: [
        {
            transaction_id: 1,
            transaction_type: "income",
            account_id: 7,
            category_id: 1,
            amount_cents: 250000,
            posted_on: "2026-11-01",
            description: "Monthly paycheck"
        },
        {
            transaction_id: 2,
            transaction_type: "expense",
            account_id: 7,
            category_id: 2,
            amount_cents: 4500,
            posted_on: "2026-11-05",
            description: "Groceries"
        },
        {
            transaction_id: 3,
            transaction_type: "expense",
            account_id: 7,
            category_id: 3,
            amount_cents: 2500,
            posted_on: "2026-11-12",
            description: "Gas"
        },
        {
            transaction_id: 4,
            transaction_type: "income",
            account_id: 7,
            category_id: 5,
            amount_cents: 7500,
            posted_on: "2026-11-15",
            description: "Freelance work"
        },
        {
            transaction_id: 5,
            transaction_type: "expense",
            account_id: 7,
            category_id: 4,
            amount_cents: 120000,
            posted_on: "2026-11-20",
            description: "Rent"
        }
    ]
};


// Get the HTML elements we need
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
const expenseBarAmount = document.getElementById("expense-bar-amount")

const transactionFilter = document.getElementById("transaction-filter");

// Add Transaction form elements
const showTransactionButton = document.getElementById("show-transaction-form");
const transactionFormSection = document.getElementById("transaction-form-section");
const cancelTransactionButton = document.getElementById("cancel-transaction");
const transactionForm = document.getElementById("expense-form");
const transactionSubmit = document.getElementById("transaction-submit");

let editingTransactionId = null;

const errorMessage = document.getElementById("error-message");
const transactionType = document.getElementById("transaction-type");

// Display account options
function loadAccounts(){
    transactionData.accounts.forEach(account => {
        const option = document.createElement("option");

        option.value = account.account_id;
        option.textContent = account.name;

        accountDropdown.appendChild(option);
    });

}

//Displays the category options
function loadCategories() {
    transactionData.categories.forEach(category => {
        const option = document.createElement("option");
        option.value = category.category_id;
        option.textContent = category.name;

        categoryDropdown.appendChild(option);
    });
}




function displaySummary(){
    const selectedMonth = monthSelector.value;
    const filteredTransactions = transactionData.transactions.filter(
        transaction => transaction.posted_on.startsWith(selectedMonth)
    );

    let incomeTotal = 0;
    let expenseTotal = 0;

    filteredTransactions.forEach(transaction => {
        if (transaction.transaction_type == "income") {
            incomeTotal += transaction.amount_cents;
        } else {
            expenseTotal += transaction.amount_cents;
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


function displayTransactions(){
    expenseList.innerHTML = "";

    const selectedMonth = monthSelector.value;
    const selectedFilter = transactionFilter.value;

    const filteredTransactions = transactionData.transactions
    .filter(transaction => 
        transaction.posted_on.startsWith(selectedMonth)
    )
    .filter(transaction => 
        selectedFilter == "all" ||
        transaction.transaction_type == selectedFilter
    )
    .sort((a, b) =>
    b.posted_on.localeCompare(a.posted_on));

if(filteredTransactions.length == 0){
    expenseList.textContent = "No transactions found for this month.";
    return;
}

filteredTransactions.forEach(transaction => {
    const account = transactionData.accounts.find(
        item => item.account_id == transaction.account_id
    );

    const category = transactionData.categories.find(
        item => item.category_id == transaction.category_id
    );

    const isIncome = transaction.transaction_type == "income";

    const transactionItem = document.createElement("div");
    transactionItem.className = `transaction-item ${isIncome ? "income-item" : "expense-item"}`;

    const icon = isIncome ? "trending-up" : "shopping-bag";
    const sign = isIncome ? "+" : "-";
    const amount = (transaction.amount_cents / 100).toFixed(2);

    
transactionItem.innerHTML = `
    <div class="transaction-icon">
        <i data-lucide="${icon}"></i>
    </div>

    <div class="transaction-details">
        <strong>${transaction.description || "No description"}</strong>
        <span>${category?.name ?? "Unknown category"} · ${account?.name ?? "Unknown account"}</span>
    </div>

    <div class="transaction-date">
        ${transaction.posted_on}
    </div>

    <strong class="transaction-amount">
        ${sign}$${amount}
    </strong>

    <div class="transaction-actions">
        <button type="button" class="edit-transaction"
            data-id="${transaction.transaction_id}">
            Edit
        </button>

        <button type="button" class="delete-transaction"
            data-id="${transaction.transaction_id}">
            Delete
            </button>
           </div>
        `;
        expenseList.appendChild(transactionItem);
    });
    lucide.createIcons();
}


// Refresh the page's displayed information
function updateTransactionsPage() {
    displaySummary();
    displayTransactions();
}

// Load sample information
loadAccounts();
loadCategories();
updateTransactionsPage();

// Update when the user changes the month or filter
monthSelector.addEventListener("change", updateTransactionsPage);
transactionFilter.addEventListener("change", displayTransactions);


showTransactionButton.addEventListener("click", function(){
    transactionFormSection.hidden = false; 

    transactionFormSection.scrollIntoView({
        behavior: "smooth",
        block: "start"
    });
});


//Hides the add transaction form
cancelTransactionButton.addEventListener("click", function(){
    transactionFormSection.hidden = true;
    transactionForm.reset();

    editingTransactionId = null;

    transactionSubmit.textContent = "Add Transaction";

    errorMessage.textContent = "";
});

transactionForm.addEventListener("submit", function(event){
    event.preventDefault();

    const type = transactionType.value;
    const accountId = Number(accountDropdown.value);
    const categoryId = Number(categoryDropdown.value);
    const amountText = document.getElementById("amount_text").value.trim();
    const postedOn = document.getElementById("posted_on").value;
    const description = document.getElementById("description").value.trim();

    if (!/^[0-9]{1,7}(?:\.[0-9]{1,2})?$/.test(amountText) ||
        Number(amountText) <= 0) {

        errorMessage.textContent = "Please enter a valid amount.";
        return;
    }

    // Convert dollars into cents
    const amountCents = Math.round(Number(amountText) * 100);

    // Create the new transaction
    const newTransaction = {
        transaction_id: Math.max(
            0,
            ...transactionData.transactions.map(item => item.transaction_id)
        ) + 1,

        transaction_type: type,
        account_id: accountId,
        category_id: categoryId,
        amount_cents: amountCents,
        posted_on: postedOn,
        description: description
    };

//saves it to the temp sample data
if(editingTransactionId !== null){

    const transactionIndex = transactionData.transactions.findIndex(
        item => item.transaction_id === editingTransactionId
    );

    transactionData.transactions[transactionIndex] = {
        ...newTransaction,
        transaction_id: editingTransactionId
    };

    editingTransactionId = null;
} else {
    transactionData.transactions.push(newTransaction);
}

monthSelector.value = postedOn.slice(0, 7);

updateTransactionsPage();

transactionForm.reset();
errorMessage.textContent = "";
});

expenseList.addEventListener("click", function(event){
    //Edit transaction
    const editButton = event.target.closest(".edit-transaction")

    if(editButton) {
        const transactionId = Number(editButton.dataset.id);

        const transaction = transactionData.transactions.find(
            item => item.transaction_id === transactionId
        );

        if(!transaction){
            return;
        }

        editingTransactionId = transactionId;
        transactionSubmit.textContent = "Save Changes";

        transactionType.value = transaction.transaction_type;
        accountDropdown.value = transaction.account_id;
        categoryDropdown.value = transaction.category_id;

        document.getElementById("amount_text").value =
        (transaction.amount_cents / 100).toFixed(2);
        
        document.getElementById("posted_on").value =
        transaction.posted_on;
        
        document.getElementById("description").value =
        transaction.description;
        
        transactionFormSection.hidden = false;

        transactionFormSection.scrollIntoView({
            behavior: "smooth",
            block: "start"
        });
        return;
    }
    //Deleting Transaction
    const deleteButton = event.target.closest(".delete-transaction");

    if(!deleteButton){
        return;
    }

    const confirmDelete = confirm(

        "Are you sure you want to delete this transaction?"
    );

    if(!confirmDelete){
        return;
    }
    
    const transactionId = Number(deleteButton.dataset.id);

    //removes
    transactionData.transactions = transactionData.transactions.filter(
        transaction => transaction.transaction_id !== transactionId
    );

    //Refresh
    updateTransactionsPage();
});

