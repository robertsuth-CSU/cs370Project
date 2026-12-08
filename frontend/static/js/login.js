const loginForm = document.getElementById("login-form");
const loginError = document.getElementById("login-error");

const registerForm = document.getElementById("register-form");
const registerError = document.getElementById("register-error");

loginForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    loginError.textContent = "";

    const identifier = document.getElementById("login_identifier").value.trim();
    const password = document.getElementById("login_password").value;

    if (!identifier || !password) {
        loginError.textContent = "Enter your username/email and password.";
        return;
    }

    try {
        await loginUser({ identifier, password });
        window.location.href = "/accounts";
    } catch (error) {
        loginError.textContent = error.message || "Login failed.";
    }
});

registerForm.addEventListener("submit", async function (event) {
    event.preventDefault();
    registerError.textContent = "";

    const username = document.getElementById("reg_username").value.trim();
    const email = document.getElementById("reg_email").value.trim();
    const password = document.getElementById("reg_password").value;
    const confirmPassword = document.getElementById("reg_confirm").value;

    if (!username || !email || !password) {
        registerError.textContent = "Complete every account field.";
        return;
    }

    if (password !== confirmPassword) {
        registerError.textContent = "Passwords do not match.";
        return;
    }

    try {
        await registerUser({
            username,
            email,
            password,
            confirm_password: confirmPassword,
        });
        window.location.href = "/accounts";
    } catch (error) {
        registerError.textContent = error.message || "Could not create account.";
    }
});