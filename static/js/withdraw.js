(async function loadBalance() {
  const res = await apiRequest("/dashboard-summary");
  if (!res.success) { window.location.href = "/login"; return; }
  document.getElementById("currentBalance").textContent = formatCurrency(res.data.balance);
})();

document.getElementById("withdrawForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const amount = document.getElementById("amount").value;
  const msg = document.getElementById("withdrawMsg");
  const btn = document.getElementById("withdrawBtn");

  btn.disabled = true;
  const res = await apiRequest("/withdraw", "POST", { amount });
  btn.disabled = false;

  msg.classList.remove("d-none", "alert-success", "alert-danger");
  msg.classList.add(res.success ? "alert-success" : "alert-danger");
  msg.textContent = res.message;

  if (res.success) {
    document.getElementById("currentBalance").textContent = formatCurrency(res.data.new_balance);
    document.getElementById("withdrawForm").reset();
    showToast(`Withdrew ${formatCurrency(amount)} successfully.`, "success");
  }
});
