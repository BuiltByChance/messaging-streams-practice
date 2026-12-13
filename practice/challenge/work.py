def consume(db, event_id, cents, hook):
    with db:
        db.execute("UPDATE balance SET total=total+?", (cents,))
        hook("before_commit")
    hook("before_ack")
    return "applied"
