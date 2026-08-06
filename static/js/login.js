document.getElementById("togglePwd").addEventListener("click", () => {
  const pwd = document.getElementById("password");
  const icon = document.querySelector("#togglePwd i");
  if (pwd.type === "password") {
    pwd.type = "text";
    icon.className = "bi bi-eye-slash";
  } else {
    pwd.type = "password";
    icon.className = "bi bi-eye";
  }
});

document.getElementById("loginForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const username = document.getElementById("username").value.trim();
  const password = document.getElementById("password").value;
  const errorBox = document.getElementById("loginError");
  const btn = document.getElementById("loginBtn");
  const spinner = document.getElementById("loginSpinner");

  errorBox.classList.add("d-none");
  btn.disabled = true;
  spinner.classList.remove("d-none");

  const res = await apiRequest("/login", "POST", { username, password });

  btn.disabled = false;
  spinner.classList.add("d-none");

  if (res.success) {
    window.location.href = "/dashboard";
  } else {
    errorBox.textContent = res.message || "Login failed.";
    errorBox.classList.remove("d-none");
  }
});
