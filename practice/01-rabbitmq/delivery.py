import json
import sqlite3
import time
from uuid import uuid4
import pika

conn = pika.BlockingConnection(pika.ConnectionParameters(host="127.0.0.1"))
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE received(id TEXT PRIMARY KEY)")
db.execute("CREATE TABLE sales(cents INTEGER NOT NULL)")
db.execute("INSERT INTO sales VALUES (0)")
db.commit()

def apply(event):
    with db:
        inserted = db.execute("INSERT INTO received VALUES (?) ON CONFLICT DO NOTHING",
                              (event["id"],)).rowcount
        if inserted:
            db.execute("UPDATE sales SET cents=cents+?", (event["cents"],))
    return inserted

def get_one(ch, queue):
    end = time.monotonic() + 5
    while time.monotonic() < end:
        result = ch.basic_get(queue=queue, auto_ack=False)
        if result[0] is not None:
            return result
        conn.sleep(.05)
    raise TimeoutError("delivery")

queue = "paid." + uuid4().hex
try:
    ch = conn.channel()
    ch.queue_declare(queue=queue, durable=True)
    ch.confirm_delivery()
    event = {"id":"order-17:paid:1", "cents":2300}
    ch.basic_publish(exchange="", routing_key=queue, mandatory=True,
                     properties=pika.BasicProperties(delivery_mode=2, message_id=event["id"]),
                     body=json.dumps(event).encode())

    first, _, body = get_one(ch, queue)
    assert first is not None and not first.redelivered
    changed = apply(json.loads(body))
    print("first applied", changed)
    # 在业务事务已提交、ACK 送达之前关闭通道
    ch.close()
    ch = conn.channel()
    again, _, body = get_one(ch, queue)
    assert again and again.redelivered
    changed = apply(json.loads(body))
    ch.basic_ack(delivery_tag=again.delivery_tag)
    cents = db.execute("SELECT cents FROM sales").fetchone()[0]
    empty = ch.basic_get(queue=queue, auto_ack=False)[0] is None
    print("redelivered", again.redelivered, "applied", changed, "total", cents, "empty", empty)
    assert changed == 0 and cents == 2300 and empty
    ch.queue_delete(queue=queue, if_empty=True)
finally:
    db.close()
    conn.close()
