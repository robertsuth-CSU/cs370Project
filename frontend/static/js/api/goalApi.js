const goalData = {
    goals: [
        {
            goal_id: 1,
            name: "Emergency Fund",
            target_amount_cents: 500000,
            current_amount_cents: 150000,
            target_date: "2027-06-30",
            remaining_amount_cents: 350000,
            progress_percentage: 30
        },
        {
            goal_id: 2,
            name: "New Car",
            target_amount_cents: 2000000,
            current_amount_cents: 500000,
            target_date: "2028-01-01",
            remaining_amount_cents: 1500000,
            progress_percentage: 25
        }
    ]
};

//GET will retrieve all financial goals 
async function getGoals(){
    return goalData;
}

//POST will create a new financial goal 
async function createGoal(goal){
    const newGoal = {
        goal_id: Date.now(),
        name: goal.name,
        target_amount_cents: Math.round(
            Number(goal.target_amount_text) * 100
        ),
        current_amount_cents: 0,
        target_date: goal.target_date,
        remaining_amount_cents: Math.round(
            Number(goal.target_amount_text) * 100
        ),
        progress_percentage: 0
    };

    goalData.goals.push(newGoal);

    return { goal: newGoal};
}

//Will update an existing financial goal
async function updateGoal(goalId, goal){
    const existingGoal = goalData.goals.find(
        item => item.goal_id === goalId
    );

    if(!existingGoal) {
        throw new Error("Goal not found.");
    }

    existingGoal.name = goal.name;

    existingGoal.target_amount_cents = Math.round(
    Number(goal.target_amount_text) * 100
    );

    existingGoal.target_date = goal.target_date;

    existingGoal.remaining_amount_cents = Math.max(
        existingGoal.target_amount_cents - existingGoal.current_amount_cents,
        0
    );

    existingGoal.progress_percentage = 
    existingGoal.target_amount_cents > 0
    ? Math.min(
        (existingGoal.current_amount_cents / 
            existingGoal.target_amount_cents) * 100,
        100
    )
    : 0;

    return { goal: existingGoal};
}


async function deleteGoal(goalId){
}


