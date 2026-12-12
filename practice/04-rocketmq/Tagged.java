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
