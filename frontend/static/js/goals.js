//Will connect HTML elements to JavaScript

const goalForm = document.getElementById("goal-form");
const goalList = document.getElementById("goal-list");
const goalError = document.getElementById("goal-error");

const formHeading = document.getElementById("form-heading");
const goalSubmit = document.getElementById("goal-submit");
const cancelEdit = document.getElementById("cancel-edit");

const goalName = document.getElementById("name");
const targetAmount = document.getElementById("target_amount_text");
const targetDate = document.getElementById("target_date");


const totalGoals = document.getElementById("total-goals");
const completedGoals = document.getElementById("completed-goals");
const totalSaved = document.getElementById("total-saved");


// Keeps track of which goal is being edited
let editingGoalId = null;

 
function displayGoals() {
    goalList.innerHTML = "";

    // Calculate summary information
    const completed = goalData.goals.filter(
        goal => goal.target_amount_cents > 0 &&
        goal.current_amount_cents >= goal.target_amount_cents
    ).length;

    const savedTotal = goalData.goals.reduce(
        (total, goal) => total + goal.current_amount_cents,
        0
    );

    totalGoals.textContent = goalData.goals.length;
    completedGoals.textContent = completed;
    totalSaved.textContent = "$" + (savedTotal / 100).toLocaleString(
        "en-US",
        { minimumFractionDigits: 2, maximumFractionDigits: 2 }
    );

    // Display each goal
    goalData.goals.forEach(goal => {

        const target = (goal.target_amount_cents / 100).toFixed(2);
        const saved = (goal.current_amount_cents / 100).toFixed(2);
        const remaining = (goal.remaining_amount_cents / 100).toFixed(2);

        const progressPercentage = goal.target_amount_cents > 0
            ? Math.min(
                (goal.current_amount_cents / goal.target_amount_cents) * 100,
                100
            )
            : 0;

        const isCompleted = progressPercentage >= 100;

        // Choose an icon based on the goal name
        let goalIcon = "target";
        const name = goal.name.toLowerCase();

        if (name.includes("car")) {
            goalIcon = "car-front";
        } else if (name.includes("home") || name.includes("house")) {
            goalIcon = "house";
        } else if (name.includes("vacation") || name.includes("travel")) {
            goalIcon = "plane";
        }

        goalList.innerHTML += `
            <div class="goal-card">

                <div class="goal-card-icon">
                    <i data-lucide="${goalIcon}"></i>
                </div>

                <div class="goal-card-details">

                    <h3>${goal.name}</h3>

                    <p class="goal-description">
                        ${isCompleted ? "You've reached your goal!" : "Keep working toward your goal."}
                    </p>

                    <div class="goal-progress-container">
                        <div class="goal-progress-fill"
                             style="width: ${progressPercentage}%">
                        </div>
                    </div>

                    <div class="goal-amounts">
                        <span>$${saved} / $${target}</span>
                        <strong>${progressPercentage.toFixed(0)}%</strong>
                    </div>

                    <p class="goal-remaining">
                        $${remaining} remaining
                    </p>

                </div>

                <div class="goal-card-actions">

                    <p class="goal-deadline">
                        <i data-lucide="calendar-days"></i>
                        ${goal.target_date}
                    </p>

                    ${isCompleted
                        ? `<span class="goal-completed">Completed</span>`
                        : `
                            <div class="goal-buttons">
                                <button onclick="editGoal(${goal.goal_id})">
                                    Edit
                                </button>

                                <button onclick="removeGoal(${goal.goal_id})">
                                    Delete
                                </button>
                            </div>
                        `
                    }

                </div>

            </div>
        `;
    });

    // Render the Lucide icons inside the newly created cards
    lucide.createIcons();
}


function editGoal(goalId) {
    //Find the selected goal 
    const goal = goalData.goals.find(
        item => item.goal_id == goalId
    );

    if(!goal) {
        return;
    }

    //Fill in the form with the goal's current data
    goalName.value = goal.name;
    targetAmount.value = (goal.target_amount_cents / 100).toFixed(2);
    targetDate.value = goal.target_date;

    //Change the form heading and submit button text to indicate editing mode
    editingGoalId = goalId;
    formHeading.textContent = "Edit Goal";
    goalSubmit.textContent = "Update Goal";
    cancelEdit.hidden = false; 

    //Clear previous errors
    goalError.textContent = "";

    //Scroll back to the from
    goalForm.scrollIntoView({ behavior:  "smooth" });

}

function removeGoal(goalId) {
    //ask the user for confirmation before deleting the goal
    const confirmDelete = confirm(
        "Are you sure you want to delete this goal?"
    );

    if(!confirmDelete) {
        return;
    }

    //Find the selected goal 
    const goalIndex = goalData.goals.findIndex(
        goal => goal.goal_id === goalId
    );

    if(goalIndex === -1) {
        return;
    }

    //Remove the goal from the temporary data
    goalData.goals.splice(goalIndex, 1);

    //Refresh the goal list
    displayGoals();
}
displayGoals();

goalForm.addEventListener("submit", async function(event) {
    //Prevents the page from refreshing 
    event.preventDefault();

    //clears previous errors
    goalError.textContent = "";

    //Collects the infromation from the form 
    const goal = {
        name: goalName.value.trim(),
        target_amount_text: targetAmount.value.trim(),
        target_date: targetDate.value
    };

    //Validate the goal name 
    if(!goal.name) {
        goalError.textContent = "Please enter a goal name.";
        return;
    }

    //validate the target amount 
    const amount = Number(goal.target_amount_text);

    if(!Number.isFinite(amount) || amount <= 0) {
        goalError.textContent = "Please enter a valid target amount greater than zero.";
        return;
    }

    try {
        //check whether we are creating or editing a goal 
        if(editingGoalId === null){
            await createGoal(goal);
        } else {
            await updateGoal(editingGoalId, goal);
        }

        //Refresh the displayed goals 
        displayGoals();

        //clears the form 
        goalForm.reset();

        //Return the form to create node 
        editingGoalId = null;
        formHeading.textContent = "Create a Financial Goal";
        goalSubmit.textContent = "Create Goal";
        cancelEdit.hidden = true;
    } catch (error) {
        goalError.textContent = error.message;
    }
});

cancelEdit.addEventListener("click", function() {
    // Clear the form
    goalForm.reset();

    // Return to create mode
    editingGoalId = null;
    formHeading.textContent = "Create a Financial Goal";
    goalSubmit.textContent = "Create Goal";

    // Hide the Cancel Edit button
    cancelEdit.hidden = true;

    // Clear previous errors
    goalError.textContent = "";
});
