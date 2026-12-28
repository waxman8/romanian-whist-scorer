"""REST and WebSocket endpoints.

The browser sends its saved game with every request and gets the updated one
back, so the server can restart at any time without losing a game.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import APIRouter, HTTPException, Request, WebSocket, WebSocketDisconnect, status

from app.api.schemas import CommandRequest, CreateGameRequest, OpenGameRequest, UndoModel
from app.config import tv_url
from app.core.errors import InvalidSave, InvalidValue, RuleConflict
from app.core.table import Table
from app.games import WhistGame

router = APIRouter()


@contextmanager
def _http_errors() -> Iterator[None]:
    try:
        yield
    except InvalidSave as error:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(error)) from error
    except RuleConflict as error:
        raise HTTPException(status.HTTP_409_CONFLICT, str(error)) from error
    except InvalidValue as error:
        raise HTTPException(422, str(error)) from error


async def _publish(request: Request, game: WhistGame) -> dict:
    table: Table = request.app.state.table
    state = game.snapshot()
    await table.publish(state)
    return {"save": game.to_save(), "state": state}


@router.get("/api/info")
def info() -> dict:
    return {"tv_url": tv_url()}


@router.post("/api/games", status_code=status.HTTP_201_CREATED)
async def create_game(request: Request, body: CreateGameRequest) -> dict:
    with _http_errors():
        game = WhistGame.create(body.players, body.first_dealer)
    return await _publish(request, game)


@router.post("/api/games/open")
async def open_game(request: Request, body: OpenGameRequest) -> dict:
    """Show a saved game on the table again, after a pause or a server restart."""
    with _http_errors():
        game = body.save.to_game()
    return await _publish(request, game)


@router.post("/api/games/commands")
async def run_command(request: Request, body: CommandRequest) -> dict:
    with _http_errors():
        game = body.save.to_game()
        if isinstance(body.command, UndoModel):
            game.undo()
        else:
            game.apply(body.command.to_event())
    return await _publish(request, game)


@router.websocket("/ws/table")
async def table_socket(websocket: WebSocket) -> None:
    table: Table = websocket.app.state.table
    try:
        await table.connect(websocket)
        while True:
            await websocket.receive_text()  # screens only listen; this notices when they leave
    except WebSocketDisconnect:
        pass
    finally:
        table.disconnect(websocket)
