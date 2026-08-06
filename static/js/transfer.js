(async function loadBalance() {
  const res = await apiRequest("/dashboard-summary");
  if (!res.success) { window.location.href = "/login"; return; }
  document.getElementById("currentBalance").textContent = formatCurrency(res.data.balance);
})();

document.getElementById("transferForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const receiver_account = document.getElementById("receiver_account").value.trim();
  const amount = document.getElementById("amount").value;
  const msg = document.getElementById("transferMsg");
  const btn = document.getElementById("transferBtn");

  btn.disabled = true;
  const res = await apiRequest("/transfer", "POST", { receiver_account, amount });
  btn.disabled = false;

  msg.classList.remove("d-none", "alert-success", "alert-danger");
  msg.classList.add(res.success ? "alert-success" : "alert-danger");
  msg.textContent = res.message;

  if (res.success) {
    document.getElementById("currentBalance").textContent = formatCurrency(res.data.new_balance);
    document.getElementById("transferForm").reset();
    showToast(`Transferred ${formatCurrency(amount)} to ${receiver_account}.`, "success");
  }
});
