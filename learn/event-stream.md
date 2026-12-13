# 事件流，计费已经读完了，审计为什么还能从头看

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/02-kafka/README.md)　·　[独立练习](../practice/02-kafka/README.md#try-d0502)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[消息队列](message-queue.md)

记账服务只需要「以后还有哪笔没处理」。审计服务却想「重新检查今天发生过的全部事情」。如果一笔工作被取走后就不再保留，新来的审计程序无从复查。另一种做法是持续把已经发生的事实追加到一份可保留的记录中，让每个读者自己记住看到哪里。

**事件**描述已经发生的事实，如订单 A 已创建、已支付。**事件流**是一系列持续到来的事件。这里选用 Kafka 一类分区日志的模型来演示可回放的流。消息队列和事件流的实际产品能力有重叠，选择时问清保留方式、读者之间如何分配、能否重新读、顺序在哪个范围有效。

## 先做一条最短的日志

在 `stream.py` 中写下这些行，用 `python stream.py` 运行。

```python
events = []
events.append(("A", "created"))
events.append(("D", "created"))
events.append(("A", "paid"))
next_read = {"billing": 0, "audit": 0}

def take(group, count):
    start = next_read[group]
    batch = events[start:start + count]
    print(group, start, batch)
    next_read[group] = start + len(batch)

take("billing", 2)
take("billing", 2)
take("audit", 3)
print(next_read, len(events))
```

事件用两个值组成的元组表示，前面是订单编号，后面是发生了什么。每次 `append` 把一项加到末尾。现在位置 0 是 A 创建，1 是 D 创建，2 是 A 付款。客户端常把这样的位置称为 offset，中文称偏移量。

`next_read[group]` 给每个读者组保存下一次读取的位置。`events[start:start + count]` 是切片，包含起点、不含终点。第一次从 0 取到 2 之前，有两条，记下 2。第二次从 2 取到 4 之前，只有一条，实际读取长度是 1，记下 3。审计仍然从 0 取到三条。最终两个组都记住 3，原列表也仍长 3。

## 什么叫回放

在末尾加 `next_read["audit"] = 0` 和 `take("audit", 1)`。审计重新看到 A 创建，计费位置不变。若你的处理代码是在账上直接加钱，回放就可能再次加钱。读者能重看一段历史，不会自动使这段处理具备幂等性。

真实日志有保留条件，旧记录可能因为时间、体积或压缩策略而不再可用。真实程序还要在业务处理成功之后才保存进度。示例用 print 表示处理完成，便于辨认哪一步会移动位置。

## 拆成两段以后

把 A 的创建与付款放到分区 0，把 D 的创建放到分区 1。此时两个分区都可以有自己的位置 0。只说「我读到了 1」已经不够，必须同时带上主题、分区和位置。A 的两次变化能在同一分区里保持追加顺序。D 的创建在另一个分区，不能把两个分区的数字大小当成全局时钟。

<details>
<summary>推理题　计费读了三条，只成功处理第一条。把进度写成 3 再重启会怎样？</summary>

在这份连续编号的小模型里，会从 3 开始，跳过第二和第三条。此时只应记录 1。若第三条已经完成、第二条失败，也不能让进度跨过尚未完成的第二条。可以从缺口重新读，并确保已经完成的第三条不会重复产生业务效果。

</details>

[Kafka 的事件、主题、分区与读取](https://kafka.apache.org/intro/)

## 换个情况，自己判断

计费程序已经读完今天的事件。审计程序下班前才启动，仍想独立检查今天全部记录。要满足什么？

- **A**　只要是事件流，过了保留期也能随时从零开始恢复历史
- **B**　事件仍保留，审计按独立的读取进度从今天的起点开始
- **C**　沿用计费程序今天结束时的进度，从结尾继续读

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 每个用途都能有自己的读取位置。可回放的前提是对应记录仍在可读范围内。

**如果你选了 A**　记录可能因时间、容量或压缩策略被清理，读取位置本身不能恢复已丢失的数据。

**如果你选了 C**　结尾只会给出后续新增事件，今天已经经过的部分会被跳过。

</details>

---

**继续动手**　[Kafka 按订单键分区，提交到哪里就从哪里接着读](../practice/02-kafka/README.md)　·　[独立完成一道变式](../practice/02-kafka/README.md#try-d0502)

**原始资料**　[kafka.apache.org · 1](https://kafka.apache.org/intro/)　·　[kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html)

[← RabbitMQ](rabbitmq.md)　·　[专题目录](README.md)　·　[Apache Kafka →](kafka.md)
