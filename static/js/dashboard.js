(async function initDashboard() {
  const res = await apiRequest("/profile");
  if (!res.success) {
    window.location.href = "/login";
    return;
  }
  const d = res.data;

  document.getElementById("fullName").textContent = d.full_name;
  document.getElementById("statBalance").textContent = formatCurrency(d.balance);
  document.getElementById("statAccount").textContent = d.account_number;
  document.getElementById("statTxnCount").textContent = d.total_transactions;

  const statusEl = document.getElementById("statStatus");
  statusEl.textContent = d.status;

  document.getElementById("dName").textContent = d.full_name;
  document.getElementById("dEmail").textContent = d.email;
  document.getElementById("dMobile").textContent = d.mobile;
  document.getElementById("dDob").textContent = d.dob;
  document.getElementById("dPan").textContent = d.pan_number;
  document.getElementById("dAadhaar").textContent = d.aadhaar_number;
  document.getElementById("dAddress").textContent = d.address;
  document.getElementById("dLastLogin").textContent = d.last_login || "First login";
  document.getElementById("dCreatedAt").textContent = d.created_at;
})();
