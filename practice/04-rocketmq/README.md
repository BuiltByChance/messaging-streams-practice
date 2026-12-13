# 04　RocketMQ 让记账组只收到 Paid 标签

[← 上一章](../03-activemq/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)

**验收目标**　能把 Topic、Tag、Key 和消费组分开设计，定位路由与订阅错误，判断「发送成功」的范围。

**实测**　RocketMQ 5.5.1 NameServer 与 Broker 进程、同一发行包的 Java Remoting 客户端、JDK 17。建 Topic，发送两种 Tag，验证订阅

<details>
<summary>本章文件 · 2 份</summary>

- [broker.conf](broker.conf)
- [Tagged.java](Tagged.java)

</details>

<a id="learn-d0506"></a>

**先读懂这一步**　[Apache RocketMQ](../../learn/rocketmq.md)

<details>
<summary>先修回顾与原始资料 · Apache RocketMQ</summary>

**Apache RocketMQ**　RocketMQ 的顺序消息通过消息组划定先进先出的范围。生产端要保证同一生产者按顺序发送，消费端也要按序处理，才能保留业务顺序。

[rocketmq.apache.org](https://rocketmq.apache.org/docs/featureBehavior/03fifomessage/)　·　[独立练习](#try-d0506)

</details>

| 设计项 | 实验值 | 用途 |
| --- | --- | --- |
| Topic | OrderLab | 聚合订单领域的消息 |
| Tag | Paid 或 Cancelled | 同一主题中筛选关心的类别 |
| Key | 本次随机编号加业务后缀 | 关联业务与排查，不能自动排除重复 |
| Consumer group | books_ 加本次编号 | 同一消费逻辑共享进度，本次新组独立读取 |

## 边界与启动

下载 [RocketMQ 5.5.1 二进制包](https://rocketmq.apache.org/download/)，核验摘要并解压，准备 JDK 17。本章用该包内的传统 Java Remoting 客户端直连 broker，不依赖 gRPC Proxy。NameServer 提供路由信息，真正的消息在 broker 上。本地脚本可能监听所有接口，**只在网络完全隔离、只有回环接口的临时 Linux 环境**运行，使用全新用户目录和测试数据。各终端都在本章目录并把 ROCKETMQ_HOME、JAVA_HOME 设为对应安装路径。发行包启动脚本默认堆较大，实验用以下参数缩小。

```sh
export PATH="$JAVA_HOME/bin:$PATH"
export NAMESRV_ADDR=127.0.0.1:9876
export JAVA_OPT_EXT="-Xms256m -Xmx512m -XX:ActiveProcessorCount=2"
```

1. 终端一运行 `sh "$ROCKETMQ_HOME/bin/mqnamesrv"`，等到 Name Server boot success。
2. 终端二运行 `sh "$ROCKETMQ_HOME/bin/mqbroker" -n 127.0.0.1:9876 -c "$PWD/broker.conf"`。等到 lab-a 注册并显示启动成功。这里只演示一个异步刷盘节点，不能据发送结果推断断电后一定可恢复。

**[broker.conf](broker.conf)**

```nginx
brokerClusterName=DefaultCluster
brokerName=lab-a
brokerId=0
brokerIP1=127.0.0.1
listenPort=10911
brokerRole=ASYNC_MASTER
flushDiskType=ASYNC_FLUSH
autoCreateTopicEnable=false
autoCreateSubscriptionGroup=true
mappedFileSizeCommitLog=16777216
mappedFileSizeConsumeQueue=300000
```

3. 终端三按下列命令为本次 broker 创建一个读队列和一个写队列的主题，随后运行单文件客户端。

```sh
sh "$ROCKETMQ_HOME/bin/mqadmin" updateTopic -n 127.0.0.1:9876 \
  -b 127.0.0.1:10911 -t OrderLab -r 1 -w 1
java -XX:ActiveProcessorCount=2 --class-path "$ROCKETMQ_HOME/lib/*" Tagged.java
```

**[Tagged.java](Tagged.java)**

```java
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import org.apache.rocketmq.client.consumer.DefaultMQPushConsumer;
import org.apache.rocketmq.client.consumer.listener.*;
import org.apache.rocketmq.client.producer.*;
import org.apache.rocketmq.common.consumer.ConsumeFromWhere;
import org.apache.rocketmq.common.message.Message;

class Tagged {
    static final String NS = "127.0.0.1:9876";
    static final String TOPIC = "OrderLab";

    static void send(DefaultMQProducer p, String tag, String key) throws Exception {
        Message m = new Message(TOPIC, tag, key, key.getBytes(StandardCharsets.UTF_8));
        SendResult r = p.send(m, 10000);
        if (r.getSendStatus() != SendStatus.SEND_OK)
            throw new IllegalStateException(r.toString());
        System.out.println("sent " + tag + " " + key);
    }

    public static void main(String[] args) throws Exception {
        String run = UUID.randomUUID().toString().replace("-", "");
        String paid = run + "-paid";
        String cancel = run + "-cancel";
        Set<String> seen = ConcurrentHashMap.newKeySet();
        CountDownLatch ready = new CountDownLatch(1);
        var producer = new DefaultMQProducer("writer_" + run);
        var consumer = new DefaultMQPushConsumer("books_" + run);
        producer.setNamesrvAddr(NS);
        consumer.setNamesrvAddr(NS);
        consumer.setConsumeFromWhere(ConsumeFromWhere.CONSUME_FROM_FIRST_OFFSET);
        consumer.setConsumeThreadMin(1);
        consumer.setConsumeThreadMax(2);
        consumer.subscribe(TOPIC, "Paid");
        consumer.registerMessageListener((MessageListenerConcurrently) (batch, context) -> {
            for (var m : batch) {
                if (m.getKeys().startsWith(run)) {
                    seen.add(m.getKeys());
                    if (paid.equals(m.getKeys())) ready.countDown();
                }
            }
            return ConsumeConcurrentlyStatus.CONSUME_SUCCESS;
        });
        try {
            producer.start();
            send(producer, "Cancelled", cancel);
            send(producer, "Paid", paid);
            consumer.start();
            if (!ready.await(40, TimeUnit.SECONDS)) throw new TimeoutException("no Paid event");
            Thread.sleep(1200);  // 短暂观察窗口，便于检查不符合条件的消息
            if (!seen.equals(Set.of(paid))) throw new IllegalStateException(seen.toString());
            System.out.println("Paid received, Cancelled observed=" + seen.contains(cancel));
        } finally {
            consumer.shutdown();
            producer.shutdown();
        }
    }
}
```

## 从回执到消费结果

先发 Cancelled、再发 Paid，记录发送状态。消费者随后才启动。新组从最早可用位置读取，订阅表达式只选 Paid。回调可能并发进入，用线程安全集合记录本次键。等待约定事件，短暂观察后验证集合中只有一项。末行应为 `Paid received, Cancelled observed=false`。这验证的是本次有限观测窗口，不能证明整个系统永远不会重复投递。实际消费者应在业务提交成功后返回成功状态，暂时失败要按策略重试。

- 报找不到路由时，先用 `sh "$ROCKETMQ_HOME/bin/mqadmin" topicRoute -n 127.0.0.1:9876 -t OrderLab` 核对 broker 地址和队列数。NameServer 可达还不够，消费者也得能访问 broker 公布的地址。
- 发送成功却超时，依次核对 Tag 大小写、同组订阅是否一致、组进度和新建组的起读位置。正式系统的消费组名称要稳定，不能每次重启都生成新组。
- 练习结束后，在各自的独立服务终端停止这两个进程，等待正常退出。只在专用实验环境中操作。

## 改写题

将表达式改为 `Paid || Cancelled`。把等待条件改成收到**两个不同的业务键**，更新集合断言。用 `if (seen.add(key))` 再计数，避免收到两次同一个键就误判为成功。再尝试把两个订阅逻辑放到两个不同的消费组，各自核对收到的键。

[本地运行](https://rocketmq.apache.org/docs/quickStart/01quickstart/) · [管理工具](https://rocketmq.apache.org/docs/deploymentOperations/02admintool/) · [发送客户端](https://rocketmq.apache.org/docs/4.x/producer/02message1/) · [Push 消费者](https://rocketmq.apache.org/docs/4.x/consumer/02push/) · [消息过滤](https://rocketmq.apache.org/docs/featureBehavior/07messagefilter/) · [消费重试](https://rocketmq.apache.org/docs/featureBehavior/10consumerretrypolicy/)

## 分项练习

先合上示例，完成下列改写或推演，再展开核对。每次保留一份能证明结果的记录，例如测试输出、前后对照或时序图。

<a id="try-d0506"></a>

### Apache RocketMQ

让 RocketMQ 另一个消费组同时订阅 Paid 和 Cancelled，保持原组只看 Paid。

<details>
<summary>核对做法与结果</summary>

先确认 Topic 路由与两个组的订阅，再在两组都准备好后发送新事件。原组只处理支付，另一组两类都能收到。用 Key 关联业务记录，发送回执不能证明消费完成。

[回看讲解](#learn-d0506)

</details>

---

[← 上一章](../03-activemq/README.md)　·　[从零学](../../learn/README.md)　·　[专题首页](../../README.md)　·　[按词找练习](../index.md)　·　[本章自测](../quiz.md#quiz-04)
