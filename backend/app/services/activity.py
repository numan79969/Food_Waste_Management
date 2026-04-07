from app.models.entities import AuditLog, Notification


def create_notification(db, user_id: int, title: str, message: str, channel: str = "App") -> Notification:
    note = Notification(user_id=user_id, title=title, message=message, channel=channel)
    db.add(note)
    db.flush()
    return note


def create_notifications(db, user_ids: list[int], title: str, message: str, channel: str = "App") -> None:
    for user_id in sorted(set(user_ids)):
        create_notification(db, user_id=user_id, title=title, message=message, channel=channel)


def log_action(
    db,
    actor_user_id: int,
    action: str,
    entity_name: str,
    entity_id: int | None = None,
    ip_address: str | None = None,
) -> AuditLog:
    audit = AuditLog(
        actor_user_id=actor_user_id,
        action=action,
        entity_name=entity_name,
        entity_id=entity_id,
        ip_address=ip_address,
    )
    db.add(audit)
    db.flush()
    return audit
