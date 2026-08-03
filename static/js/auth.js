const message = document.querySelector("#auth-message");

function showMessage(text, isError = false) {
    message.textContent = text;
    message.classList.toggle("error", isError);
}

async function sendRequest(url, payload) {
    const response = await fetch(url, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(payload),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "No fue posible completar la solicitud.");
    return data;
}

const loginForm = document.querySelector("#login-form");
if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        showMessage("Validando cuenta...");
        try {
            const data = await sendRequest("/api/login", {
                email: document.querySelector("#email").value.trim(),
                password: document.querySelector("#password").value,
            });
            window.location.href = data.redirect;
        } catch (error) {
            showMessage(error.message, true);
        }
    });
}

const registerForm = document.querySelector("#register-form");
if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        showMessage("Creando cuenta...");
        try {
            const data = await sendRequest("/api/register", {
                name: document.querySelector("#name").value.trim(),
                email: document.querySelector("#email").value.trim(),
                password: document.querySelector("#password").value,
                confirm_password: document.querySelector("#confirm-password").value,
            });
            window.location.href = data.redirect;
        } catch (error) {
            showMessage(error.message, true);
        }
    });
}
