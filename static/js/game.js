import { api, connectTable, esc, plural, signed, toast } from "./api.js";
import { loadGame, storeGame } from "./storage.js";

const $ = (selector) => document.querySelector(selector);
const gameId = location.pathname.split("/").filter(Boolean).pop();

let state = null;
let tricks = []; // tricks typed so far for this deal, in seating order, null when still open
let queue = Promise.resolve(); // keeps requests in the order they were made

// ===================================================================== actions
function send(path, extra = {}) {
  queue = queue.then(async () => {
    try {
      // Always continue from the stored game, so the saved copy is the only truth.
      const game = await api(path, { save: loadGame(gameId).save, ...extra });
      storeGame(game);
      show(game.state);
    } catch (error) {
      toast(error.message);
    }
  });
}

const command = (body) => send("/api/games/commands", { command: body });
const reopen = () => send("/api/games/open");

const bid = (value) => command({ type: "bid", value });
const nextDeal = () => command({ type: "next" });

function setTricks(seat, value) {
  tricks[seat] = value;
  render();
}

// Once one player is left, their tricks follow from the rest.
function completedTricks() {
  const open = tricks.filter((t) => t === null).length;
  const left = state.cards - tricks.reduce((sum, t) => sum + (t ?? 0), 0);
  return open === 1 && left >= 0 ? tricks.map((t) => t ?? left) : tricks;
}

const tricksReady = () => {
  const all = completedTricks();
  return all.every((t) => t !== null) && all.reduce((a, b) => a + b, 0) === state.cards;
};

const saveTricks = () => { if (tricksReady()) command({ type: "tricks", values: completedTricks() }); };

// ====================================================================== render
function show(next) {
  const newDeal = state?.deal !== next.deal || state?.phase !== next.phase;
  state = next;
  if (newDeal) tricks = next.players.map(() => null);
  render();
}

function render() {
  const focused = document.activeElement?.dataset?.key;
  const views = { bidding: biddingView, playing: tricksView, scored: resultView, finished: finishedView };
  $("#panel").innerHTML = dealHeader() + views[state.phase]();
  $("#sheet").innerHTML = sheetView();
  $("#undo").disabled = !state.can_undo;
  if (focused) document.querySelector(`[data-key="${focused}"]:not(:disabled)`)?.focus();
}

const name = (seat) => esc(state.players[seat].name);

function dealHeader() {
  return `
    <div class="deal-line">
      <span class="pill">Deal ${state.deal} of ${state.sequence.length}</span>
      <span class="pill">${plural(state.cards, "card")} each</span>
      <span class="pill">${name(state.dealer)} deals</span>
      <span class="pill">${state.trumps ? "Turn up a card for trumps" : "No trumps"}</span>
    </div>`;
}

const numbers = () => Array.from({ length: state.cards + 1 }, (_, n) => n);

function biddingView() {
  const intro = state.deal === 1 ? `<p class="muted">Use ${esc(state.deck)}.</p>` : "";
  const blocked = state.forbidden_bid;
  const buttons = numbers().map((n) => `
    <button class="num" data-bid="${n}" data-key="bid-${n}"${n === blocked ? " disabled" : ""}>${n}</button>`).join("");
  const rows = state.bid_order.map((seat) => {
    const player = state.players[seat];
    const current = seat === state.turn;
    return `<li class="${current ? "current" : ""}"><span>${name(seat)}${seat === state.dealer ? " (dealer)" : ""}</span>
      <strong>${player.bid ?? (current ? "?" : "")}</strong></li>`;
  }).join("");
  return `
    <h1>${name(state.turn)}, how many tricks?</h1>
    ${intro}
    <div class="numbers">${buttons}</div>
    <p class="muted">${blocked === null ? "Click a number or press it on the keyboard."
      : `The dealer may not bid ${blocked}, because the bids would add up to ${state.cards}.`}</p>
    <ul class="bids">${rows}</ul>
    <p class="muted">Bids so far: ${state.bid_total}</p>`;
}

function tricksView() {
  const all = completedTricks();
  const active = tricks.indexOf(null);
  const rows = state.players.map((player, seat) => `
    <div class="trick-row${seat === active ? " current" : ""}">
      <div><strong>${name(seat)}</strong><div class="muted">Bid ${player.bid}</div></div>
      <div class="numbers">${numbers().map((n) => `
        <button class="num small${n === player.bid ? " bid" : ""}" data-seat="${seat}" data-tricks="${n}"
          data-key="tricks-${seat}-${n}" aria-pressed="${all[seat] === n}"
          aria-label="${name(seat)} took ${n}">${n}</button>`).join("")}</div>
    </div>`).join("");
  const total = all.reduce((sum, t) => sum + (t ?? 0), 0);
  return `
    <h1>${esc(state.headline)}</h1>
    <p class="muted">Play the deal, then enter the tricks each player took. The outlined number is the bid.</p>
    ${rows}
    <div class="actions">
      <span class="${total > state.cards ? "bad" : "muted"}">${total} of ${plural(state.cards, "trick")} entered</span>
      <button class="btn btn-primary btn-lg" data-action="save-tricks" data-key="go"${tricksReady() ? "" : " disabled"}>Save scores <kbd>Enter</kbd></button>
    </div>`;
}

