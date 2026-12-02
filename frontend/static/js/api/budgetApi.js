const budgetData = {
    budgets: [
        {
            budget_id: 1,
            category_id: 2,
            category_name: "Food",
            limit_cents: 40000,
            period: "Monthly",
            spent_cents: 12500,
            remaining_cents: 27500
        },
        {
            budget_id: 2,
            category_id: 3,
            category_name: "Transportation",
            limit_cents: 20000,
            period:"Monthly",
            spent_cents: 8000,
            remaining_cents: 12000
        }
    ],

    //Temp categories for the dropdown
   categories: [
    { category_id: 2, name: "Food"},
    { category_id: 3, name: "Transportation"},
    { category_id: 4, name: "Entertainment"},
    { category_id: 5, name: "Shopping"},
    { category_id: 6, name: "Utilities"}
],

 // Temporary expenses with dates for monthly testing
expenses: [
    // December 2026
    { category_id: 2, amount_cents: 12500, posted_on: "2026-12-05" },
    { category_id: 3, amount_cents: 8000, posted_on: "2026-12-10" },

    // November 2026
    { category_id: 2, amount_cents: 22000, posted_on: "2026-11-08" },
    { category_id: 3, amount_cents: 6500, posted_on: "2026-11-15" }
]

    
};

//GET: retrieve all budgets
async function getBudgets(){
    return budgetData;
}

//POST: create a new budget 
async function createBudget(budget){
    const newBudget = {
        budget_id: Date.now(),
        category_id: Number(budget.category_id),
        category_name: budgetData.categories.find(
            category => category.category_id === Number(budget.category_id)
        ).name,
        limit_cents: Math.round(Number(budget.limit_text) * 100),
        period: budget.period,
        spent_cents: 0,
        remaining_cents: Math.round(Number(budget.limit_text) * 100)
    };

    budgetData.budgets.push(newBudget);

    return {budget: newBudget};
}

//PUT: update an existing budget 
async function updateBudget(budgetId, budget){
    const existingBudget = budgetData.budgets.find(
        item => item.budget_id === budgetId
    );

    if(!existingBudget) {
        throw new Error("Budget not found.");
    }

    const category = budgetData.categories.find(
        item => item.category_id === Number(budget.category_id)
     );

     existingBudget.category_id = Number(budget.category_id);
     existingBudget.category_name = category.name;
     if(!category) {
        throw new Error("Category not found.");
     }
     existingBudget.limit_cents = Math.round(Number(budget.limit_text) * 100);
     existingBudget.period = budget.period;
     existingBudget.remaining_cents = existingBudget.limit_cents - existingBudget.spent_cents;

     return {budget: existingBudget};
}

//Delete: remove a budget 
async function deleteBudget(budgetId){
    const budgetIndex = budgetData.budgets.findIndex(
        item => item.budget_id === budgetId
    );

    if(budgetIndex === -1) {
        throw new Error("budget not found.");
    }

    budgetData.budgets.splice(budgetIndex, 1);

    return true; 
}

//this file is a temporary mock API for testing purposes. 
// In a real application, these functions would make HTTP 
// requests to a backend server to perform CRUD operations on budgets.