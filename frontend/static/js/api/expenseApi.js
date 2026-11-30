const API_BASE_URL = "/api/expenses";

//Retrieves expenses from the backend 
async function getExpenses(month) {
    const response = await fetch(
        `${API_BASE_URL}?month=${month}`
    );

    const data = await response.json();

    if(!response.ok){
        throw new Error(data.error?.message || "Unable to load expenses.");
    }

    return data;
}
    //Send a new expense to the backend
    async function saveExpense(expense) {
        const response = await fetch(API_BASE_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(expense)
        });
        
        const data = await response.json();

        if(!response.ok) {
            throw new Error(data.error?.message || "unable to save expense.");
        }
        return data;
    }