(async function loadBalance() {
  const res = await apiRequest("/dashboard-summary");
  if (!res.success) { window.location.href = "/login"; return; }
  document.getElementById("currentBalance").textContent = formatCurrency(res.data.balance);
})();

document.getElementById("depositForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const amount = document.getElementById("amount").value;
  const msg = document.getElementById("depositMsg");
  const btn = document.getElementById("depositBtn");

  btn.disabled = true;
  const res = await apiRequest("/deposit", "POST", { amount });
  btn.disabled = false;

  msg.classList.remove("d-none", "alert-success", "alert-danger");
  msg.classList.add(res.success ? "alert-success" : "alert-danger");
  msg.textContent = res.message;

  if (res.success) {
    document.getElementById("currentBalance").textContent = formatCurrency(res.data.new_balance);
    document.getElementById("depositForm").reset();
    showToast(`Deposited ${formatCurrency(amount)} successfully.`, "success");
  }
});
