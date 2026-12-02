//connects HTML elements to javascript

const budgetForm = document.getElementById("budget-form");
const budgetList = document.getElementById("budget-list");
const budgetError = document.getElementById("budget-error");

const formHeading = document.getElementById("form-heading");
const budgetSubmit = document.getElementById("budget-submit");
const cancelEdit = document.getElementById("cancel-edit");

const categorySelect = document.getElementById("category_id");
const budgetLimit = document.getElementById("limit_text");
const budgetPeriod = document.getElementById("period");

const budgetMonth = document.getElementById("budget-month");
const monthlySpent = document.getElementById("monthly-spent");
const monthlySpentTotal = document.getElementById("monthly-spent-total");
const monthlyBudgetTotal = document.getElementById("monthly-budget-total");
const monthlyRemaining = document.getElementById("monthly-remaining");
const monthlyBudgetStatus = document.getElementById("monthly-budget-status");
const monthlySpendingChart = document.getElementById("monthly-spending-chart");

//keeps track of the which budget is being edited
let editingBudgetId = null; 

//This connects javascript to the elemnts we created in budgets.html

//This will display all existing budgets 
//This will go through each budget in budgetData
//convert cents into dollars and display category, period, budget limit
//the amount spent, and remianing budget 
//create a seperate card for each budget 
function displayBudgets() {
    budgetList.innerHTML = "";

    budgetData.budgets.forEach(budget => {

        // Get spending for the selected month
        const spentCents = getBudgetSpendingForMonth(budget);
        const remainingCents = budget.limit_cents - spentCents;

        const limit = (budget.limit_cents / 100).toFixed(2);
        const spent = (spentCents / 100).toFixed(2);
        const remaining = (remainingCents / 100).toFixed(2);

        const spendingPercentage = budget.limit_cents > 0
            ? (spentCents / budget.limit_cents) * 100
            : 0;

        let budgetStatus = "On Track";

        if (spendingPercentage >= 100) {
            budgetStatus = "Budget Reached";
        } else if (spendingPercentage >= 80) {
            budgetStatus = "Almost at Limit";
        }

        budgetList.innerHTML += `
            <div class="budget-card">

                <h3>${budget.category_name}</h3>

                <p>Period: ${budget.period}</p>

                <div class="budget-card-amounts">
                    <div>
                        <span>Spent</span>
                        <strong>$${spent}</strong>
                    </div>

                    <div>
                        <span>Budget Limit</span>
                        <strong>$${limit}</strong>
                    </div>

                    <div>
                        <span>Remaining</span>
                        <strong>$${remaining}</strong>
                    </div>
                </div>

                <p class="budget-usage">
                    ${spendingPercentage.toFixed(1)}% used
                </p>

                <p class="budget-status-label">
                    ${budgetStatus}
                </p>

                <button onclick="editBudget(${budget.budget_id})">
                    Edit
                </button>

                <button onclick="removeBudget(${budget.budget_id})">
                    Delete
                </button>

            </div>
        `;
    });
}


function getBudgetSpendingForMonth(budget) {

    const selectedMonth = budgetMonth.value;

    return budgetData.expenses
        .filter(expense =>
            expense.category_id === budget.category_id &&
            expense.posted_on.startsWith(selectedMonth)
        )
        .reduce((total, expense) => total + expense.amount_cents, 0);
}


