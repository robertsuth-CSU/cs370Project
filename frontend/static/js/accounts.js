
// Temporary sample data from our backend API contract 
// (to be replaced with actual API calls)
const accountData = {
    accounts: [
        {
            account_id: 7,
            name: "Personal Checking",
            account_type: "Checking",
            balance_cents: 150000
        },
        {
            account_id: 8,
            name: "Emergency Savings",
            account_type: "Savings",
            balance_cents: 500000
        }
    ],

    total_balance_cents: 650000
};

// Temporary sample account activity
const recentActivityData = [
    {
        date: "Nov 30, 2026",
        description: "Direct Deposit",
        account_name: "Personal Checking",
        amount_cents: 200000
    },
    {
        date: "Nov 28, 2026",
        description: "Groceries",
        account_name: "Personal Checking",
        amount_cents: -6520
    },
    {
        date: "Nov 26, 2026",
        description: "Savings Deposit",
        account_name: "Emergency Savings",
        amount_cents: 25000
    }
];


const accountForm = document.getElementById("account-form");
const accountList = document.getElementById("account-list");
const totalBalance = document.getElementById("total-balance");
const accountError = document.getElementById("account-error");
const formHeading = document.getElementById("form-heading");
const accountSubmit = document.getElementById("account-submit");
const cancelEdit = document.getElementById("cancel-edit");

const accountName = document.getElementById("name");
const accountType = document.getElementById("account_type");
const initialBalance = document.getElementById("initial_balance_text");

let editingAccountId = null; // Track the account being edited

function displayAccounts() {

    //clears the current account list
    accountList.innerHTML = "";

    //Go through each account
    accountData.accounts.forEach(account => {

        let accountIcon = "wallet";
        
        if(account.account_type === "Savings") {
            accountIcon = "piggy-bank";
        } else if (account.account_type === "Credit") {
            accountIcon = "credit-card";
        }

        //create a section for the account
        const accountItem = document.createElement("div");

        accountItem.classList.add("account-item");

        //Displays account information
        accountItem.innerHTML = `
        <span class="account-icon${account.account_type.toLowerCase()}-icon">
        <i data-lucide="${accountIcon}"></i>
        </span>
        <h4>${account.name}</h4>
        <p>Account Type: ${account.account_type}</p>
        <p class="account-balance>
        $${(account.balance_cents / 100).toFixed(2)}
        </p>
        
        <button type="button" onclick="editAccount(${account.account_id})">
            Edit
        </button>

        <button type="button" onclick="removeAccount(${account.account_id})">
        Delete
        </button>
        `;

        //Add the account section to the account list
        accountList.appendChild(accountItem);
        lucide.createIcons();
    });

}

function displayTotalBalance() {

    //Add toogether the balances of all accounts
    const total = accountData.accounts.reduce((sum, account) => {
        return sum + account.balance_cents;
    }, 0);

    //converts cents into dollars and siaply the result
    totalBalance.textContent = `$${(total / 100).toFixed(2)}`;
}

//Listen for the account form submission 
accountForm.addEventListener("submit", function(event) {
    event.preventDefault();

    accountError.textContent = ""; //Clear any previous error messages

    const account = {
        name: accountName.value,
        account_type: accountType.value,
        initial_balance_text: initialBalance.value
    };

    if(account.name.trim() === "") {
        accountError.textContent = "Please enter an account name.";
        return;
    }

    //Check that an account type was selected
    if(account.account_type === "") {
        accountError.textContent = "Please select an account type.";
        return; 
    }

    //Check that the initial balance is a valid number
    const balance = Number(account.initial_balance_text);

    if(
        account.initial_balance_text.trim() === "" ||
        !Number.isFinite(balance) ||
        balance < 0 
    ) {
        accountError.textContent = "Please enter a valid starting balance.";
        return;
    }


    if(editingAccountId !== null) {

        //Find the account being edited 
        const existingAccount = accountData.accounts.find(account => {
            return account.account_id === editingAccountId;
        });

        //Update its information 
        existingAccount.name = account.name;
        existingAccount.account_type = account.account_type;
        existingAccount.balance_cents = Math.round(
            parseFloat(account.initial_balance_text) * 100
        );
    } else {

        //add a new account 
        addAccount(account);
    }

    //Refresh the account list and total balance 
    displayAccounts();
    displayTotalBalance();

    //Reset the form and editing state
    editingAccountId = null;

    //Restore the original form heading and button 
    formHeading.textContent = "Add an Account";
    accountSubmit.textContent = "Add Account";

    //Hide the cancel Edit button 
    cancelEdit.hidden = true; 

    //rest the form 
    accountForm.reset();


});

// Listen fot the cancel edit button click 
cancelEdit.addEventListener("click", function() {

    //reset the form 
    accountForm.reset();

    //Exit editing mode 
    editingAccountId = null;

    //Restore the original form heading and button
    formHeading.textContent = "add an account";
    accountSubmit.textContent = "add account";

    //Hide the cancel edit button 
    cancelEdit.hidden = true;

    //Will clear any previous error messages
    accountError.textContent = "";
});

//Adds a new account
function addAccount(account) {

    //creates a new account using the entered information 
    const newAccount = {
        account_id: Date.now(),
        name: account.name,
        account_type: account.account_type,
        balance_cents: Math.round(
            parseFloat(account.initial_balance_text) * 100
        )
    };

    ///Adds the new account to our temporary data
    accountData.accounts.push(newAccount);

    //refresh the account list and total balance 
    displayAccounts();
    displayTotalBalance();
}

//Edit an exisitng account 
function editAccount(accountId) {

    //find an account selected by the user 
    const account = accountData.accounts.find(account => {
        return account.account_id === accountId;
    });

    //if the account doesn't exist, stop 
    if(!account) {
        return;
    }

    //Store the ID of the account being edited 
    editingAccountId = accountId;

    //fill the form with the account's current infromation 
    accountName.value = account.name;
    accountType.value = account.account_type;
    initialBalance.value = (account.balance_cents / 100).toFixed(2);

    //Change the form heading and button text to indicate editing mode
    formHeading.textContent = "Edit Account";
    accountSubmit.textContent = "Update Account";
    
    cancelEdit.hidden = false; //Show the cancel button

    accountError.textContent = ""; //Clear any previous error messages
}

function removeAccount(accountId) {

    const confirmDelete = confirm("Are you sure you want to delete this account?");

    if(!confirmDelete) {
        return;
    }

    //Find the acount and remove it
    accountData.accounts = accountData.accounts.filter(account =>{
        return account.account_id !== accountId;
    });

    //Refreshes the account list and total balance
    displayAccounts();
    displayTotalBalance();
}

function displayRecentActivity(){
    
    const activityList = document.getElementById("recent-activity-list");

    //Clears the current activity list
    activityList.innerHTML = "";

    //Displays each activity
    recentActivityData.forEach(activity => {

        const activityItem = document.createElement("div");

        activityItem.classList.add("activity-item");
        const amount = activity.amount_cents/100;
        const formattedAmount =
        `${amount >= 0 ? "+" : "-"}$${Math.abs(amount).toFixed(2)}`;

        activityItem.innerHTML = `
        <p>${activity.date}</p>
        <p>${activity.description}</p>
        <p>${activity.account_name}</p>
        <p class="${activity.amount_cents >= 0 ? "positive-amount" : "negative-amount"}">
            ${formattedAmount}
            </p>

        `;
        activityList.appendChild(activityItem);
    });
}

displayAccounts();
displayTotalBalance();
displayRecentActivity();
