# 01　RabbitMQ 在记账之后、确认之前断开

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-kafka/README.md)

**验收目标**　能画出一次投递的两次确认，亲手复现重复消息，并把去重与写账放进同一事务。

**实测**　RabbitMQ 3.12.1、Pika 1.5.1、SQLite。实际关闭未确认的通道，观察重投并验证金额只增加一次

<details>
<summary>本章文件 · 3 份</summary>

- [delivery.py](delivery.py)
- [rabbitmq.conf](rabbitmq.conf)
- [requirements.txt](requirements.txt)

</details>

<a id="learn-d0501"></a><a id="learn-d0503"></a>

**先读懂这一步**　[消息队列](../../learn/message-queue.md)　·　[RabbitMQ](../../learn/rabbitmq.md)

<details>
<summary>先修回顾与原始资料 · 消息队列 / RabbitMQ</summary>

**消息队列（Message Queue）**　生产者把任务交给队列，消费者按处理能力领取任务。多个消费者竞争同一队列时，一次投递通常由其中一个处理，从而让任务并行执行。

[rabbitmq.com](https://www.rabbitmq.com/tutorials/tutorial-two-python)　·　[独立练习](#try-d0501)

**RabbitMQ**　RabbitMQ 将发布方确认与消费方确认分开。前者报告代理对发布的处理，后者告诉代理一条投递已由消费者处理，可以结束跟踪。

[rabbitmq.com](https://www.rabbitmq.com/docs/confirms)　·　[独立练习](#try-d0503)

</details>

支付服务发出一条「订单 17 已付 2300 分」的消息。记账程序在写完数据库后突然断开。若直接重做就可能多记一笔，若直接丢弃又可能少记一笔。先把每个参与者知道的事列出来。

| 参与者 | 操作 | 可以推断 | 仍然不知道 |
| --- | --- | --- | --- |
| 发布者 | 发布确认 | 代理按约定处理了发布 | 消费者是否完成记账 |
| 代理 | 交付但未收到 ACK | 消费者还欠一次确认 | 数据库有没有提交 |
| 消费者 | 收到同一事件 | 事件有稳定业务 ID | 仅凭 redelivered 标志无法确定业务效果 |

## 在空实例里操作

使用独立 Linux 环境中的 [RabbitMQ Server 和兼容的 Erlang](https://www.rabbitmq.com/docs/download)。不要接入现有队列。解压通用包后，将 sbin 加入 PATH。用有权写入该练习目录的普通用户启动。示例只使用本机默认账户和回环网络，禁止对外开放。若使用发行版包，注意服务用户也要能访问配置文件和数据目录。

```sh
export RABBITMQ_CONFIG_FILE="$PWD/rabbitmq.conf"
export RABBITMQ_NODENAME=rabbitlab@localhost
export RABBITMQ_MNESIA_BASE="$PWD/lab-data"
export RABBITMQ_LOG_BASE="$PWD/lab-log"
rabbitmq-server
```

**[rabbitmq.conf](rabbitmq.conf)**

```nginx
listeners.tcp.1 = 127.0.0.1:5672
distribution.listener.interface = 127.0.0.1
```

等到启动成功，另开终端切到本章目录，执行以下命令。

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python delivery.py
```

**[delivery.py](delivery.py)**

```python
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
```

## 逐行对照投递过程

1. 声明随机名称的 durable 队列。默认交换机使用队列名作路由键。`mandatory=True` 配合发布确认，让无法路由的发布能在客户端被发现。持久化消息和持久化队列是两件独立配置，示例没有测试断电恢复。
2. 关闭自动确认，接到消息时先插入唯一事件 ID。只有新行插入成功才累计金额。去重表和余额必须在同一数据库事务中提交。否则进程可能在两次提交之间中断。
3. 第一次业务提交后主动关闭通道，故意不 ACK。代理会把未确认的消息重新入队。新的通道再取到它，去重写入影响 0 行，累计额不变。确认使用**当前通道**上的 delivery_tag。这个标签不适合作业务去重键。
4. 观察 `first applied 1`、`redelivered True applied 0 total 2300 empty True`。这里用短时轮询精确控制实验步骤。长期消费者通常使用订阅、手工确认与 prefetch 来限制未完成工作。程序末尾只删除自己的空队列，练习完毕 Ctrl+C 停止独立服务。

## 从实验走向长期运行

本例的 SQLite 在内存中，只覆盖通道中断。若要覆盖进程重启，换成持久化数据库并将初始化语句改为幂等，再分两次运行写入与重取。事件 ID 要跨发布重试保持不变。对于格式错误的消息，不能无限重新入队，应该有限重试并转入可检查的失败队列。发布侧「业务提交了但消息尚未发出」可把待发记录和业务记录写进同一事务，再由独立发布程序可靠投递。

**改写题**　给同一事件再发一份新消息，使用相同业务 ID。两份首次到达时 redelivered 都可能为 False，最终金额仍应为 2300。换成订单 18、独立 ID、金额 900，再核对金额 3200、去重表两行。若第二条也被吞掉，先检查去重键是否误用了状态名 Paid。

[工作队列](https://www.rabbitmq.com/tutorials/tutorial-two-python) · [两类确认](https://www.rabbitmq.com/docs/confirms) · [消费者](https://www.rabbitmq.com/docs/consumers) · [Pika 阻塞接口](https://pika.readthedocs.io/en/stable/modules/adapters/blocking.html)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0501"></a>

### 消息队列（Message Queue）

一条 2300 分的入账消息在消费者写账成功、确认前中断。再次投递时怎样确保余额不重复增加？

<details>
<summary>核对做法与结果</summary>

用稳定事件标识作为唯一键，去重记录和写账放在同一事务中，提交成功后才确认。正常与重复各处理一次，最终金额仍为 2300，不能单靠内存里已见过的集合。

[回看讲解](#learn-d0501)

</details>

<a id="try-d0503"></a>

### RabbitMQ

在 RabbitMQ 里分别指出发布确认、不可路由返回和消费者确认发生在哪里，故意漏掉一次消费确认。

<details>
<summary>核对做法与结果</summary>

发布方开启确认并关注 mandatory 下路由失败。消费端第一次写入后不确认便关闭相应通道，第二次读取应看见重投提示。去重结果为 0，最后确认并验证队列为空。

[回看讲解](#learn-d0503)

</details>

---

[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-01)　·　[下一章 →](../02-kafka/README.md)
