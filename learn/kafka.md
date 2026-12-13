# Apache Kafka 读取过三条订单事件，重启后怎样恰好再读一条

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-kafka/README.md)　·　[独立练习](../practice/02-kafka/README.md#try-d0504)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[事件流](event-stream.md)　·　[消息队列](message-queue.md)

计费程序拿到 A 创建、D 创建、A 支付三条事件。已经处理前两条，付款还没入账，机器需要重启。程序到底该记住数字 2、数字 3，还是别的内容？跟着配套 replay.py 先画出 Kafka 实际写入的位置，再运行三次对照。

## 四个名字，先放到同一张图里

Kafka 把一类事件送进一个有名字的主题，叫 topic。每个主题可以拆成多份持续追加记录的日志，每一份叫 partition，也就是分区。每条记录在自己分区里都有一个位置 offset。多位读者可以用同一个 group_id 表示同一消费组，组的进度按「主题和分区」分别记录。

本实验的主题里有两个分区。保持示例的键、默认分区器和分区数时，实测位置如下。分区器决定一条消息送去哪个分区。

| 位置 | 分区 0 | 分区 1 |
| --- | --- | --- |
| offset 0 | A 创建 | D 创建 |
| offset 1 | A 支付 | 暂无记录 |
| 已经完成的工作 | A 创建 | D 创建 |
| 下次希望从哪里开始 | 1 | 1 |

两个分区各有一个 0。我们不能把它们拼成一个全局的 0、1、2。A 的创建和付款使用同一个键，在当前配置下进同一分区，分区内有明确的追加顺序。不要凭分区号猜 D 创建和 A 付款的全局先后。

## 启动一个本机实验

按配套 02-kafka 的步骤准备 Kafka 4.4.0 二进制包、Java 21 和 Python 练习环境。读懂启动命令里的先后再运行。`KAFKA_HOME` 是解压目录，`"$PWD/server.properties"` 指当前目录下的配置文件。配置中 broker 负责消息读写，controller 负责集群的元数据管理。本次一台机器兼任两个角色，客户端连到 127.0.0.1 的 9092 端口。

`random-uuid` 产生实验集群编号。format 初始化专属的全新空数据目录，**只在新实验第一次执行**。已有数据不要格式化。启动服务器后保留窗口。另开终端进章节目录，安装 requirements.txt，运行 `python replay.py`。脚本找不到更多记录后会等待几秒，留意输出而不要立即关掉窗口。每次重跑使用全新主题，所以三次实验不会混在一起。

## 第一步，从发送回执得到实际位置

```python
producer = KafkaProducer(bootstrap_servers=address, acks="all")
events = [(b"A",b"created"), (b"D",b"created"), (b"A",b"paid")]
try:
    meta = [producer.send(topic, key=k, value=v).get(timeout=15) for k, v in events]
finally:
    producer.close()
```

这是配套文件里的发送段。bootstrap_servers 是最初用来向集群问路的地址。`acks="all"` 让写入等待当前同步副本集合按规则确认，单副本实验不能验证跨机恢复。`b"A"` 是字节串。每个二元组第一个值是键，第二个值是事件内容。

方括号里的列表推导式可以展开成以下等价步骤，两种写法选一种，避免重复发送。

```python
meta = []
for k, v in events:
    pending = producer.send(topic, key=k, value=v)
    receipt = pending.get(timeout=15)
    meta.append(receipt)
```

send 先交回一个代表尚未完成的发送结果的对象。get 等待本次回执，超时参数以秒计。`receipt.partition` 和 `receipt.offset` 告诉你最终的位置。这里输出 `[(0, 0), (1, 0), (0, 1)]`。换了分区数或键，先看新回执，再画新表。

## 第二步，区分已经取到和已经办完

在 `reader(name)` 中，`enable_auto_commit=False` 关闭自动进度提交。`c.assign(parts)` 明确给当前读者分配这两个分区，方便复现。`list(c)` 把本次能读到的三条都取进 Python。应用已经取到三条，业务上只办完两条。下面只登记这两条。

```python
progress = {}
for row in rows:
    if row.key == b"A" and row.value == b"paid":
        continue
    tp = TopicPartition(topic, row.partition)
    progress[tp] = OffsetAndMetadata(row.offset + 1, "")
c.commit(offsets=progress)
```

`continue` 跳过当前这一轮，继续处理下一条。读到 A 支付就不提交它。TopicPartition 把主题和分区号组装成一对标识，作为字典的键。`row.offset + 1` 保存希望下次读取的起点，空字符串是可附带的元数据。两个已完成事件各在自己的位置 0，所以给两个分区都登记 1。

这里付款正好是该分区的最后一条。若之后还有一条 A 发货并且先处理完，不能照抄这段只跳过中间一条再继续覆盖进度。只应提交从起点连续完成的部分，保留最早未完成的缺口。真实 offset 也可能有间隙，不要仅凭数字差推断实际记录数。

## 第三步，做三次真实对照

复制 replay.py 为 `compare.py`。每次从原文件重新复制，**只改第一次** `c.commit(offsets=progress)` 那一行，保留相同缩进。执行 `python compare.py`，查找 resume。以下是同一版本单节点实验观察到的结果。

| 修改方式 | 同一个计费组重开后看到什么 | 说明 |
| --- | --- | --- |
| 保留带 offsets 的提交 | A 支付 | 恰好从两份记录的下一位开始 |
| 改成 `c.commit()` | 空列表 | 把已取到的当前位置交了，包括未入账的付款 |
| 改成 `pass` | 三条全回来 | pass 表示这里什么也不做，新组没有已提交的位置 |

后两种故意让 `assert todo == [(b"A",b"paid")]` 失败。这条失败正是实验的观测点。不要只看前面的 committed 打印，那一行只打印我们准备的字典，删掉提交后它也会打印。**重开读者实际看见的内容**才是核验方式。

## 最后再开一个新组

恢复原文件运行。新的 audit 组没有有效的提交位置，`auto_offset_reset="earliest"` 让它从还保留的最早记录读到三条。已有进度的组不会仅因为这个选项就回到最前。`c.seek(p, meta[0].offset)` 把指定分区的本次读取位置调整回第一条，`next(c)` 再拿一条，得到 A created。seek 自身没有替你持久提交新的组位置。

<details>
<summary>独立题　A 分区的 0、1、2 三条取得后，0 和 2 成功，1 失败。怎样恢复才不漏？</summary>

这份连续样本只能安全地提交 1。从 1 重新读取时 2 可能再出现，已完成的业务操作要根据事件号去重。若效果必须严格按顺序发生，则应在同一分区内等待 1 完成才执行 2。不同分区可以各自推进。实际要让多个消费者自动分摊分区时，研究 subscribe 和再均衡，手动 assign 不会自动帮它们避开重复范围。

</details>

[Kafka 的主题与分区](https://kafka.apache.org/intro/)　·　[消费者配置](https://kafka.apache.org/44/configuration/consumer-configs/)　·　[kafka-python 消费接口](https://kafka-python.readthedocs.io/en/master/apidoc/KafkaConsumer.html)

## 换个情况，自己判断

Kafka 的 P0 已连续处理完位置 0、1、2，P1 只处理完位置 0。希望重启后从各自下一条继续，应该提交哪些位置？

- **A**　P0 提交 2，P1 提交 0
- **B**　给两个分区都提交总条数 4
- **C**　P0 提交 3，P1 提交 1

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 进度按分区记录下次准备读取的位置。每条已连续完成的记录向前推进一步。

**如果你选了 A**　这两个数是最后处理的记录位置。拿它们当恢复点会再次读取已经完成的记录。

**如果你选了 B**　两个分区各有自己的位置序列，合计条数无法描述各自进度。

</details>

---

**继续动手**　[Kafka 按订单键分区，提交到哪里就从哪里接着读](../practice/02-kafka/README.md)　·　[独立完成一道变式](../practice/02-kafka/README.md#try-d0504)

**原始资料**　[kafka.apache.org · 1](https://kafka.apache.org/intro/)　·　[kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)

[← 事件流](event-stream.md)　·　[专题目录](README.md)　·　[Apache ActiveMQ →](activemq-classic.md)
