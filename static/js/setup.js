import { api, esc, toast } from "./api.js";
import { deleteGame, listGames, loadGame, storeGame } from "./storage.js";

const $ = (selector) => document.querySelector(selector);
const SEATS = 6;
const MIN_PLAYERS = 3;

// "Play again" opens this page with the players of the finished game filled in.
const previous = loadGame(new URLSearchParams(location.search).get("again"));

$("#seats").innerHTML = Array.from({ length: SEATS }, (_, i) => `
  <li><input class="input" maxlength="20" aria-label="Player ${i + 1}"
    placeholder="${i < MIN_PLAYERS ? `Player ${i + 1}` : `Player ${i + 1} (optional)`}"
    value="${esc(previous?.save.players[i])}"></li>`).join("");
const inputs = [...document.querySelectorAll("#seats input")];

const names = () => inputs.map((input) => input.value.trim()).filter(Boolean);

function renderDealers() {
  const select = $("#first-dealer");
  const chosen = select.value;
  select.innerHTML = `<option value="">Draw at random</option>`
    + names().map((name, i) => `<option value="${i}">${esc(name)}</option>`).join("");
  select.value = chosen !== "" && Number(chosen) < names().length ? chosen : "";
  $("#start").disabled = names().length < MIN_PLAYERS;
}

function renderSaved() {
  const games = listGames();
  $("#saved-section").hidden = games.length === 0;
  $("#saved").innerHTML = games.map(({ save, summary, updated }) => {
    const leaders = summary.leaders.join(" and ");
    const status = summary.finished
      ? `Finished. Won by ${leaders} with ${summary.score} points`
      : `Deal ${summary.deal} of ${summary.deals}`;
    return `
      <li>
        <div>
          <strong>${esc(save.players.join(", "))}</strong>
          <div class="muted">${esc(status)} · ${esc(new Date(updated).toLocaleString())}</div>
        </div>
        <a class="btn${summary.finished ? "" : " btn-primary"}" href="/game/${esc(save.id)}">${summary.finished ? "View" : "Resume"}</a>
        <button class="btn" data-delete="${esc(save.id)}">Delete</button>
      </li>`;
  }).join("");
}

$("#seats").addEventListener("input", renderDealers);

// Enter moves to the next seat, and starts the game from an empty seat or the last one.
$("#seats").addEventListener("keydown", (event) => {
  if (event.key !== "Enter" || event.isComposing) return;
  const seat = inputs.indexOf(event.target);
  if (event.target.value.trim() && seat < SEATS - 1) {
    event.preventDefault();
    inputs[seat + 1].focus();
  }
});

$("#saved").addEventListener("click", (event) => {
  const id = event.target.dataset.delete;
  if (id && confirm("Delete this game? It cannot be brought back.")) {
    deleteGame(id);
    renderSaved();
  }
});

$("#setup-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const dealer = $("#first-dealer").value;
  $("#start").disabled = true;
  try {
    const game = await api("/api/games", { players: names(), first_dealer: dealer === "" ? null : Number(dealer) });
    storeGame(game);
    location.href = `/game/${game.save.id}`;
  } catch (error) {
    toast(error.message);
    $("#start").disabled = false;
  }
});

renderSaved();
renderDealers();
inputs[0].focus();

api("/api/info").then(({ tv_url: url }) => {
  $("#tv-info").innerHTML = url
    ? `<h2 class="section-title">TV display</h2><p>Open <strong>${esc(url)}</strong> in the browser on your Firestick.</p>`
    : `<h2 class="section-title">TV display is off</h2>
       <p>Start the app with <code>WHIST_HOST=0.0.0.0 python -m app</code> to let the Firestick connect.</p>`;
}).catch((error) => toast(error.message));
