// Small shared helpers for every page.

export async function api(path, body) {
  let response;
  try {
    response = await fetch(path, body === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  } catch {
    throw new Error("The scorer app is not running. Start it again and retry. Your game is saved.");
  }
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = data?.detail;
    throw new Error(Array.isArray(detail) ? detail.map((d) => d.msg).join(", ") : detail ?? response.statusText);
  }
  return data;
}

export function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  })[c]);
}

export const signed = (points) => (points > 0 ? `+${points}` : String(points));

export const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

let toastTimer;
export function toast(message) {
  const box = document.querySelector("#toast");
  box.textContent = message;
  box.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => box.classList.remove("show"), 5000);
}

// Keeps a live connection open and reconnects by itself after a pause.
export function connectTable({ onState = () => {}, onOpen = () => {}, onClose = () => {} }, attempt = 0) {
  const protocol = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${protocol}://${location.host}/ws/table`);
  let failures = attempt;
  socket.onopen = () => { failures = 0; onOpen(); };
  socket.onmessage = (event) => onState(JSON.parse(event.data).state);
  socket.onclose = () => {
    onClose();
    setTimeout(
      () => connectTable({ onState, onOpen, onClose }, failures + 1),
      Math.min(5000, 400 * 2 ** failures),
    );
  };
}
