"""
WebSocket server for real-time market data, signals, and alerts.
Uses Redis Pub/Sub as the messaging backbone.
"""
import asyncio
import json
from typing import Dict, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import JWTError

from app.core.logging import get_logger
from app.core.redis_client import get_redis
from app.core.security import decode_token

logger = get_logger(__name__)
ws_router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections per user."""

    def __init__(self):
        # user_id -> set of websocket connections
        self.active: Dict[str, Set[WebSocket]] = {}

    async def connect(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.active:
            self.active[user_id] = set()
        self.active[user_id].add(websocket)
        logger.info("WebSocket connected", user_id=user_id, total=len(self.active[user_id]))

    def disconnect(self, websocket: WebSocket, user_id: str):
        if user_id in self.active:
            self.active[user_id].discard(websocket)
            if not self.active[user_id]:
                del self.active[user_id]
        logger.info("WebSocket disconnected", user_id=user_id)

    async def send_to_user(self, user_id: str, message: dict):
        """Send a message to all connections of a user."""
        if user_id not in self.active:
            return
        dead = set()
        for ws in self.active[user_id]:
            try:
                await ws.send_json(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.active[user_id].discard(ws)

    async def broadcast(self, message: dict):
        """Broadcast to all connected users."""
        for user_id in list(self.active.keys()):
            await self.send_to_user(user_id, message)


manager = ConnectionManager()


@ws_router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: str = Query(...),
):
    """
    Main WebSocket endpoint for real-time updates.
    
    Sends:
    - New AI signals
    - Signal status changes
    - Risk alerts
    - Market price updates
    - Verification requests
    """
    # Authenticate
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4001, reason="Invalid token")
            return
    except JWTError:
        await websocket.close(code=4001, reason="Authentication failed")
        return

    await manager.connect(websocket, user_id)

    # Subscribe to Redis channels for this user
    redis = await get_redis()
    pubsub = redis.pubsub()
    channels = [
        f"signals:{user_id}",
        f"verifications:{user_id}",
        f"risk_alerts:{user_id}",
        f"notifications:{user_id}",
        "market:updates",  # Global market updates
    ]
    await pubsub.subscribe(*channels)

    # Send connection confirmation
    await websocket.send_json({
        "event": "connected",
        "user_id": user_id,
        "channels": channels,
        "message": "WebSocket connected. Real-time updates active.",
    })

    try:
        # Start Redis listener in background
        listener_task = asyncio.create_task(
            _redis_listener(pubsub, websocket, user_id)
        )

        # Keep connection alive and handle client messages
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                event = data.get("event")

                if event == "ping":
                    await websocket.send_json({"event": "pong"})
                elif event == "subscribe":
                    # Client wants to subscribe to a specific symbol's price stream
                    symbol = data.get("symbol")
                    if symbol:
                        await pubsub.subscribe(f"price:{symbol.upper()}")
                        await websocket.send_json({
                            "event": "subscribed",
                            "symbol": symbol.upper(),
                        })
                elif event == "unsubscribe":
                    symbol = data.get("symbol")
                    if symbol:
                        await pubsub.unsubscribe(f"price:{symbol.upper()}")

            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_json({"event": "heartbeat"})

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected", user_id=user_id)
    except Exception as e:
        logger.error("WebSocket error", user_id=user_id, error=str(e))
    finally:
        manager.disconnect(websocket, user_id)
        listener_task.cancel()
        await pubsub.unsubscribe()
        await pubsub.aclose()


async def _redis_listener(pubsub, websocket: WebSocket, user_id: str):
    """Listen to Redis Pub/Sub and forward messages to WebSocket."""
    async for message in pubsub.listen():
        if message["type"] == "message":
            try:
                data = json.loads(message["data"])
                await websocket.send_json(data)
            except Exception as e:
                logger.error("WebSocket relay error", user_id=user_id, error=str(e))
                break
