from sqlalchemy.orm import Session
from sqlalchemy import text
from app.api.schemas import FeedbackRequest

def save_feedback(db: Session, payload: FeedbackRequest) -> None:
    db.execute(
        text("""INSERT INTO df_ai_feedback (ai_query_id, user_id, rating, comment, corrected_sql)
                VALUES (:ai_query_id, :user_id, :rating, :comment, :corrected_sql)"""),
        {
            "ai_query_id": payload.ai_query_id,
            "user_id": payload.user_id,
            "rating": payload.rating,
            "comment": payload.comment,
            "corrected_sql": payload.corrected_sql,
        },
    )
    db.commit()
