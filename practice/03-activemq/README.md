# 03　ActiveMQ Classic 让同一条 JMS 消息经历回滚与确认

[← 上一章](../02-kafka/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-rocketmq/README.md)

**验收目标**　会从连接工厂创建事务会话，区分发送提交、消费回滚与消费提交，并读懂有限重投策略。

**实测**　ActiveMQ Classic 6.4.0、Java 21。真实内嵌 BrokerService 与 Jakarta Messaging 本地事务，验证消息 ID 和重投标志。未测试独立网络节点

<details>
<summary>本章文件 · 1 份</summary>

- [Redeliver.java](Redeliver.java)

</details>

<a id="learn-d0505"></a>

**先读懂这一步**　[Apache ActiveMQ](../../learn/activemq-classic.md)

<details>
<summary>先修回顾与原始资料 · Apache ActiveMQ</summary>

**Apache ActiveMQ（Classic）**　ActiveMQ Classic 在 JMS 模型下提供队列和主题。队列把任务分配给竞争的消费者，主题让相互独立的订阅者各自收到感兴趣的消息。

[activemq.apache.org](https://activemq.apache.org/components/classic/documentation/how-does-a-queue-compare-to-a-topic)　·　[独立练习](#try-d0505)

</details>

想把一条付款交给记账程序，可以先把消息和事务跑在一个 JVM 中。这样要观察的变量只有会话边界。使用 Apache ActiveMQ **Classic** 6.4.0，下载 [官方二进制包](https://activemq.apache.org/components/classic/download/) 并核验摘要，设置 ACTIVEMQ_HOME 为解压根目录。不要把 Artemis 的目录或旧版 javax.jms 客户端混入这里的 jakarta.jms 代码。

## 运行与预期

在本章目录，用 JDK 21 的单文件启动能力运行。类路径加载发行包 lib 下的客户端、代理和 JMS 接口等 JAR。不需要启动外部 broker，也不需要 Maven。程序使用临时的非持久化代理并在 finally 中停止。

```sh
java -version
java --class-path "$ACTIVEMQ_HOME/lib/*" Redeliver.java
```

从日志中找 `receive order-17:2300`、`same id, redelivered=true`、`committed, empty` 三行。

**[Redeliver.java](Redeliver.java)**

```java
import jakarta.jms.Connection;
import jakarta.jms.MessageConsumer;
import jakarta.jms.MessageProducer;
import jakarta.jms.Queue;
import jakarta.jms.Session;
import jakarta.jms.TextMessage;
import org.apache.activemq.ActiveMQConnectionFactory;
import org.apache.activemq.broker.BrokerService;

class Redeliver {
    public static void main(String[] args) throws Exception {
        BrokerService broker = new BrokerService();
        broker.setBrokerName("booklab");
        broker.setPersistent(false);
        broker.setUseJmx(false);
        broker.start();
        broker.waitUntilStarted();
        try {
            var factory = new ActiveMQConnectionFactory("vm://booklab?create=false");
            factory.getRedeliveryPolicy().setInitialRedeliveryDelay(100);
            factory.getRedeliveryPolicy().setMaximumRedeliveries(2);
            try (Connection link = factory.createConnection()) {
                link.start();
                try (Session tx = link.createSession(true, Session.SESSION_TRANSACTED)) {
                    Queue q = tx.createQueue("orders.paid");
                    MessageProducer out = tx.createProducer(q);
                    MessageConsumer in = tx.createConsumer(q);
                    TextMessage paid = tx.createTextMessage("order-17:2300");
                    paid.setStringProperty("eventId", "paid-17");
                    out.send(paid);
                    tx.commit();

                    TextMessage first = (TextMessage) in.receive(3000);
                    if (first == null || first.getJMSRedelivered())
                        throw new IllegalStateException("first delivery");
                    String id = first.getJMSMessageID();
                    System.out.println("receive " + first.getText());
                    tx.rollback();

                    TextMessage again = (TextMessage) in.receive(3000);
                    if (again == null || !again.getJMSRedelivered()
                            || !id.equals(again.getJMSMessageID())
                            || !"paid-17".equals(again.getStringProperty("eventId")))
                        throw new IllegalStateException("retry");
                    System.out.println("same id, redelivered=" + again.getJMSRedelivered());
                    tx.commit();
                    if (in.receive(500) != null) throw new IllegalStateException("not empty");
                    System.out.println("committed, empty");
                }
            }
        } finally {
            broker.stop();
            broker.waitUntilStopped();
        }
    }
}
```

## 画出三笔本地事务

| 所在段 | 调用 | 对队列有什么影响 |
| --- | --- | --- |
| 发消息 | send → commit | 发送在提交后生效 |
| 第一次取 | receive → rollback | 撤销这笔消费，触发重新投递 |
| 第二次取 | receive → commit | 这笔消费完成，再等半秒没有下一条 |

1. `vm://booklab?create=false` 在同一进程内连接明确命名的 broker，避免拼错名字时悄悄新建另一个。连接启动后才开始分发给消费者。`receive(3000)` 有上限，可避免错误配置时永远挂起。
2. 使用事务 Session 时，提交或回滚作用于这段会话事务内的发送和接收，不能靠逐条手动 ACK 把同一事务拆开。示例分三段，若把第一次发送也留在未提交事务里，就可能一直收不到。
3. JMSMessageID 便于识别这一次代理投递。业务事件 ID 是生产者写入的稳定属性，跨重复发布时依然应该相同。两种 ID 解决的问题不同。
4. 客户端设置第一次重投前等待 100 毫秒和最多两次重投。超出策略的消息如何转入死信目的地还取决于 broker 配置。这段代码的事务只覆盖 JMS，没有自动把外部数据库事务一起提交。

## 自己制造一次批次回滚

发送事件 17 和 18 并提交。在同一消费事务内接收两次，第二条处理失败后回滚。收集下一轮两个业务 ID，检查两条是否都受到影响。若业务要求独立确认，缩小事务批次。不要让某条坏消息无限阻塞健康消息。对于必须跨重启保留的任务，再在独立环境配置持久化并实测恢复。

[嵌入代理](https://activemq.apache.org/components/classic/documentation/how-do-i-embed-a-broker-inside-a-connection) · [重投策略](https://activemq.apache.org/components/classic/documentation/redelivery-policy) · [失败与死信队列](https://activemq.apache.org/components/classic/documentation/message-redelivery-and-dlq-handling)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0505"></a>

### Apache ActiveMQ（Classic）

ActiveMQ 的事务会话连续接收两条消息后回滚。第二次交付如何识别，什么时候队列才为空？

<details>
<summary>核对做法与结果</summary>

把发送提交、接收回滚、重新接收并提交画成三段。比较 JMSMessageID 和重投标记。一次回滚覆盖该会话本轮未提交的消费，最后用有时限的 receive 确认没有剩余消息。

[回看讲解](#learn-d0505)

</details>

---

[← 上一章](../02-kafka/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-03)　·　[下一章 →](../04-rocketmq/README.md)
