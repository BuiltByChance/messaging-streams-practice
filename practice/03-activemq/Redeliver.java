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