function resultsList() {
  return `<ul class="bids">${state.players.map((p) => `
    <li><span>${esc(p.name)} <span class="muted">bid ${p.bid}, took ${p.tricks}</span></span>
      <strong class="${p.points > 0 ? "good" : "bad"}">${signed(p.points)}</strong></li>`).join("")}</ul>`;
}

function resultView() {
  const following = state.players[(state.dealer + 1) % state.players.length].name;
  const cards = state.sequence[state.deal]; // deals count from 1, so this is the next one
  return `
    <h1>${esc(state.headline)}</h1>
    ${resultsList()}
    <p class="muted">Next, ${esc(following)} deals ${plural(cards, "card")} to each player.</p>
    <div class="actions">
      <button class="btn btn-primary btn-lg" data-action="next" data-key="go">Next deal <kbd>Enter</kbd></button>
    </div>`;
}

function finishedView() {
  return `
    <h1>${esc(state.headline)}</h1>
    ${resultsList()}
    <div class="actions">
      <a class="btn btn-primary btn-lg" href="/?again=${esc(state.id)}">Play again</a>
    </div>`;
}

function sheetView() {
  const head = state.players.map((p) => `<th scope="col" colspan="2">${esc(p.name)}</th>`).join("");
  const totals = state.players.map((p) => `<td colspan="2">${p.score}</td>`).join("");
  const rows = state.sequence.map((cards, i) => {
    const done = state.history[i];
    const cells = state.players.map((_, seat) => done
      ? `<td class="${done.points[seat] > 0 ? "good" : "bad"}">${done.bids[seat]}/${done.tricks[seat]}</td><td>${done.totals[seat]}</td>`
      : "<td></td><td></td>").join("");
    return `<tr class="${i + 1 === state.deal ? "current" : ""}"><th scope="row">${cards}</th>${cells}</tr>`;
  }).join("");
  return `
    <h2 class="section-title">Score sheet</h2>
    <p class="muted">Each deal shows bid/tricks taken and the running score.</p>
    <table class="sheet">
      <thead><tr><th scope="col">Cards</th>${head}</tr><tr class="totals"><th scope="row">Score</th>${totals}</tr></thead>
      <tbody>${rows}</tbody>
    </table>`;
}

// ====================================================================== input
$("#panel").addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button) return;
  const { bid: bidValue, tricks: taken, seat, action } = button.dataset;
  if (bidValue !== undefined) {
    // The second click of a double click would count as the next player's bid.
    if (event.detail <= 1) bid(Number(bidValue));
  } else if (taken !== undefined) {
    setTricks(Number(seat), Number(taken));
  } else if (action === "save-tricks") {
    saveTricks();
  } else if (action === "next" && event.detail <= 1) {
    nextDeal();
  }
});

$("#undo").addEventListener("click", () => command({ type: "undo" }));

document.addEventListener("keydown", (event) => {
  if (event.repeat && event.key === "Enter") event.preventDefault(); // a held key must not skip the result
  if (!state || event.repeat || event.metaKey || event.ctrlKey || event.altKey) return;
  if (/^[0-9]$/.test(event.key)) {
    const value = Number(event.key);
    if (state.phase === "bidding") bid(value);
    else if (state.phase === "playing" && value <= state.cards && tricks.includes(null)) {
      setTricks(tricks.indexOf(null), value);
    }
  } else if (event.key.toLowerCase() === "u" && state.can_undo) {
    command({ type: "undo" });
  } else if (event.key === "Enter" && !event.target.closest?.("a, #undo, [data-key=go]")) {
    // Number buttons keep focus after a click, so Enter must confirm instead of pressing them again.
    event.preventDefault();
    if (state.phase === "playing") saveTricks();
    else if (state.phase === "scored") nextDeal();
  }
});

// ====================================================================== start
function start() {
  if (!loadGame(gameId)) {
    $("#panel").innerHTML = `
      <h1>Game not found</h1>
      <p class="muted">Games are saved in the browser that started them. Open the scorer at the same address you used before.</p>
      <a class="btn btn-primary btn-lg" href="/">All games</a>`;
    $("#sheet").hidden = true;
    return;
  }
  reopen();

  let connectedBefore = false;
  connectTable({
    onOpen: () => {
      $("#conn").classList.add("live");
      $("#conn-text").textContent = "Live";
      // A restarted server knows nothing, so hand it the game again for the TV.
      if (connectedBefore) reopen();
      connectedBefore = true;
    },
    onClose: () => {
      $("#conn").classList.remove("live");
      $("#conn-text").textContent = "App not reachable";
    },
  });

  api("/api/info").then(({ tv_url: url }) => {
    $("#tv-info").textContent = url ? `TV: ${url}` : "TV display is off";
  }).catch(() => {});
}

start();
