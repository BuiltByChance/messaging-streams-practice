# 消息队列与事件流 · 技术与任务对照

[从头学](../learn/README.md)　·　[基础语法](../learn/basics/README.md)　·　[回到专题首页](../README.md)　·　[闭卷自测](quiz.md)

按技术名搜索，点左栏进入对应操作。右栏直达规范、官方手册、维护方文档或原始论文。

[改错挑战 · 入账完成后确认丢失，重投会不会再加一笔](challenge/README.md)

## [01　RabbitMQ 在记账之后、确认之前断开](01-rabbitmq/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [消息队列（Message Queue）](../learn/message-queue.md) | [做题](01-rabbitmq/README.md#try-d0501) | [rabbitmq.com](https://www.rabbitmq.com/tutorials/tutorial-two-python) |
| [RabbitMQ](../learn/rabbitmq.md) | [做题](01-rabbitmq/README.md#try-d0503) | [rabbitmq.com](https://www.rabbitmq.com/docs/confirms) |

## [02　Kafka 按订单键分区，提交到哪里就从哪里接着读](02-kafka/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [事件流（Event Streaming）](../learn/event-stream.md) | [做题](02-kafka/README.md#try-d0502) | [kafka.apache.org · 1](https://kafka.apache.org/intro/)　·　[kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html) |
| [Apache Kafka](../learn/kafka.md) | [做题](02-kafka/README.md#try-d0504) | [kafka.apache.org · 1](https://kafka.apache.org/intro/)　·　[kafka.apache.org · 2](https://kafka.apache.org/42/javadoc/org/apache/kafka/clients/consumer/KafkaConsumer.html) |

## [03　ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认](03-activemq/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Apache ActiveMQ（Classic）](../learn/activemq-classic.md) | [做题](03-activemq/README.md#try-d0505) | [activemq.apache.org](https://activemq.apache.org/components/classic/documentation/how-does-a-queue-compare-to-a-topic) |

## [04　RocketMQ 让记账组只收到 Paid 标签](04-rocketmq/README.md)

| 技术或概念 | 动手验证 | 资料 |
| --- | --- | --- |
| [Apache RocketMQ](../learn/rocketmq.md) | [做题](04-rocketmq/README.md#try-d0506) | [rocketmq.apache.org](https://rocketmq.apache.org/docs/featureBehavior/03fifomessage/) |
