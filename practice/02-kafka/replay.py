from uuid import uuid4
from kafka import KafkaConsumer, KafkaProducer, TopicPartition
from kafka.admin import KafkaAdminClient, NewTopic
from kafka.structs import OffsetAndMetadata

address = "127.0.0.1:9092"
topic = "orders-" + uuid4().hex[:10]
admin = KafkaAdminClient(bootstrap_servers=address)
try:
    admin.create_topics([NewTopic(name=topic, num_partitions=2, replication_factor=1)])
finally:
    admin.close()

producer = KafkaProducer(bootstrap_servers=address, acks="all")
events = [(b"A",b"created"), (b"D",b"created"), (b"A",b"paid")]
try:
    meta = [producer.send(topic, key=k, value=v).get(timeout=15) for k, v in events]
finally:
    producer.close()
print(topic, [(m.partition, m.offset) for m in meta])
assert meta[0].partition == meta[2].partition and meta[0].offset < meta[2].offset
assert len({m.partition for m in meta}) == 2
parts = [TopicPartition(topic, i) for i in range(2)]
group = "billing-" + topic

def reader(name):
    c = KafkaConsumer(bootstrap_servers=address, group_id=name,
                      enable_auto_commit=False, auto_offset_reset="earliest",
                      consumer_timeout_ms=5000)
    c.assign(parts)  # 练习固定分区分配，便于复现位点
    return c

c = reader(group)
try:
    rows = list(c)
    assert len(rows) == 3 and [m.value for m in rows if m.key == b"A"] == [b"created",b"paid"]
    # 模拟 A:paid 还没处理，只提交每个分区已连续完成的前缀
    progress = {}
    for row in rows:
        if row.key == b"A" and row.value == b"paid":
            continue
        tp = TopicPartition(topic, row.partition)
        progress[tp] = OffsetAndMetadata(row.offset + 1, "")
    c.commit(offsets=progress)
    print("committed", {p.partition:v.offset for p,v in progress.items()})
finally:
    c.close()

c = reader(group)
try:
    todo = [(m.key, m.value) for m in c]
    print("resume", todo)
    assert todo == [(b"A",b"paid")]
    c.commit()
finally:
    c.close()

c = reader("audit-" + topic)
try:
    audit = list(c)
    assert len(audit) == 3
    p = parts[meta[0].partition]
    c.seek(p, meta[0].offset)
    again = next(c)
    print("audit", len(audit), "seek", again.key, again.value)
    assert (again.key, again.value) == (b"A",b"created")
finally:
    c.close()
