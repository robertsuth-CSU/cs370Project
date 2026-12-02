const ACCOUNT_API_URL = "/api/accounts";

//Retrieves all the accounts from the backend
async function getAccounts() {
    const response = await fetch(ACCOUNT_API_URL);

    const data = await response.json();

    if(!response.ok) {
        throw new Error(
            data.error?.message || "Unable to load accounts."
        );
    }

    return data;
}

    //Create a new account
    async function createAccount(account){
        const response = await fetch(ACCOUNT_API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(account)
        });

        const data = await response.json();

        if(!response.ok) {
            throw new Error(
                data.error?.message || "Unable to create account."
            );
        }

        return data;
    }

    //update an existing account
    async function updateAccount(accountId, account) {
        const response = await fetch(
            `${ACCOUNT_API_URL}/${accountId}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify(account)

            }
        );

        const data = await response.json();

        if(!response.ok) {
            throw new Error(
                data.error?.message || "Unable to update account."
            );
        }

        return data;
    }

    //delete an existing account
    async function deleteAccount(accountId) {
        const response = await fetch(
            `${ACCOUNT_API_URL}/${accountId}`,
            {
                method: "DELETE"
            }
        );

        if(!response.ok) {
            throw new Error("Unable to delete account.");
        }
    }