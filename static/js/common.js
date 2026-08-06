/**
 * common.js
 * Shared helpers used by every page: a fetch wrapper that always
 * sends/receives JSON + cookies, and a Bootstrap toast helper.
 */

const API_BASE = "/api";

async function apiRequest(path, method = "GET", body = null) {
  const options = {
    method,
    headers: { "Content-Type": "application/json" },
    credentials: "same-origin",
  };
  if (body !== null) options.body = JSON.stringify(body);

  let response, payload;
  try {
    response = await fetch(API_BASE + path, options);
    payload = await response.json();
  } catch (err) {
    return { success: false, message: "Network error. Please try again.", status: 0 };
  }
  payload.status = response.status;
  return payload;
}

function showToast(message, type = "success") {
  let container = document.getElementById("toast-container");
  if (!container) {
    container = document.createElement("div");
    container.id = "toast-container";
    document.body.appendChild(container);
  }
  const el = document.createElement("div");
  el.className = `toast align-items-center text-bg-${type === "success" ? "success" : "danger"} border-0 show mb-2`;
  el.setAttribute("role", "alert");
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${message}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4000);
}

function formatCurrency(value) {
  return "₹" + Number(value).toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

async function requireLogin() {
  const res = await apiRequest("/profile");
  if (!res.success) {
    window.location.href = "/login";
  }
  return res;
}

async function doLogout() {
  await apiRequest("/logout", "POST");
  window.location.href = "/login";
}
