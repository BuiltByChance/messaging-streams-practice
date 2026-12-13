# 改错挑战 · 入账完成后确认丢失，重投会不会再加一笔

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)

**目标**　把事件去重和业务更新放入同一事务，在提交前后分别制造失败并验证恢复结果。

**实测**　Python 3.13。已验证初始实现触发失败，参考实现通过同一套 4 项检查。

## 先复现失败

工作目录 `practice/challenge`。运行环境为 Python 3.10+ 标准库。初始文件特意保留了问题，第一次出现失败属于预期。只改 [work.py](work.py)，保留 [检查程序](check.py) 作为对照。

订单 17 付款 2300 分，服务端已提交，但在向消息系统确认前退出。重启后同一事件又被收到，接着订单 18 付款 900 分。检查程序用一份内存 SQLite 数据库保留业务状态，重复调用处理函数来模拟投递。

输入是已经校验的付款事件。事件号全局唯一且同号含义不变，金额为正整数分。检查程序提供回调 `hook(phase)`，被调用时可人为中断。真实 broker 的确认、消费位置、重投策略分别参阅各章。

```sh
python check.py
```

修好后用 `python check.py --answer` 对照。Windows 也可用 `py -3` 代替 python。

## 写下预测后再改

1. 对首次接收的事件插入 `received` 并增加 `balance` 中唯一账户的金额。在两项写入后且提交前调用 `hook("before_commit")`。让异常正常传播，事务要整体回滚。
2. 首次成功提交之后调用 `hook("before_ack")`，这里抛错便没有返回确认，但已提交的金额仍在。对已处理的事件也允许再次走到这一确认位置。
3. 若处理结束，首次返回 `"applied"`，重复返回 `"duplicate"`。用两个相同金额、不同事件号的输入排除「按金额去重」做法。

**[work.py](work.py)**

```python
def consume(db, event_id, cents, hook):
    with db:
        db.execute("UPDATE balance SET total=total+?", (cents,))
        hook("before_commit")
    hook("before_ack")
    return "applied"
```

## 对照答案

<details>
<summary>先尝试自己修好，再展开看原因和参考代码</summary>

把事件号作为主键，使用明确的冲突目标，只忽略该编号的重复插入。检查插入行数后再决定是否记账。两项写入在一个连接的一次事务内。确认点位于成功提交之后，因此提交前失败可重试，提交后重投也不会再加钱。外部邮件或其他服务的写入需要另外安排可靠投递和幂等，不能靠本地数据库回滚它们。

**[answer.py](answer.py)**

```python
def consume(db, event_id, cents, hook):
    with db:
        added = db.execute(
            "INSERT INTO received(id) VALUES(?) ON CONFLICT(id) DO NOTHING",
            (event_id,),
        ).rowcount == 1
        if added:
            db.execute("UPDATE balance SET total=total+?", (cents,))
            hook("before_commit")
    hook("before_ack")
    return "applied" if added else "duplicate"
```

</details>

## 再加一条测试

把 hook 改成只有第一次到达确认点才抛错，随后在一次循环中投递 20 次原事件。记录投递次数、已处理事件数和余额三列。再考虑同一事件号却携带不同金额的异常该如何隔离和核对。

[RabbitMQ 消费确认](https://www.rabbitmq.com/docs/confirms)　·　[SQLite 冲突目标](https://www.sqlite.org/lang_upsert.html)

**回到对应章节**　[01-rabbitmq](../01-rabbitmq/README.md)　·　[02-kafka](../02-kafka/README.md)　·　[03-activemq](../03-activemq/README.md)　·　[04-rocketmq](../04-rocketmq/README.md)

---

**全部文件**　[answer.py](answer.py)　·　[check.py](check.py)　·　[work.py](work.py)

[专题首页](../../README.md)　·　[技术索引](../index.md)　·　[闭卷自测](../quiz.md)
