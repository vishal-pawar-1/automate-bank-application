document.getElementById("registerForm").addEventListener("submit", async (e) => {
  e.preventDefault();

  const payload = {
    full_name: document.getElementById("full_name").value.trim(),
    email: document.getElementById("email").value.trim(),
    mobile: document.getElementById("mobile").value.trim(),
    dob: document.getElementById("dob").value,
    username: document.getElementById("username").value.trim(),
    password: document.getElementById("password").value,
    pan_number: document.getElementById("pan_number").value.trim().toUpperCase(),
    aadhaar_number: document.getElementById("aadhaar_number").value.trim(),
    address: document.getElementById("address").value.trim(),
  };

  const errorBox = document.getElementById("registerError");
  const successBox = document.getElementById("registerSuccess");
  const btn = document.getElementById("registerBtn");
  const spinner = document.getElementById("registerSpinner");

  errorBox.classList.add("d-none");
  successBox.classList.add("d-none");
  btn.disabled = true;
  spinner.classList.remove("d-none");

  const res = await apiRequest("/register", "POST", payload);

  btn.disabled = false;
  spinner.classList.add("d-none");

  if (res.success) {
    successBox.textContent = `Registration successful! Your account number is ${res.data.account_number}. Redirecting to login...`;
    successBox.classList.remove("d-none");
    setTimeout(() => (window.location.href = "/login"), 2500);
  } else {
    errorBox.textContent = res.message || "Registration failed.";
    errorBox.classList.remove("d-none");
  }
});
