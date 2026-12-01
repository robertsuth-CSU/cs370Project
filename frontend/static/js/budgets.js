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
        const limit = (budget.limit_cents / 100).toFixed(2);
        const spent = (budget.spent_cents / 100).toFixed(2);
        const remaining = (budget.remaining_cents / 100).toFixed(2);

        const spendingPercentage = budget.limit_cents > 0
            ? Math.min((budget.spent_cents / budget.limit_cents) * 100, 100)
            : 0;

        budgetList.innerHTML += `
        <div class="budget-card">
            <h3>${budget.category_name}</h3>
            
            <p>Period: ${budget.period}</p>
            <p>Budget Limit: $${limit}</p>
            <p>Amount Spent: $${spent}</p>
            <p>Remaining Budget: $${remaining}</p>
            <div class="progress-container">
                <div class="progress-bar" style="width: ${spendingPercentage}%"></div>
            </div>

            <p>${spendingPercentage.toFixed(1)}% of budget used</p>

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

displayCategories();
displayBudgets();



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