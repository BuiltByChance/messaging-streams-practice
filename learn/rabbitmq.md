# RabbitMQ 让同一条付款消息投递两次，账上仍只有 2300 分

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-rabbitmq/README.md)　·　[独立练习](../practice/01-rabbitmq/README.md#try-d0503)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[表、行、键、查询和聚合](basics/sql.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

[先猜结果，再一步步核对](walk.md#walk-ack)

**需要时回看**　[消息队列](message-queue.md)

甲说「发出去了」，乙说「收到了」，丙说「记到账上了」。一次消息传递中，这三句话可能分别来自发布者、RabbitMQ 服务和消费者。只听到前两句话，还不能确定第三步的业务结果。我们要故意把消费者停在**已经记账、还没确认**的时刻。

## 先把最容易出错的一步单独跑通

暂时不连接 RabbitMQ，只用 Python 自带的 SQLite。把以下保存为 `ledger.py`，运行 `python ledger.py`。

```python
import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE received(id TEXT PRIMARY KEY)")
db.execute("CREATE TABLE sales(cents INTEGER NOT NULL)")
db.execute("INSERT INTO sales VALUES (0)")
db.commit()

def apply(event):
    with db:
        inserted = db.execute(
            "INSERT INTO received VALUES (?) ON CONFLICT DO NOTHING",
            (event["id"],)
        ).rowcount
        if inserted:
            db.execute("UPDATE sales SET cents=cents+?", (event["cents"],))
    return inserted

paid = {"id":"order-17:paid:1", "cents":2300}
for message in [paid, paid]:
    print(apply(message), db.execute("SELECT cents FROM sales").fetchone()[0])
db.close()
```

第一张表只记处理过的编号，`PRIMARY KEY` 不允许同一个编号写入两行。第二张表在本实验里只有一行，记录累计金额，因此更新全部行是特意的简化。实际账本通常还要分账户和明细。

`apply` 的参数是一条已经解析好的消息。`?` 是数据库参数占位符，后面的单元素元组 `(event["id"],)` 供应实际值。首次插入影响 1 行，`.rowcount` 为 1，if 成立，金额加 2300。再次插入相同编号会触发主键冲突，`ON CONFLICT DO NOTHING` 让这次插入不写新行，rowcount 为 0，跳过加钱。

观察缩进。插编号和改金额都在 `with db:` 里面，正常退出才一起提交。有异常就一起回滚。返回的两行是 `1 2300` 与 `0 2300`。如果要抵御整个进程重启，需要把练习的内存库换成可靠的持久数据库。重试携带相同编号但金额不同还应查原记录、报告冲突。

## 接上 RabbitMQ 后，多了哪些对象

按配套 01-rabbitmq 在隔离 Linux 环境启动本地服务。先准备兼容的 Erlang 与 RabbitMQ Server。第一个终端设置的 RABBITMQ_CONFIG_FILE 用来指定练习配置，另外两个目录放练习数据和日志。第二终端进入含 delivery.py 的章节目录，准备 Python 虚拟环境后运行 `python -m pip install -r requirements.txt` 和 `python delivery.py`。

- Pika 是 Python 访问 RabbitMQ 的客户端库。`BlockingConnection` 代表一条连接，调用方可以按步骤等待返回。
- `ch = conn.channel()` 在连接里申请一条逻辑通信通道。通道可以关闭并重新打开，下面用它模拟消费者断开。
- `queue_declare(queue=queue, durable=True)` 声明一个可持久的队列。左边 queue 是参数名，右边 queue 是变量，保存本轮随机生成的队列名。
- 消息先交给交换机 exchange，根据路由规则去队列。示例用空字符串指定默认交换机，它按与队列名对应的路由键投递。这里让 routing_key 与队列同名。

## 读懂发布的六个输入

下面是配套程序里发送的部分。程序已经创建好连接、通道与消息变量。

```python
ch.confirm_delivery()
event = {"id":"order-17:paid:1", "cents":2300}
ch.basic_publish(exchange="", routing_key=queue, mandatory=True,
                 properties=pika.BasicProperties(delivery_mode=2, message_id=event["id"]),
                 body=json.dumps(event).encode())
```

`confirm_delivery` 先为发布开启确认模式。mandatory 要求无法路由时退回消息，这与代理接收发布是两个问题。properties 是消息属性，delivery_mode 为 2 表示请求持久化这份消息，message_id 由应用提供。body 是实际内容，字典先转 JSON 文字再转字节。代理的发布确认不能证明消费者执行了 apply。耐久队列、持久消息和发布确认也不能自动让业务恰好入账一次。

## 再读消费的三行

```python
first, _, body = get_one(ch, queue)
changed = apply(json.loads(body))
ch.close()
```

配套文件中第一和第二行之间还会检查投递标志。`get_one` 是脚本自己写的函数，它在 5 秒截止时间内使用 `basic_get(auto_ack=False)` 取消息。取空时稍作等待，避免无休止地占用处理器。返回的三项是投递信息、属性、正文。下划线是这里不用的那个变量。`json.loads` 将传来的正文解成字典。

第一轮消费者已把账记好，却在调用 basic_ack 之前关闭了通道。服务会重新处理这条未确认的投递。程序新开一条通道再读，第二轮得到同一个业务事件。下表可以逐项对照输出。

| 观察 | 第一次 | 第二次 |
| --- | --- | --- |
| redelivered 重投标记 | False | True |
| apply 新增事件行数 | 1 | 0 |
| 累计金额 | 2300 | 2300 |
| 消费端动作 | 关通道，没确认 | 在当前通道确认这次 delivery_tag |

`delivery_tag` 标识一条通道上的某次交付，所以应在接收它的同一通道上确认。业务事件号则要跨通道、跨重发保持相同。redelivered 是传递过程的线索，无法证明账是不是已经写过。脚本最后再次读取，确认队列为空，只移除自己创建的空练习队列。

<details>
<summary>独立检验　同一顾客下一张订单又付了 2300 分。怎样让这次也入账，重放后又不多记？</summary>

把 ledger.py 的循环输入改成 `[paid, paid, {"id":"order-18:paid:1","cents":2300}, paid]`。四次新增行数应为 1、0、1、0，总额依次 2300、2300、4600、4600。金额一样无法识别同一件事。还要约定编号由谁生成、编号保留多久、重复事件内容不一致如何处理。

</details>

[发布确认与手动应答](https://www.rabbitmq.com/docs/confirms)　·　[队列声明与耐久性](https://www.rabbitmq.com/docs/queues)　·　[SQLite 冲突处理](https://sqlite.org/lang_upsert.html)

## 换个情况，自己判断

RabbitMQ 消费者已把 2300 分写入账本，发送手工确认前退出。同一条消息再次投递，怎样避免重复加款？

- **A**　收到消息先确认，随后再试着写账本
- **B**　按业务事件号判重，与入账一起提交
- **C**　给每次投递重新生成一个从未用过的事件号

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 第二次处理能识别已经生效的那一笔。核对内容和持久结果后再确认，避免重复入账。

**如果你选了 A**　若确认后程序先退出，队列可能不会再投递，反而会漏账。

**如果你选了 C**　每次换号会使重复消息看起来像不同业务，判重无法生效。

</details>

---

**继续动手**　[RabbitMQ 在记账之后、确认之前断开](../practice/01-rabbitmq/README.md)　·　[独立完成一道变式](../practice/01-rabbitmq/README.md#try-d0503)

**原始资料**　[rabbitmq.com](https://www.rabbitmq.com/docs/confirms)

[← 消息队列](message-queue.md)　·　[专题目录](README.md)　·　[事件流 →](event-stream.md)
