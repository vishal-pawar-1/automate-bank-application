/* ---------------- Admin Login ---------------- */
const adminLoginForm = document.getElementById("adminLoginForm");
if (adminLoginForm) {
  adminLoginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    const username = document.getElementById("username").value.trim();
    const password = document.getElementById("password").value;
    const errorBox = document.getElementById("adminError");
    const btn = document.getElementById("adminLoginBtn");

    btn.disabled = true;
    const res = await apiRequest("/admin/login", "POST", { username, password });
    btn.disabled = false;

    if (res.success) {
      window.location.href = "/admin/dashboard";
    } else {
      errorBox.textContent = res.message || "Login failed.";
      errorBox.classList.remove("d-none");
    }
  });
}

async function adminLogout() {
  await apiRequest("/admin/logout", "POST");
  window.location.href = "/admin";
}

/* ---------------- Admin Dashboard ---------------- */
if (document.getElementById("usersBody")) {
  loadStats();
  loadUsers();

  document.querySelectorAll("#adminTabs button").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll("#adminTabs button").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const tab = btn.dataset.tab;
      document.getElementById("usersTab").classList.toggle("d-none", tab !== "users");
      document.getElementById("transactionsTab").classList.toggle("d-none", tab !== "transactions");
      if (tab === "transactions") loadAllTransactions();
    });
  });

  document.getElementById("searchBtn").addEventListener("click", () => {
    loadUsers(document.getElementById("searchInput").value.trim());
  });
  document.getElementById("searchInput").addEventListener("keyup", (e) => {
    if (e.key === "Enter") loadUsers(e.target.value.trim());
  });

  document.getElementById("txnFilterBtn").addEventListener("click", loadAllTransactions);
}

async function loadStats() {
  const res = await apiRequest("/admin/stats");
  if (!res.success) { window.location.href = "/admin"; return; }
  const d = res.data;
  document.getElementById("statCustomers").textContent = d.total_customers;
  document.getElementById("statTxns").textContent = d.total_transactions;
  document.getElementById("statBlocked").textContent = d.blocked_customers;
  document.getElementById("statBankBalance").textContent = formatCurrency(d.total_bank_balance);
  document.getElementById("statDeposits").textContent =
    `${d.total_deposits_count} txns / ${formatCurrency(d.total_deposits_amount)}`;
  document.getElementById("statWithdrawals").textContent =
    `${d.total_withdrawals_count} txns / ${formatCurrency(d.total_withdrawals_amount)}`;
  document.getElementById("statTransfers").textContent =
    `${d.total_transfers_count} txns / ${formatCurrency(d.total_transfers_amount)}`;
}

async function loadUsers(query = "") {
  const body = document.getElementById("usersBody");
  body.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-muted">Loading...</td></tr>`;

  const path = "/admin/users" + (query ? `?q=${encodeURIComponent(query)}` : "");
  const res = await apiRequest(path);
  if (!res.success) { window.location.href = "/admin"; return; }

  if (res.data.length === 0) {
    body.innerHTML = `<tr><td colspan="8" class="text-center py-4 text-muted">No users found.</td></tr>`;
    return;
  }

  body.innerHTML = res.data.map((u) => `
    <tr>
      <td>${u.id}</td>
      <td>${u.full_name}</td>
      <td>${u.email}</td>
      <td>${u.username}</td>
      <td class="account-number-chip" style="font-size:0.75rem;">${u.account_number}</td>
      <td>${formatCurrency(u.balance)}</td>
      <td><span class="badge ${u.status === "ACTIVE" ? "badge-status-active" : "badge-status-blocked"}">${u.status}</span></td>
      <td class="text-nowrap">
        ${u.status === "ACTIVE"
          ? `<button class="btn btn-sm btn-outline-warning" onclick="blockUser(${u.id})">Block</button>`
          : `<button class="btn btn-sm btn-outline-success" onclick="unblockUser(${u.id})">Unblock</button>`}
        <button class="btn btn-sm btn-outline-danger" onclick="deleteUser(${u.id})">Delete</button>
      </td>
    </tr>`).join("");
}

async function blockUser(id) {
  const res = await apiRequest(`/admin/user/${id}/block`, "PUT");
  showToast(res.message, res.success ? "success" : "danger");
  if (res.success) { loadUsers(); loadStats(); }
}

async function unblockUser(id) {
  const res = await apiRequest(`/admin/user/${id}/unblock`, "PUT");
  showToast(res.message, res.success ? "success" : "danger");
  if (res.success) { loadUsers(); loadStats(); }
}

async function deleteUser(id) {
  if (!confirm("Delete this user permanently? This cannot be undone.")) return;
  const res = await apiRequest(`/admin/user/${id}`, "DELETE");
  showToast(res.message, res.success ? "success" : "danger");
  if (res.success) { loadUsers(); loadStats(); }
}

async function loadAllTransactions() {
  const body = document.getElementById("allTxnBody");
  body.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">Loading...</td></tr>`;

  const type = document.getElementById("typeFilter").value;
  const from = document.getElementById("txnFrom").value;
  const to = document.getElementById("txnTo").value;
  const q = [];
  if (type) q.push(`type=${type}`);
  if (from) q.push(`from_date=${from}`);
  if (to) q.push(`to_date=${to}`);

  const res = await apiRequest("/admin/transactions" + (q.length ? "?" + q.join("&") : ""));
  if (!res.success) { window.location.href = "/admin"; return; }

  if (res.data.length === 0) {
    body.innerHTML = `<tr><td colspan="7" class="text-center py-4 text-muted">No transactions found.</td></tr>`;
    return;
  }

  body.innerHTML = res.data.map((t) => `
    <tr>
      <td>${new Date(t.created_at).toLocaleString("en-IN")}</td>
      <td><span class="badge bg-secondary">${t.transaction_type}</span></td>
      <td>${t.sender_account || "-"}</td>
      <td>${t.receiver_account || "-"}</td>
      <td>${formatCurrency(t.amount)}</td>
      <td>${formatCurrency(t.opening_balance)}</td>
      <td>${formatCurrency(t.closing_balance)}</td>
    </tr>`).join("");
}
