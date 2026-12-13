def consume(db, event_id, cents, hook):
    with db:
        added = db.execute(
            "INSERT INTO received(id) VALUES(?) ON CONFLICT(id) DO NOTHING",
            (event_id,),
        ).rowcount == 1
        if added:
            db.execute("UPDATE balance SET total=total+?", (cents,))
            hook("before_commit")
    hook("before_ack")
    return "applied" if added else "duplicate"
