# 消息队列与事件流实战笔记

订单创建一次，通知为什么可能到两次？先按发送、保存、接收、确认画出步骤，再看不同中间件的保证。

**第一次学**　[从保存文件、运行命令开始](learn/basics/README.md)　·　[看懂术语和符号](learn/basics/symbols.md)　·　[逐步看](learn/walk.md)　·　[第 1 篇　消息队列，先让收银台把一件待办交给记账员](learn/message-queue.md)　·　[全部 6 篇讲解](learn/README.md)

**短路线**　[解释一次发送为什么收到两次](learn/README.md)　先画送出、保存、处理、确认四步。确认丢失时，验证业务没有被重复执行。

用一条订单付款事件检查四种消息系统的行为。想掌握确认与重复处理，先做 01。想学习进度与回放，接着做 02。需要 Java 本地消息事务或按业务类型订阅，分别做 03 和 04。

01、02 用 Python 3.12 作为客户端，Kafka 服务另需 Java 21。03 使用 JDK 21，04 使用 JDK 17。每章可以独立运行，使用隔离的空实例。请在拿到发行包和依赖后再隔离实验网络。不要照搬单节点练习参数到真实业务。

[下载源码与笔记 ZIP](https://github.com/BuiltByChance/messaging-streams-practice/archive/refs/heads/main.zip)　·　[首次运行指南](https://github.com/BuiltByChance/web-protocols-review/blob/main/GETTING_STARTED.md)　·　[按词查找](practice/index.md)　·　[闭卷自测](practice/quiz.md)　·　[离线阅读](https://github.com/BuiltByChance/messaging-streams-practice/raw/refs/heads/main/workshop.html)　·　[18 个专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)

**4 章 · 6 个条目 · 6 道分项练习与对应解法 · 1 道改错挑战 · 1 项综合验收**

## 按技术从头看

先看讲解中的例子，做篇末情境题，对照三种说法的理由。再合上答案自己改一个条件，到配套实作对照源码。

**01　RabbitMQ 在记账之后、确认之前断开**

[消息队列](learn/message-queue.md)　·　[RabbitMQ](learn/rabbitmq.md)

**02　Kafka 按订单键分区，提交到哪里就从哪里接着读**

[事件流](learn/event-stream.md)　·　[Apache Kafka](learn/kafka.md)

**03　ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认**

[Apache ActiveMQ](learn/activemq-classic.md)

**04　RocketMQ 让记账组只收到 Paid 标签**

[Apache RocketMQ](learn/rocketmq.md)

## 第一次动手

从仓库下载 ZIP 并解压。准备 JDK 21 与 ActiveMQ Classic 6.4.0，进入 [practice/03-activemq](practice/03-activemq/README.md)。

按本章说明设置 ACTIVEMQ_HOME，再用本章类路径命令运行 Redeliver.java。

**通过条件**　第二次接收仍是同一条消息，提交后队列为空。

## 改错挑战

**[入账完成后确认丢失，重投会不会再加一笔](practice/challenge/README.md)**　把事件去重和业务更新放入同一事务，在提交前后分别制造失败并验证恢复结果。

在 `practice/challenge` 中先运行检查，观察失败再改代码。初始版本故意保留问题。Python 3.13。已验证初始实现触发失败，参考实现通过同一套 4 项检查。

## 从可靠发送、确认与重投走到按键分区和回放

各章以对应的章节文件夹为工作目录。先预测结果，再运行示例。完成章末的改写任务后，用下方综合练习检验自己能否脱离原代码。

| 章节 | 完成时能验证什么 | 验证范围 |
| --- | --- | --- |
| [01　RabbitMQ 在记账之后、确认之前断开](practice/01-rabbitmq/README.md) | 能画出一次投递的两次确认，亲手复现重复消息，并把去重与写账放进同一事务。 | 实测 |
| [02　Kafka 按订单键分区，提交到哪里就从哪里接着读](practice/02-kafka/README.md) | 能写生产者与消费者，解释分区内顺序，按每个分区分别提交已完成记录的下一位。 | 实测 |
| [03　ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认](practice/03-activemq/README.md) | 会从连接工厂创建事务会话，区分发送提交、消费回滚与消费提交，并读懂有限重投策略。 | 实测 |
| [04　RocketMQ 让记账组只收到 Paid 标签](practice/04-rocketmq/README.md) | 能把 Topic、Tag、Key 和消费组分开设计，定位路由与订阅错误，判断「发送成功」的范围。 | 实测 |

## 独立验收

为记账、通知、审计三个读者设计事件处理。输入是订单 17 的付款 2300、同一事件重发、订单 18 的付款 900 和一次取消。写清哪些消费者需要同一事件的独立副本，哪些实例之间只需分摊工作。

1. 记账只订阅付款。第一次提交后人为打断确认，恢复后入账仍为 3200 分。展示唯一约束与事务边界。
2. 审计组稍后再上线，验证能独立读取原始记录并区分业务事件数与投递次数。说明在所选技术里如何保留这份历史。
3. 注入一条无金额的坏消息。写下有限重试、隔离、修复、回放的步骤，并指出哪些步骤需要业务幂等。交付一张状态表，列出每个失败点的持久数据和恢复动作。

## 怎样核对

每章开头注明实际验证的环境和边界。章内可展开概念回顾和原始资料。示例使用练习数据，真实系统还需根据版本、权限、容量与部署环境核对。

**离线复习**　解压后打开 `workshop.html`，点「入门 → 动手改代码」试运行简单的网页。可以在代码旁查语法、选择情境题答案并查看理由、在本机记录进度。首次装依赖和查阅外部资料可能需要网络。

## 接着练

[15　分布式存储与批量计算](https://github.com/BuiltByChance/bigdata-compute-practice)　·　[17　服务监控、日志与前端观测](https://github.com/BuiltByChance/observability-practice)

[跨专题总目录](https://github.com/BuiltByChance/web-protocols-review/blob/main/WORKSHOPS.md)　·　[双窗口综合项目](https://github.com/BuiltByChance/web-protocols-review/blob/main/practice/project/README.md)
