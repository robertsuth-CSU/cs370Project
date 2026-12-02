// Sample data from our backend API contract
const expenseData = {
    month: "2026-11",

    accounts: [
        { account_id: 7, name: "Personal"}
    ],

    categories: [
        { category_id: 2, name: "Food"},
        { category_id: 3, name: "Transport"}
    ],

    expenses: [
        {
            expense_id: 1,
            account_id: 7,
            category_id: 2,
            amount_cents: 1250,
            posted_on: "2026-11-27",
            description: "Lunch"
        }
    ],

    total_cents: 1250
};

// Get the HTML elements we need
const accountDropdown = document.getElementById("account_id");
const categoryDropdown = document.getElementById("category_id");
const expenseList = document.getElementById("expense-list");
const monthlyTotal = document.getElementById("monthly-total");
const expenseForm = document.getElementById("expense-form");
const errorMessage = document.getElementById("error-message");
const monthSelector = document.getElementById("expense-month");

// Display account options
function loadAccounts(){
    expenseData.accounts.forEach(account => {
        const option = document.createElement("option");

        option.value = account.account_id;
        option.textContent = account.name;

        accountDropdown.appendChild(option);
    });

}

//Displays the category options
function loadCategories() {
    expenseData.categories.forEach(category => {
        const option = document.createElement("option");

        option.value = category.category_id;
        option.textContent = category.name;

        categoryDropdown.appendChild(option);
    });
}

//Display saved expenses
function displayExpenses() {
    expenseList.innerHTML = "";

    //Will get the month selected by the user
    const selectedMonth = monthSelector.value;

    //Will only keep expenses that belong to the selected month 
    const filteredExpenses = expenseData.expenses.filter(expense =>
        expense.posted_on.startsWith(selectedMonth)
    )
    .sort((a, b) =>
        b.posted_on.localeCompare(a.posted_on)
    );

    let monthlyTotalCents = 0;

    filteredExpenses.forEach(expense => {
        const account = expenseData.accounts.find(
            item => item.account_id == expense.account_id
        );

        const category = expenseData.categories.find(
            item => item.category_id == expense.category_id
        );

        const expenseItem = document.createElement("div");

        const amount = (expense.amount_cents / 100).toFixed(2); //divides by 100 because when we send
        //it to the backend example: 1250 cents, dividing by 100 gives us 12.50 

        expenseItem.textContent = 
        `${expense.posted_on} | ${category?.name ?? "Unknown category"} | ` +
        `${expense.description || "No description"} | $${amount} |` +
        `${account?.name ?? "Unknown account"}`;

        expenseList.appendChild(expenseItem);

        //Add the amount of the expense to the monthly total
        monthlyTotalCents += expense.amount_cents;
    });

    monthlyTotal.textContent = 
    `$${(monthlyTotalCents / 100).toFixed(2)}`;
}

//Handles the Add expense form 
expenseForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    //collect the values entered by the user
    const accountId = Number(accountDropdown.value);
    const categoryId = Number(categoryDropdown.value);
    const amountText = document.getElementById("amount_text").value.trim();
    const postedOn = document.getElementById("posted_on").value;
    const description = document.getElementById("description").value.trim();

    //Validate the amount entered by the user
    if (!/^[0-9]{1,7}(?:\.[0-9]{1,2})?$/.test(amountText) ||
    Number(amountText) <= 0) {
        errorMessage.textContent = "Please enter a valid expense amount.";

        return;
    }
    
    //Will create the new expense
    const newExpense = {
        account_id: accountId,
        category_id: categoryId,
        amount_text: amountText,
        posted_on: postedOn,
        description: description
    };

    try{
        //This will temporaryily simulate saving until the backend is ready
        const amountCents = Math.round(Number(amountText) * 100);

        const temporaryExpense = {
            expense_id: Math.max(0, ...expenseData.expenses.map(e => e.expense_id)) + 1,
            account_id: accountId,
            category_id: categoryId,
            amount_cents: amountCents,
            posted_on: postedOn,
            description: description
        };

        expenseData.expenses.push(temporaryExpense);
        expenseData.total_cents += amountCents;

        displayExpenses();

        expenseForm.reset();
        errorMessage.textContent = "";
    } catch (error) {
        errorMessage.textContent = error.message;
    }
    
});


//Will load the sample information when the page opens
loadAccounts(); //will add accounts to the account dropdown 
loadCategories(); //Adds categoies to the category dropdown 
displayExpenses(); //displays saved expenses 
monthSelector.addEventListener("change", displayExpenses); //Will update the expenses displayed when the user selects a different month