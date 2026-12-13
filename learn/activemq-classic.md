# ActiveMQ Classic 把发送、撤回消费、确认消费分成三笔事务

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/03-activemq/README.md)　·　[独立练习](../practice/03-activemq/README.md#try-d0505)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Java 从文件、类、方法到对象](basics/java.md)　·　[Java 集合、泛型、异常与接口](basics/java-values.md)　·　[包名、类路径、JAR 和 Maven](basics/maven.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[消息队列](message-queue.md)

第一次拿到一条付款消息，程序发现记账资料还没准备好。它可以先撤回这次消费。资料补齐后，第二次收到同一条，处理完成再提交。我们用一个 Java 文件把消息代理和客户端都放在同一个进程里，逐步观察队列变化。

## 哪些名字是标准接口，哪些是具体产品

Jakarta Messaging 定义了 Java 程序怎样连接消息服务、建立会话、发送和接收消息。常见缩写 JMS 也出现在方法和属性名中。ActiveMQ Classic 提供这些接口的一种实现，实际负责保存和交付消息的服务叫 broker。

本课使用 ActiveMQ Classic 6.4.0 和 JDK 21。按配套 03-activemq 下载解压并设置 ACTIVEMQ_HOME。文件顶部的 `import jakarta.jms...` 声明要用的接口，`org.apache.activemq...` 来自本次产品。不要把名称近似的其他发行包或旧版 javax.jms 库混进来。

在章节目录运行 `java -version` 检查版本，再按系统选择其中一条。本地已设置 ACTIVEMQ_HOME 为解压目录。JDK 可以直接编译并执行单个源文件。

```sh
java --class-path "$ACTIVEMQ_HOME/lib/*" Redeliver.java
```

```powershell
java --class-path "$env:ACTIVEMQ_HOME\lib\*" Redeliver.java
```

第一条供 Bash，第二条供 PowerShell。`--class-path` 指向依赖位置，末尾星号让 Java 找到 lib 目录里的多个 JAR。出现找不到 `jakarta.jms` 时先看实际解压层级、包名和 JDK，不用额外开网络服务。

## 按创建顺序认识对象

在 Redeliver.java 里先找 `BrokerService broker = new BrokerService();`。左边写类型与变量名，new 创建对象。`broker.setBrokerName("booklab")` 给代理起名，`setPersistent(false)` 说明结束进程就不指望保留练习数据。`start()` 和 `waitUntilStarted()` 分别请求启动、等待可用。

`vm://booklab?create=false` 交给连接工厂。vm 指进程内部通信，booklab 是刚才的名字，create=false 避免名字拼错时又悄悄建立一个代理。连接是与代理交流的渠道，会话是安排这组操作和事务的范围。

```java
try (Connection link = factory.createConnection()) {
    link.start();
    try (Session tx = link.createSession(true, Session.SESSION_TRANSACTED)) {
        Queue q = tx.createQueue("orders.paid");
        MessageProducer out = tx.createProducer(q);
        MessageConsumer in = tx.createConsumer(q);
    }
}
```

这是从文件中抽出创建部分、补齐右括号的阅读片段。`try (...) { ... }` 里的资源在退出大括号后自动关闭，先关闭里面的会话，再关闭外面的连接。`true` 选择事务会话。队列 q 表示目的地。生产者 out 向它发，消费者 in 从它收。队列适合将一份工作交给某个消费者。若多个互相独立的订阅者都要收到一份，可以研究 Topic 及订阅的保留策略。

## 三次边界逐行走

在原文件最里面的花括号继续读。第一次是发送。

```java
TextMessage paid = tx.createTextMessage("order-17:2300");
paid.setStringProperty("eventId", "paid-17");
out.send(paid);
tx.commit();
```

正文是文字，额外的 eventId 属性保存业务事件编号。`send` 先在当前事务里安排发送，`commit` 提交后消费者才能收到。若把这一行提交去掉，后面的接收会等到超时，本次测试此时出现 `IllegalStateException: first delivery`，原因是发送仍在同一笔尚未提交的事务中。

第二次是收到后回滚。`in.receive(3000)` 最多等待 3000 毫秒。`(TextMessage)` 把已知是文本的返回对象看作文本消息。若到时没有消息，结果可能是 null。`first == null || first.getJMSRedelivered()` 先判断是否为空，逻辑或在左边为真时不再求右侧，避免在空对象上调用方法。首次交付应当存在且未标记为重投。代码记住代理的 JMSMessageID，打印正文后 `tx.rollback()`。

第三次，客户端按策略安排再次投递。`!` 是逻辑取反。脚本用 `!id.equals(again.getJMSMessageID())` 判断编号内容是否不同。重投标记应为 true，消息 ID 和业务 ID 都应保持一致。此时 `tx.commit()` 确认本次消费，再等半秒拿不到新消息。

| 运行输出 | 说明 |
| --- | --- |
| receive order-17:2300 | 发送已提交，首次交付到达 |
| same id, redelivered=true | 第一次消费回滚后又收到同一条 |
| committed, empty | 第二次消费提交，当前队列无下一条 |

finally 里停止内嵌代理。代理的消息 ID 识别本次消息，业务事件 ID 还能用于识别两次独立发布的同一件事。JMS 的本地事务没有自动包含外部账本数据库。

<details>
<summary>自己改　把第一次 tx.rollback() 换成 tx.commit()，第二次接收应该得到什么？</summary>

这时第一笔消费已完成，队列中没有别的消息，第二次接收等待结束后得到 null。原程序用于验证重投的判断会抛出 `IllegalStateException: retry`。还原回滚以后重新运行，应恢复三行输出。再试同一事务接收两条后一起回滚，观察这次事务中哪几条需要重新处理。

</details>

[ActiveMQ Classic 发行包](https://activemq.apache.org/components/classic/download/)　·　[消息重投](https://activemq.apache.org/components/classic/documentation/message-redelivery-and-dlq-handling)　·　[Jakarta Messaging Session](https://jakarta.ee/specifications/messaging/3.1/apidocs/jakarta.messaging/jakarta/jms/Session.html)

## 换个情况，自己判断

ActiveMQ Classic 的事务会话已提交发送。第一次接收后执行 rollback，第二次收到同一条后执行 commit。怎样理解这两次动作？

- **A**　第二次 commit 会自动再发布一条同内容的新消息
- **B**　先撤销本轮消费使它可重新投递，再确认第二轮消费
- **C**　第一次 rollback 会把之前已提交的发送一并抹掉

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 B。** 发送早已单独提交。消费侧回滚作用于当前事务中的接收，随后成功提交才完成这次消费。

**如果你选了 A**　这轮操作中只有消费。提交会完成该事务已有的动作，没有额外指定一次发送。

**如果你选了 C**　早先发送属于上一笔已经结束的事务，当前回滚不会穿回那一笔。

</details>

---

**继续动手**　[ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认](../practice/03-activemq/README.md)　·　[独立完成一道变式](../practice/03-activemq/README.md#try-d0505)

**原始资料**　[activemq.apache.org](https://activemq.apache.org/components/classic/documentation/how-does-a-queue-compare-to-a-topic)

[← Apache Kafka](kafka.md)　·　[专题目录](README.md)　·　[Apache RocketMQ →](rocketmq.md)
