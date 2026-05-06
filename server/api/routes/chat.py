"""Chat API routes — REST and WebSocket endpoints for user interaction."""
import asyncio
import logging
from typing import Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel

from server.agent.agent import MainAgent
from server.agent.session_manager import get_session_manager
from server.api.websocket.progress import get_connection_manager

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/chat", tags=["chat"])

_agent = MainAgent()
_session_manager = get_session_manager()
_conn_manager = get_connection_manager()


class ChatMessage(BaseModel):
    user_id: str
    message: str


class ChatResponse(BaseModel):
    user_id: str
    response: str
    intent_type: Optional[str] = None
    requires_confirmation: Optional[bool] = False


@router.post("/message", response_model=ChatResponse)
async def send_message(req: ChatMessage):
    """Send a message and get a synchronous response (collects all streaming updates)."""
    response_parts = []
    intent_type = None
    requires_confirmation = False

    try:
        async for update in _agent.process_message(req.user_id, req.message):
            msg_type = update.get("type")
            data = update.get("data", {})

            if msg_type == "question":
                response_parts.append(data.get("message", ""))
                requires_confirmation = data.get("requires_confirmation", False)
                intent_type = "question"
                break
            elif msg_type == "result":
                # Format result as text
                value = data.get("value")
                unit = data.get("unit", "")
                skill = data.get("skill_name", "")
                status = data.get("status", "")
                msg = data.get("message", "")
                response_parts.append(
                    f"✅ {skill}: {value}{unit} [{status}] {msg}"
                    if value is not None
                    else f"✅ {skill}: {msg}"
                )
                intent_type = "result"
            elif msg_type == "error":
                response_parts.append(f"❌ 错误: {data.get('message', '')}")
                intent_type = "error"
                break
            elif msg_type == "done":
                response_parts.append(data.get("message", "执行完成"))
                break
    except Exception as e:
        logger.exception(f"[ChatRoute] Error processing message: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    return ChatResponse(
        user_id=req.user_id,
        response="\n".join(response_parts) or "处理完成",
        intent_type=intent_type,
        requires_confirmation=requires_confirmation,
    )


@router.websocket("/ws/{user_id}")
async def websocket_chat(ws: WebSocket, user_id: str):
    """Full-duplex WebSocket chat with streaming progress updates."""
    await _conn_manager.connect(ws, user_id)
    logger.info(f"[ChatRoute] WebSocket connected: {user_id}")

    try:
        # Send welcome message
        await ws.send_json({
            "type": "connected",
            "data": {
                "user_id": user_id,
                "message": f"欢迎使用 OptiAgent 光模块测试平台！请输入测试指令，例如「测Tx功率」或「做高低温测试」。",
            },
        })

        while True:
            # Receive message from client
            data = await ws.receive_json()
            message = data.get("message", "").strip()
            msg_type = data.get("type", "message")

            if not message:
                continue

            logger.info(f"[ChatRoute] User {user_id}: {message}")

            # Check for confirmation response
            session = _session_manager.get_session(user_id)
            has_pending = session and session.context.get("pending_intent")

            if has_pending and msg_type == "message":
                gen = _agent.confirm_and_execute(user_id, message)
            else:
                gen = _agent.process_message(user_id, message)

            # Stream all updates to the WebSocket client
            async for update in gen:
                await ws.send_json(update)
                # Small sleep to avoid overwhelming client
                await asyncio.sleep(0.05)

    except WebSocketDisconnect:
        logger.info(f"[ChatRoute] WebSocket disconnected: {user_id}")
    except Exception as e:
        logger.exception(f"[ChatRoute] WebSocket error for {user_id}: {e}")
        try:
            await ws.send_json({"type": "error", "data": {"message": str(e)}})
        except Exception:
            pass
    finally:
        _conn_manager.disconnect(ws, user_id)


@router.get("/sessions/{user_id}")
async def get_session(user_id: str):
    """Get current session info for a user."""
    session = _session_manager.get_session(user_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session.model_dump()


@router.delete("/sessions/{user_id}")
async def end_session(user_id: str):
    """End and delete a user's session."""
    from shared.models.test_session import SessionStatus
    _session_manager.close_session(user_id, SessionStatus.COMPLETED)
    return {"status": "session_closed", "user_id": user_id}
