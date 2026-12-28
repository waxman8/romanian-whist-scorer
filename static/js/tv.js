import { connectTable, esc, plural, signed } from "./api.js";

const $ = (selector) => document.querySelector(selector);

function waitingView() {
  return `
    <div class="tv-waiting">
      <h1>Romanian Whist</h1>
      <p>Waiting for the game to start on the laptop.</p>
      <p class="muted">Press the select button on the remote for full screen.</p>
    </div>`;
}

function bidSummary(state) {
  if (state.phase === "bidding") return `Bids so far: ${state.bid_total}`;
  const difference = state.bid_total - state.cards;
  return `${plural(state.bid_total, "trick")} bid, ${Math.abs(difference)} too ${difference > 0 ? "many" : "few"}`;
}

function playerRow(state, seat) {
  const player = state.players[seat];
  const classes = ["tv-row"];
  if (seat === state.turn) classes.push("current");
  if (state.phase === "finished" && player.rank === 1) classes.push("winner");
  const made = player.points === null ? "" : player.points > 0 ? "good" : "bad";
  return `
    <tr class="${classes.join(" ")}">
      <td class="tv-rank">${state.history.length ? player.rank : ""}</td>
      <td class="tv-name"><span>${esc(player.name)}</span>${seat === state.dealer ? `<em>Dealer</em>` : ""}</td>
      <td>${player.bid ?? (seat === state.turn ? "?" : "")}</td>
      <td class="${made}">${player.tricks ?? ""}</td>
      <td class="${made}">${player.points === null ? "" : signed(player.points)}</td>
      <td class="tv-made">${state.history.length ? `${player.bids_made}/${state.history.length}` : ""}</td>
      <td class="tv-score">${player.score}</td>
    </tr>`;
}

function gameView(state) {
  const seats = state.players.map((_, seat) => seat);
  // Seating order helps during play. The final table is a ranking.
  if (state.phase === "finished") seats.sort((a, b) => state.players[a].rank - state.players[b].rank);
  const sequence = state.sequence.map((cards, i) => {
    const place = i + 1 < state.deal ? "done" : i + 1 === state.deal ? "now" : "";
    return `<span class="${place}">${cards}</span>`;
  }).join("");
  return `
    <header class="tv-head">
      <h1>${esc(state.headline)}</h1>
      <div class="tv-deal">
        <strong>${plural(state.cards, "card")}${state.trumps ? "" : ", no trumps"}</strong>
        <div>Deal ${state.deal} of ${state.sequence.length} · ${bidSummary(state)}</div>
      </div>
    </header>
    <table class="tv-table">
      <thead><tr><th></th><th class="tv-name">Player</th><th>Bid</th><th>Took</th><th>Points</th><th>Bids made</th><th>Score</th></tr></thead>
      <tbody>${seats.map((seat) => playerRow(state, seat)).join("")}</tbody>
    </table>
    <footer class="tv-sequence" aria-label="Cards in each deal">${sequence}</footer>`;
}

$("#screen").innerHTML = waitingView();

connectTable({
  onState: (state) => { $("#screen").innerHTML = state ? gameView(state) : waitingView(); },
  onOpen: () => { $("#offline").hidden = true; },
  onClose: () => { $("#offline").hidden = false; },
});

// Browsers only allow full screen after a click, which the remote's select button provides.
document.addEventListener("click", () => {
  if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
});
