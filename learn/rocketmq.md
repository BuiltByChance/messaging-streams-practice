# Apache RocketMQ 发两类订单消息，让记账程序只拿到已付款

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/04-rocketmq/README.md)　·　[独立练习](../practice/04-rocketmq/README.md#try-d0506)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Java 从文件、类、方法到对象](basics/java.md)　·　[Java 集合、泛型、异常与接口](basics/java-values.md)　·　[包名、类路径、JAR 和 Maven](basics/maven.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

**需要时回看**　[消息队列](message-queue.md)　·　[事件流](event-stream.md)

订单系统把取消和付款都发给消息服务。记账程序只关心付款，审计程序两种都要。应该给每种消息新建一个服务吗？先把「发到哪一类」「这是什么事件」「这是哪一笔」「谁负责处理」分开，就能看清程序里的四个名字。

| 问题 | 名称 | 配套实验的值 |
| --- | --- | --- |
| 消息归在哪一批 | Topic，主题 | OrderLab |
| 属于哪种业务类别 | Tag，标签 | Paid、Cancelled |
| 用什么标识查这一笔 | Key，消息键 | 本轮编号加事件后缀 |
| 谁一起分摊同一种处理任务 | Consumer Group，消费组 | books_ 加本轮编号 |

同组消费者应当对订阅条件有一致约定。不同组可以按各自的进度和筛选条件读取。Key 可以帮助定位业务消息，不能单靠设置了 Key 就保证永远不会重复记账。

## 本机运行前，分清三个终端

配套 04-rocketmq 采用 RocketMQ 5.5.1 发行包中的 Java Remoting 客户端，JDK 17。版本很重要，有些新客户端示例会经过额外的 Proxy。本章按配套方式直连 broker。启动脚本可能监听所有接口，只在网络隔离、仅有本地回环的临时 Linux 环境中进行。没有这种环境时先按下方输出推演。

1. 终端一启动 NameServer，它记录「这个主题有哪些队列，在哪个 broker」。客户端先向它取得路由信息。`127.0.0.1:9876` 就是这个问路地址。
2. 终端二使用 broker.conf 启动 Broker。它负责真正保存、投递消息并登记自己的地址。只有 NameServer 启动成功，还不能收发消息。
3. 终端三用 `mqadmin updateTopic` 在本次空白实验节点创建 OrderLab。`-r 1 -w 1` 指定读、写队列数。再用 `java --class-path ... Tagged.java` 执行配套客户端。完整命令在实作里，输入前检查 JAVA_HOME、ROCKETMQ_HOME 和工作目录。

## 发送一条消息需要什么

找到 Tagged.java 里的 `send` 函数。它接收一个生产者 p 和两个字符串 tag、key。

```java
Message m = new Message(TOPIC, tag, key, key.getBytes(StandardCharsets.UTF_8));
SendResult r = p.send(m, 10000);
if (r.getSendStatus() != SendStatus.SEND_OK)
    throw new IllegalStateException(r.toString());
```

new 创建消息对象，四个参数依次给出主题、标签、消息键和内容。本例让正文与键用同一段文字，`getBytes` 按 UTF-8 把字符串编码成字节。实际订单可在正文中发送有明确版本和字段的业务数据。`p.send` 等待发送结果，10000 是以毫秒计的超时时间。`!=` 读作不等于。若回执状态不等于指定的成功值，throw 抛出异常停止正常路径。

本次配置只演示单节点异步刷盘。发送成功说明本次发布得到相应的代理回执，消费者是否完成、故障后是否能恢复要另外验证。

## 消费者是怎样等到消息的

```java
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
```

第一行订阅一个主题内的 Paid 类型。注册的监听函数会在收到消息时被客户端调用。`(batch, context) -> { ... }` 左侧是收到的一批消息和处理上下文，右侧是要执行的动作。外面的类型写法指定了要使用的并发消息监听接口。

`for (var m : batch)` 每次取一条消息，var 让 Java 根据实际类型推断变量类型。`startsWith(run)` 只记录属于这轮实验的键。`seen` 是可以安全应对多个回调同时写入的集合，重复值只保留一次。`ready` 是一个初始值为 1 的 CountDownLatch，主程序在等待计数降为零。回调遇到本轮已付款消息就调用 `countDown()`。

主线程先让生产者发送 Cancelled、Paid，再启动消费者。测试每次用一个新组并从最早可用位置开始，这样能看见启动前的消息。正式服务通常要用稳定组名，避免重启时丢掉原本的进度。主程序最多等 40 秒，短暂观察后检查集合，最后关闭客户端。预期两条 sent，末行 `Paid received, Cancelled observed=false`。这行只能证明此次观察中没有记录到 Cancelled。若标签大小写写错，可能表现为发送成功但一直等不到。

## 动手把审计订阅也做出来

假设要同时接收两种类型。先把订阅表达式换成 `"Paid || Cancelled"`，中间两根竖线表示任一种都可以。把等待计数改为 2，原来只在 Paid 到来时减一的部分也要一起调整。用下面的代码替代 for 循环中的 if。

```java
String key = m.getKeys();
if ((paid.equals(key) || cancel.equals(key)) && seen.add(key)) {
    ready.countDown();
}
```

`&&` 表示左右都为真。先检查键属于本次期望的两种之一，再尝试加入集合。`add` 在全新加入时返回 true，遇到重复时返回 false。这样同一个付款消息重复两次也无法提前满足「收到两种」的条件。最后将期望集合改成 `Set.of(paid, cancel)`，相应调整输出。

<details>
<summary>为什么看到了两条发送成功，消费者却仍可能超时？</summary>

检查主题名和标签大小写，再查 NameServer 返回的 broker 地址能否到达、消费组起始位置与已有进度、等待条件是否要求了永远收不到的消息。回调里的成功返回值应该放在业务动作真正完成后。临时失败需要按产品规则触发重试，永久失败需要可查询的处置记录。

</details>

[RocketMQ 消息过滤](https://rocketmq.apache.org/docs/featureBehavior/07messagefilter/)　·　[Push 消费者](https://rocketmq.apache.org/docs/4.x/consumer/02push/)　·　[消费重试](https://rocketmq.apache.org/docs/featureBehavior/10consumerretrypolicy/)

## 换个情况，自己判断

RocketMQ 的 OrderLab 中有 Paid 和 Cancelled 两种标签。记账只收 Paid，审计要收两种。哪种安排合适？

- **A**　给所有消息都使用相同 Key，就能令两个程序只收到自己需要的类别
- **B**　把两个程序放进同一个组，各自设置冲突的订阅条件
- **C**　让记账和审计使用独立消费组，各自设定一致的组内订阅条件

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 C。** 两个用途各有自己的处理进度。同一主题能按标签筛选，不同组可表达不同需要。

**如果你选了 A**　Key 有助于定位具体业务消息。这里用于区分类别和订阅的是 Tag。

**如果你选了 B**　同组通常协作分摊一类任务，订阅应保持一致。这里要求两种用途能各自获得需要的记录。

</details>

---

**继续动手**　[RocketMQ 让记账组只收到 Paid 标签](../practice/04-rocketmq/README.md)　·　[独立完成一道变式](../practice/04-rocketmq/README.md#try-d0506)

**原始资料**　[rocketmq.apache.org](https://rocketmq.apache.org/docs/featureBehavior/03fifomessage/)

[← Apache ActiveMQ](activemq-classic.md)　·　[专题目录](README.md)
