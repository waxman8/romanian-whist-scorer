// Games live in this browser's local storage, one entry per game.

const PREFIX = "whist.game.";

export function loadGame(id) {
  try {
    return JSON.parse(localStorage.getItem(PREFIX + id));
  } catch {
    return null;
  }
}

export function storeGame({ save, state }) {
  const leaders = state.players.filter((p) => p.rank === 1);
  const entry = {
    save,
    updated: Date.now(),
    summary: {
      finished: state.phase === "finished",
      deal: state.deal,
      deals: state.sequence.length,
      leaders: leaders.map((p) => p.name),
      score: leaders[0].score,
    },
  };
  localStorage.setItem(PREFIX + save.id, JSON.stringify(entry));
}

export function deleteGame(id) {
  localStorage.removeItem(PREFIX + id);
}

export function listGames() {
  return Object.keys(localStorage)
    .filter((key) => key.startsWith(PREFIX))
    .map((key) => loadGame(key.slice(PREFIX.length)))
    .filter(Boolean)
    .sort((a, b) => b.updated - a.updated);
}
