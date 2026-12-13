# 消息队列，先让收银台把一件待办交给记账员

[专题首页](../README.md)　·　[从头学](README.md)　·　[配套实作](../practice/01-rabbitmq/README.md)　·　[独立练习](../practice/01-rabbitmq/README.md#try-d0501)

**第一次读代码**　[基础课](basics/README.md)　·　[术语和符号](basics/symbols.md)　·　[Python 变量、缩进、列表、字典和循环](basics/python.md)　·　[Python 函数、导入、多个返回值和异常](basics/python-call.md)　·　[类、对象、虚拟环境和依赖安装](basics/python-env.md)　·　[从本机地址到 HTTP 请求与 JSON 响应](basics/network.md)

顾客付款成功，收银台接下来要开票、记账、更新销量。假如收银台必须逐一等到所有后台工作完成，记账程序暂停一分钟，柜台也要停一分钟。一种做法是把「订单 17 已支付 2300 分」整理成一条消息，交给中间的服务暂时保管，记账程序有能力时再来处理。

## 先用三个角色把过程说完整

产生并发出消息的一方叫生产者。接收并保存待处理消息的服务叫消息代理，也常用英文 broker。代理里的队列用来管理等待交付的消息。真正读取并完成工作的一方叫消费者。**确认**就是一方通知另一方，某一步已经完成。最需要说清楚的是哪一步。

下面用 Python 内存队列模拟一次失败与重投，不用安装服务。新建 `pending.py`，运行 `python pending.py`。

```python
from collections import deque

waiting = deque()
waiting.append({"id": "paid-17", "cents": 2300})
done = set()
total = 0

for attempt in [1, 2]:
    event = waiting.popleft()
    print("received", attempt, event["id"])
    if event["id"] not in done:
        total += event["cents"]
        done.add(event["id"])
    if attempt == 1:
        waiting.appendleft(event)
        print("no ack")
    else:
        print("ack")
    print(total, len(waiting))
```

`deque` 是两端都能增加、取出元素的队列。`append` 从右端入队，`popleft` 从左端拿走最早的元素。消息是字典，id 标识同一件事，cents 是整数分。`set()` 建立一个空集合，`add` 把已经处理过的编号加入集合。`not in` 用来判断是否首次处理。

第一轮拿到消息，集合还空，记入 2300。假设确认没送到，程序手工用 `appendleft` 把同一件事放回队首。第二轮编号已经在集合里，跳过加钱，确认后队列为空。屏幕依次显示 `2300 1` 和 `2300 0`。本模型用程序自己把消息放回去，真实代理可以管理已交付而尚未确认的消息。

## 移走一个判断看看后果

把从 if 到 done.add 的三行改成只有一行 `total += event["cents"]`，缩进与原 if 对齐。消息仍然只产生了一次，第二次投递后却累计 4600。再反过来，假如刚取走就告诉代理「完成」，之后程序还来不及记账就退出，代理又可能认为工作已经结束。两个错误恰好相反。

| 时刻 | 出故障之后可能发生什么 | 需要的设计 |
| --- | --- | --- |
| 发出后没拿到发布结果 | 发布者可能再发一次 | 每次都用同一个业务事件编号 |
| 已收到，还没记账 | 任务需要重新交付 | 没确认的消息能恢复 |
| 已记账，没回确认 | 再次投递会重复处理 | 重复执行时业务结果保持一次 |
| 已确认 | 这次交付可结束 | 之前的业务结果必须已经可靠保存 |

多次处理同一请求，业务效果和一次相同，这个性质叫**幂等**。内存集合只在这次程序运行期间有效。若程序重启，集合就丢了。实际记账要把见过的事件编号和本次金额修改放到可靠存储里的同一笔事务。下一篇用 SQLite 练这一步。

## 队列能帮到哪里

如果一秒来了 100 张订单，记账员每秒只能处理 80 张，连续 10 秒会多积 200 张。队列能缓冲这段高峰。若此后仍然每秒都来 100 张，积压会继续增长。应该同时观察新消息速度、处理速度、积压量和最老一条等待多久。多个消费者一起工作时，完成顺序也可能与入队顺序不同。

<details>
<summary>独立题　高峰后变为每秒新来 60 条，消费者仍每秒处理 80 条，多久能清掉 200 条？</summary>

每秒能额外清理 20 条，所以需要约 10 秒。若有消息一直失败、反复重试，真正完成的速度还会下降。应该限制重试，记录失败原因，将超过策略的消息送到专门的失败处理位置，并保留业务编号，方便纠正后重放。

</details>

[工作队列与手动确认](https://www.rabbitmq.com/tutorials/tutorial-two-python)　·　[发布者确认与消费者确认](https://www.rabbitmq.com/docs/confirms)

## 换个情况，自己判断

收银台已经成功把付款消息交给队列，记账程序暂时没有启动。能向商家确认到哪一步？

- **A**　只确认了消息被接收
- **B**　账本里已经出现同金额记录
- **C**　没有消费者在线就一定无法接收任何消息

<details>
<summary>选好了，再看每种说法的理由</summary>

**选 A。** 发布与消费在不同时间发生。队列能让工作等待，消息被接收与账本已更新需要不同的证据。

**如果你选了 B**　记账程序还没运行，缺少业务写入成功的证据。

**如果你选了 C**　本例队列可以保存待处理消息。消费者稍后再来取是采用队列的用途之一。

</details>

---

**继续动手**　[RabbitMQ 在记账之后、确认之前断开](../practice/01-rabbitmq/README.md)　·　[独立完成一道变式](../practice/01-rabbitmq/README.md#try-d0501)

**原始资料**　[rabbitmq.com](https://www.rabbitmq.com/tutorials/tutorial-two-python)

[专题目录](README.md)　·　[RabbitMQ →](rabbitmq.md)
