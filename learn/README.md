# 消息队列与事件流 · 从头学

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)

订单创建一次，通知为什么可能到两次？先按发送、保存、接收、确认画出步骤，再看不同中间件的保证。

## 先完成一件小事　解释一次发送为什么收到两次

[Python 变量、缩进、列表、字典和循环](basics/python.md) → [Python 函数、导入、多个返回值和异常](basics/python-call.md) → [消息队列](message-queue.md) → [RabbitMQ](rabbitmq.md)

先画送出、保存、处理、确认四步。确认丢失时，验证业务没有被重复执行。

## 逐篇学习

第一次读代码，先按 [基础课目录](basics/README.md) 选择要补的写法。每篇开头给出本篇会用到的基础。遇到长程序先跟一组明确输入，看执行到哪一行时结果发生变化。每篇结尾有一道情境题，先选答案，再展开三种说法的理由，最后独立修改配套程序。

| 顺序 | 这篇解决什么问题 | 动手 |
| ---: | --- | --- |
| 01 | [消息队列，先让收银台把一件待办交给记账员](message-queue.md) | [实作 01](../practice/01-rabbitmq/README.md#learn-d0501) · [自己试](../practice/01-rabbitmq/README.md#try-d0501) |
| 02 | [RabbitMQ 让同一条付款消息投递两次，账上仍只有 2300 分](rabbitmq.md) | [实作 01](../practice/01-rabbitmq/README.md#learn-d0503) · [自己试](../practice/01-rabbitmq/README.md#try-d0503) |
| 03 | [事件流，计费已经读完了，审计为什么还能从头看](event-stream.md) | [实作 02](../practice/02-kafka/README.md#learn-d0502) · [自己试](../practice/02-kafka/README.md#try-d0502) |
| 04 | [Apache Kafka 读取过三条订单事件，重启后怎样恰好再读一条](kafka.md) | [实作 02](../practice/02-kafka/README.md#learn-d0504) · [自己试](../practice/02-kafka/README.md#try-d0504) |
| 05 | [ActiveMQ Classic 把发送、撤回消费、确认消费分成三笔事务](activemq-classic.md) | [实作 03](../practice/03-activemq/README.md#learn-d0505) · [自己试](../practice/03-activemq/README.md#try-d0505) |
| 06 | [Apache RocketMQ 发两类订单消息，让记账程序只拿到已付款](rocketmq.md) | [实作 04](../practice/04-rocketmq/README.md#learn-d0506) · [自己试](../practice/04-rocketmq/README.md#try-d0506) |

---

[专题首页](../README.md)　·　[从保存文件开始](basics/README.md)　·　[查语法](basics/symbols.md)　·　[逐步看](walk.md)　·　[按词找练习](../practice/index.md)　·　[闭卷自测](../practice/quiz.md)
