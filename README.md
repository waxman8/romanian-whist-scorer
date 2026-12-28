# Romanian Whist Scorer

A local scoring app for the card game Romanian Whist, built with Python and FastAPI. The rules follow https://www.pagat.com/exact/romwhist.html.

It provides a scoring page which can be accessed on one device, for example a laptop or tablet on the table where the game is played and if you have one show the scoreboard on a separate TV / Tablet that everyone can see. 

## Run it

```bash
pip install -r requirements-dev.txt      # first time only
  WHIST_HOST=0.0.0.0 python -m app
```

The app runs on one computer. Every other device needs only a web browser and a connection to the same network.

| Page | On the computer that runs the app | On any other device |
|---|---|---|
| Scoring | http://127.0.0.1:8001 | `http://<computer-address>:8001` |
| Scoreboard | http://127.0.0.1:8001/tv | `http://<computer-address>:8001/tv` |

The app prints the full scoreboard address when it starts, for example `http://192.168.1.20:8001/tv`. Leave out `/tv` to get the scoring page.

Plain `python -m app` also works, but then only the computer that runs the app can open the pages. With `WHIST_HOST=0.0.0.0`, any device on your network can open them.

| Variable | Default | Purpose |
|---|---|---|
| `WHIST_HOST` | `127.0.0.1` | Set to `0.0.0.0` so that other devices can connect. |
| `WHIST_PORT` | `8001` | The port to serve on. |

Run the tests with `python -m pytest -q`.

### Scoreboard screen

- The scoreboard updates by itself after every entry. You can open it on several screens at once.
- Click, tap or press select on the page for full screen, if the browser supports it.
- Turn off the screensaver or automatic screen lock on that device while you play.
- If a device cannot connect, check that it is on the same network and that the computer's firewall allows incoming connections for Python.

## Playing

1. Enter 3 to 6 names in the order you sit, going clockwise. Choose the first dealer or have one drawn at random.
2. **Bidding:** the app asks each player in turn, starting to the left of the dealer. It blocks the bid that the dealer may not make.
3. **Tricks:** after the deal, enter the tricks each player took. The last player is filled in for you.
4. **Result:** check the points, then go to the next deal. This repeats until the last deal, when the winner is shown.

**Undo** steps back one entry at a time, as far as the start of the game.

Everything can be done by touch or mouse. With a keyboard, you can also use these keys:

| Key | Action |
|---|---|
| `0`–`8` | Enter a bid, or the tricks of the highlighted player |
| `Enter` | Save the scores, or go to the next deal |
| `U` | Undo |

## Pause and resume

There is no database. Each game is saved in the browser of the scoring device after every entry. To resume, open the start page and click **Resume**. You can close the browser or stop the app in between.

Use the same device, browser and address each time. A game started on one device cannot be resumed on another, and `127.0.0.1`, `localhost` and the network address each keep their own saved games. Clearing the browser's site data deletes the games.

## Rules implemented

- Each player counts for 8 cards in the pack, so 4 players use the 32 cards from 7 up to Ace.
- The deals are 1 card once per player, then 2 to 7, then 8 cards once per player, then 7 to 2, then 1 card once per player. That is 21, 24, 27 or 30 deals for 3, 4, 5 or 6 players.
- The next card is turned up for trumps. The 8-card deals have no trumps.
- The bids may not add up to the number of cards dealt to each player.
- An exact bid scores 5 points plus the tricks taken. Otherwise the player loses 1 point for each trick over or under the bid.

The variations on the rules page are not included. To add one, subclass `RuleSet` in `app/games/`, decorate it with `@register_rules` and import it in `app/games/__init__.py`. Games are created with the `standard` rules, so a choice on the start page would also be needed.

## Project layout

```
app/
  __main__.py        python -m app starts uvicorn
  main.py            FastAPI app factory, serves the pages
  config.py          settings and the scoreboard address
  api/               routes and request models
  core/errors.py     domain errors
  core/table.py      the latest state, sent to every connected screen
  games/game.py      the game: turns, bids, scores, undo by replay
  games/events.py    the events that make up a saved game
  games/rules.py     base class and registry for rule sets
  games/standard.py  the deals and scoring of the basic game
static/
  index.html, game.html, tv.html, css/styles.css
  js/setup.js, game.js, tv.js, storage.js, api.js
tests/               rules and API tests
```

The browser sends its saved game with every request and receives the updated one. The server checks it by replaying it, so a server restart never loses a game.
