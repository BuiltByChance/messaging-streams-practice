# 02　Kafka 按订单键分区，提交到哪里就从哪里接着读

[← 上一章](../01-rabbitmq/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-activemq/README.md)

**验收目标**　能写生产者与消费者，解释分区内顺序，按每个分区分别提交已完成记录的下一位。

**实测**　Kafka 4.4.0 单节点 KRaft、Java 21、kafka-python 3.0.13。验证两个实际分区、同组续读、另一组回放和 seek

<details>
<summary>本章文件 · 3 份</summary>

- [replay.py](replay.py)
- [requirements.txt](requirements.txt)
- [server.properties](server.properties)

</details>

<a id="learn-d0502"></a><a id="learn-d0504"></a>

**先读懂这一步**　[事件流](../../learn/event-stream.md)　·　[Apache Kafka](../../learn/kafka.md)

<details>
<summary>先修回顾与原始资料 · 事件流 / Apache Kafka</summary>

**事件流（Event Streaming）**　事件记录已经发生的事实。以 Kafka 为例，事件按主题分区追加保存，读者可以各自维护读取位置，并在保留范围内重读。

[kafka.apache.org · 1](https://kafka.apache.org/intro/)　·　[kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)　·　[独立练习](#try-d0502)

**Apache Kafka**　Kafka 将主题划成多个分区，分区内记录有顺序和偏移量。普通消费者组把分区分配给组内成员，各组可以单独提交读取进度。

[kafka.apache.org · 1](https://kafka.apache.org/intro/)　·　[kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)　·　[独立练习](#try-d0504)

</details>

订单 A、D 各创建一次，随后 A 付款。计费系统处理到一半中断，审计系统晚一点才上线。希望计费系统接着处理，也希望审计系统能从头读。这里使用可保留的分区日志，让两组读者各自记录位置。已读事件仍受主题的保留或压缩策略限制。

## 启动一个空的本地集群

安装 Java 21，下载并核验 [Kafka 二进制发行包](https://kafka.apache.org/quickstart/)，设置 KAFKA_HOME 为解压根目录。用普通用户在本章**全新副本**目录运行。配置使用回环地址和单副本，broker 与 controller 合并运行。只格式化本次新建的空数据目录一次，已有数据目录直接用原配置启动，不能重新格式化。

**[server.properties](server.properties)**

```properties
process.roles=broker,controller
node.id=1
controller.quorum.bootstrap.servers=127.0.0.1:9093
listeners=PLAINTEXT://127.0.0.1:9092,CONTROLLER://127.0.0.1:9093
advertised.listeners=PLAINTEXT://127.0.0.1:9092,CONTROLLER://127.0.0.1:9093
inter.broker.listener.name=PLAINTEXT
controller.listener.names=CONTROLLER
listener.security.protocol.map=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
num.partitions=2
offsets.topic.replication.factor=1
offsets.topic.num.partitions=3
transaction.state.log.replication.factor=1
transaction.state.log.min.isr=1
group.initial.rebalance.delay.ms=0
log.dirs=./lab-internal-data
```

```sh
KID="$("$KAFKA_HOME/bin/kafka-storage.sh" random-uuid)"
"$KAFKA_HOME/bin/kafka-storage.sh" format --standalone -t "$KID" -c "$PWD/server.properties"
"$KAFKA_HOME/bin/kafka-server-start.sh" "$PWD/server.properties"
```

等日志提示可用，在另一个终端的本章目录中执行。每次创建新主题与两组新读者。完成后停止本次独立节点。不要把生成的日志数据目录作为源码提交。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python replay.py
```

**[replay.py](replay.py)**

```python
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
```

## 用纸笔计算 offset

本次默认分区器、键的字节表示和分区数固定。观察 `(partition, offset)` 为 `(0,0) (1,0) (0,1)`。换键或分区器时先看实际元数据。不同键可能落在同一分区，同一键在分区数改变后也可能移动。

| 分区 | offset 0 | offset 1 | 故障前连续完成的记录 | 提交的下一位 |
| --- | --- | --- | --- | --- |
| 0 | A 创建 | A 付款 | A 创建 | 1 |
| 1 | D 创建 | 无 | D 创建 | 1 |

1. 生产者按顺序发送并等待回执。`acks=all` 要求符合条件的同步副本确认。这里只有一份副本，无法检验多机容灾。顺序保证以分区为范围，不要把两个分区输出的拼接顺序当业务时钟。
2. `assign` 让本练习固定读取两个分区，显式关闭自动提交。程序取到了三条，但假设最后那条付款还没有完成。提交字典只包含每个分区已连续完成的前缀。`poll` 或迭代器已取到记录，不代表业务处理已经结束。
3. 同一 group_id 再打开读者，只应看到 `A paid`。处理后提交当前位置。新的 audit 组没有提交记录，`earliest` 让它从当前保留的最早位置读出三条。已有有效提交时改 auto_offset_reset 不会强制回到开头。
4. `seek` 只改变这个读者在指定分区的读取位置。本例再读到 A created。手动分配绕开组内动态分配，不要启动多个相同手动分配的进程期待它们自动分摊。练习订阅与再均衡时应改用 subscribe，处理移交时尚未完成的记录。

## 失败与独立验收

把第一个 `commit(offsets=progress)` 改成无参 commit，再观察同组续读。付款将被跳过，原来的断言应失败。完全不提交则新读者能再读到已处理记录。恢复源代码，再在 A 的付款后追加一条完成事件。若付款还没处理完，即使完成事件先返回也不能越过这个缺口提交。重启应读到两条 A 记录。业务写入和位点提交跨系统，重复处理仍要有幂等控制。

[事件、分区和消费者组](https://kafka.apache.org/intro) · [消费者配置](https://kafka.apache.org/44/configuration/consumer-configs/) · [Python 消费接口](https://kafka-python.readthedocs.io/en/master/apidoc/KafkaConsumer.html) · [Python 发送接口](https://kafka-python.readthedocs.io/en/master/apidoc/KafkaProducer.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0502"></a>

### 事件流（Event Streaming）

让计费和统计分别读取同一批事件。计费已完成，统计要从头回算，如何避免互相改进度？

<details>
<summary>核对做法与结果</summary>

保持独立消费组或独立读进度。在保留期内从起始位置或指定位置重新消费，验证只推进统计方。业务写入仍需处理重复，跨分区不能仅凭 offset 比较全局先后。

[回看讲解](#learn-d0502)

</details>

<a id="try-d0504"></a>

### Apache Kafka

两个 Kafka 分区收到 A 创建、D 创建、A 支付。支付尚未处理，重启前各提交哪一位？

<details>
<summary>核对做法与结果</summary>

先根据实际分区输出标注 offset。每个分区提交已连续处理记录的下一位。样本两边都提交 1，同组重开应只读到 A 支付。把整次 poll 的末尾全提交会跳过未处理部分。

[回看讲解](#learn-d0504)

</details>

---

[← 上一章](../01-rabbitmq/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-02)　·　[下一章 →](../03-activemq/README.md)