function displayMonthlyOverview() {

    const selectedMonth = budgetMonth.value;

    // Only include monthly budgets in this overview
    const monthlyBudgets = budgetData.budgets.filter(
        budget => budget.period === "Monthly"
    );

    const totalBudget = monthlyBudgets.reduce(
        (total, budget) => total + budget.limit_cents, 0
    );

    const totalSpent = budgetData.expenses
        .filter(expense =>
            expense.posted_on.startsWith(selectedMonth) &&
            monthlyBudgets.some(
                budget => budget.category_id === expense.category_id
            )
        )
        .reduce((total, expense) => total + expense.amount_cents, 0);

    const remaining = totalBudget - totalSpent;

    const percentage = totalBudget > 0
        ? Math.min((totalSpent / totalBudget) * 100, 100)
        : 0;

    // Display the amounts
    monthlySpent.textContent =
        "$" + (totalSpent / 100).toFixed(2);

    monthlySpentTotal.textContent =
        "$" + (totalSpent / 100).toFixed(2);

    monthlyBudgetTotal.textContent =
        "$" + (totalBudget / 100).toFixed(2);

    monthlyRemaining.textContent =
        "$" + (remaining / 100).toFixed(2);

    // Update the circular chart
    monthlySpendingChart.style.background =
        `conic-gradient(#D9A62E ${percentage}%, #EDE7D8 ${percentage}% 100%)`;

    // Update the status message
    if (totalBudget === 0) {
        monthlyBudgetStatus.textContent =
            "Create a monthly budget to get started.";
    } else if (totalSpent > totalBudget) {
        monthlyBudgetStatus.textContent =
            "You've exceeded your monthly budget.";
    } else if (percentage >= 80) {
        monthlyBudgetStatus.textContent =
            "You're getting close to your monthly spending limit.";
    } else {
        monthlyBudgetStatus.textContent =
            "You're doing great! Keep managing your spending.";
    }
}



function editBudget(budgetId) {
    //find the selected budget 
    const budget = budgetData.budgets.find(
        item => item.budget_id === budgetId
    );

    if(!budget) {
        return;
    }

    //Fills the form with the existing budget information 
    categorySelect.value = budget.category_id;
    budgetLimit.value = (budget.limit_cents / 100).toFixed(2);
    budgetPeriod.value = budget.period;

    //Update the form for editing
    editingBudgetId = budgetId;
    formHeading.textContent = "Edit Budget";
    budgetSubmit.textContent = "Update Budget";
    cancelEdit.hidden = false;

    //Clear previous error
    budgetError.textContent = "";

    //scroll back to the form 
    budgetForm.scrollIntoView({ behavior: "smooth" });
}


function displayCategories() {
    budgetData.categories.forEach(category => {
        const option = document.createElement("option");

        option.value = category.category_id;
        option.textContent = category.name;

        categorySelect.appendChild(option);
    });
}

function removeBudget(budgetId) {
    //ask the user to confirm deletion 
    const confirmDelete = confirm(
        "Are you sure you want to delete this budget?"
    );

    if(!confirmDelete) {
        return;
    }

    //Delete the selected budget 
    deleteBudget(budgetId);

    //Refresh the budget list
    displayBudgets();
}

// Set the month selector to the current month
const today = new Date();

budgetMonth.value =
    `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, "0")}`;

// Display the page information
displayCategories();
displayBudgets();
displayMonthlyOverview();

// Refresh the page information when the month changes
budgetMonth.addEventListener("change", function() {
    displayBudgets();
    displayMonthlyOverview();
});



budgetForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    //collect infromation entered by the user on the form 
    const budget = {
        category_id: categorySelect.value,
        limit_text: budgetLimit.value,
        period: budgetPeriod.value
    };

    //Clears previous errors 
    budgetError.textContent = "";

    //more validations checks such as if the user has 
    // selected a category, period, and entered a valid budget limit
    if(budget.category_id === "") {
        budgetError.textContent = "Please select a spending category.";
        return;
    }

    if(budget.period === "") {
        budgetError.textContent = "Please select a budget period.";
        return;
    }

    //validates the budget Limit
    const limit = Number(budget.limit_text);

    if(
        budget.limit_text.trim() === "" ||
        !Number.isFinite(limit) ||
        limit <= 0
    ) {
        budgetError.textContent = "Please enter a valid budget limit.";
        return;
    }

    //create the budget
    try {
        if(editingBudgetId !== null) {
            await updateBudget(editingBudgetId, budget);
        } else {
            await createBudget(budget);
        }

        //Refreshs budget list
        displayBudgets();

        //Resets the form 
        budgetForm.reset();

        //Resets editing mode 
        editingBudgetId = null;
        formHeading.textContent = "Create a budget";
        budgetSubmit.textContent = "Create budget";
        cancelEdit.hidden = true;

    } catch (error) {
        budgetError.textContent = 
        error.message || "Something went wrong. Please try again.";
    }
    
});

cancelEdit.addEventListener("click", function() {
    budgetForm.reset();

    editingBudgetId = null;

    formHeading.textContent = "Create a Budget";
    budgetSubmit.textContent = "Create Budget";

    cancelEdit.hidden = true;

    budgetError.textContent = "";
});