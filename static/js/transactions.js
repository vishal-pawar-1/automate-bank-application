let myAccount = null;

async function loadTransactions(params = "") {
  const body = document.getElementById("txnBody");
  body.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">Loading...</td></tr>`;

  const res = await apiRequest("/transactions" + params);
  if (!res.success) {
    window.location.href = "/login";
    return;
  }

  if (res.data.length === 0) {
    body.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">No transactions found.</td></tr>`;
    return;
  }

  body.innerHTML = res.data.map((t) => {
    const isCredit = t.receiver_account === myAccount;
    const amountClass = isCredit ? "txn-amount-in" : "txn-amount-out";
    const sign = isCredit ? "+" : "-";
    return `
      <tr>
        <td>${new Date(t.created_at).toLocaleString("en-IN")}</td>
        <td><span class="badge bg-secondary">${t.transaction_type}</span></td>
        <td>${t.sender_account || "-"}</td>
        <td>${t.receiver_account || "-"}</td>
        <td class="${amountClass}">${sign}${formatCurrency(t.amount)}</td>
        <td>${formatCurrency(t.opening_balance)}</td>
        <td>${formatCurrency(t.closing_balance)}</td>
      </tr>`;
  }).join("");
}

(async function init() {
  const profile = await apiRequest("/profile");
  if (!profile.success) { window.location.href = "/login"; return; }
  myAccount = profile.data.account_number;
  await loadTransactions();
})();

document.getElementById("filterForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const from = document.getElementById("from_date").value;
  const to = document.getElementById("to_date").value;
  const q = [];
  if (from) q.push(`from_date=${from}`);
  if (to) q.push(`to_date=${to}`);
  loadTransactions(q.length ? "?" + q.join("&") : "");
});

document.getElementById("clearFilter").addEventListener("click", () => {
  document.getElementById("from_date").value = "";
  document.getElementById("to_date").value = "";
  loadTransactions();
});
