from collections import defaultdict

_histories: dict[str, list[dict]] = defaultdict(list)


def get_history(session_id: str) -> list[dict]:
    return _histories[session_id]


def is_first_message(session_id: str) -> bool:
    return len(_histories[session_id]) == 0


def add_exchange(session_id: str, user_text: str, assistant_text: str) -> None:
    _histories[session_id].append({"role": "user", "content": user_text})
    _histories[session_id].append({"role": "assistant", "content": assistant_text})