from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.conversation_models import Conversation, Message
from app.db.models import utcnow
from app.db.session import get_db

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def get_owned(db: Session, conversation_id: str, user_id) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    # 404 aussi si la conversation appartient à un autre utilisateur
    if conv is None or conv.user_id != user_id:
        raise HTTPException(404, "Conversation introuvable")
    return conv


def load_messages(db: Session, conversation_id: str) -> list[Message]:
    query = (select(Message)
             .where(Message.conversation_id == conversation_id)
             .order_by(Message.created_at))
    return list(db.scalars(query))


def save_exchange(db: Session, user_id, conversation_id: str | None,
                  question: str, answer: str, language: str | None = None,
                  meta: dict | None = None) -> str:
    """Enregistre la question et la réponse ; crée la conversation au besoin."""
    if conversation_id is None:
        conv = Conversation(user_id=user_id, title=question.strip()[:60])
        db.add(conv)
        db.flush()
    else:
        conv = get_owned(db, conversation_id, user_id)

    db.add(Message(conversation_id=conv.id, sender_type="USER",
                   content=question, language=language, created_at=utcnow()))
    db.add(Message(conversation_id=conv.id, sender_type="AGENT",
                   content=answer, language=language, meta=meta, created_at=utcnow()))
    conv.updated_at = utcnow()
    db.commit()
    return conv.id


@router.get("")
def list_conversations(user=Depends(get_current_user), db: Session = Depends(get_db)):
    query = (select(Conversation)
             .where(Conversation.user_id == user.id)
             .order_by(Conversation.updated_at.desc()))
    return [{"id": c.id, "title": c.title, "updated_at": c.updated_at}
            for c in db.scalars(query)]


@router.get("/{conversation_id}")
def read_conversation(conversation_id: str, user=Depends(get_current_user),
                      db: Session = Depends(get_db)):
    conv = get_owned(db, conversation_id, user.id)
    return {"id": conv.id, "title": conv.title,
            "messages": [{"sender_type": m.sender_type, "content": m.content,
                          "places": (m.meta or {}).get("places", [])}
                         for m in load_messages(db, conv.id)]}
