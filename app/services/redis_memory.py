
import json
import redis

# Connect to Redis running in WSL Ubuntu
redis_client = redis.Redis(
    host="localhost",
    port=6379,
    decode_responses=True
)

SESSION_EXPIRY = 86400  # 24 hours


def save_booking_state(session_id: str, state: dict) -> None:
    key = f"booking:{session_id}"
    redis_client.setex(
        key,
        SESSION_EXPIRY,
        json.dumps(state, default=str)
    )


def get_booking_state(session_id: str) -> dict | None:
    key = f"booking:{session_id}"
    data = redis_client.get(key)

    if data is None:
        return None

    return json.loads(data)


def clear_booking_state(session_id: str) -> None:
    redis_client.delete(f"booking:{session_id}")


def save_chat_message(
    session_id: str,
    role: str,
    content: str
) -> None:
    key = f"chat:{session_id}"

    message = json.dumps({
        "role": role,
        "content": content
    })

    redis_client.rpush(key, message)
    redis_client.expire(key, SESSION_EXPIRY)


def get_chat_history(session_id: str) -> list[dict]:
    key = f"chat:{session_id}"
    messages = redis_client.lrange(key, 0, -1)

    return [json.loads(message) for message in messages]


def clear_chat_history(session_id: str) -> None:
    redis_client.delete(f"chat:{session_id}")
