# SQL 从三行书目开始，查、连、算，再撤销一次修改

[← 上一篇](python-env.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](ops.md)

[先猜结果，再一步步核对](../walk.md#walk-rollback)

图书馆有三本书，每本书有一个编号、一段标题和一个库存数。还想记录每次借出几本。若把「第一次借出」「第二次借出」做成固定列，很快就会碰到有人借第三次、第四次。这里用两张表。一张表每行代表一种书，另一张表每行代表一笔借阅。

SQL 是用来和关系数据库描述数据及其操作的语言。表有固定的一组列，行是每一条记录。不同数据库的具体语法有差异。我们先用 Python 自带的 SQLite 做内存实验，再进入各产品的配套工程。

## 先把两张表写在纸上

**books 书目表**

| id | title | stock |
| ---: | --- | ---: |
| 1 | Web | 2 |
| 2 | Go | 0 |
| 3 | 数据 | 4 |

**loans 借阅表**

| id | book_id | qty |
| ---: | ---: | ---: |
| 101 | 1 | 2 |
| 102 | 1 | 1 |
| 103 | 2 | 1 |

book_id 指向书目中的 id。第一条借阅的编号是 101，借的是编号为 1 的书，两本。库存表示当前还剩几本。借阅表中保存的是这里给出的历史记录，直接拿当前库存再减一遍历史借出量会重复计算。

## 用一个能反复运行的空数据库

新建 `shelf.py`，写入第一段。后面所有 Python 代码块都按顺序追加到同一个文件末尾，每追加一段就保存并运行 `python shelf.py`。每次运行从头建一份练习数据，不会修改已有数据库。

```python
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys = ON")
db.executescript("""
CREATE TABLE books (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  stock INTEGER NOT NULL CHECK (stock >= 0)
);
CREATE TABLE loans (
  id INTEGER PRIMARY KEY,
  book_id INTEGER NOT NULL REFERENCES books(id),
  qty INTEGER NOT NULL CHECK (qty > 0)
);
INSERT INTO books (id, title, stock) VALUES
  (1, 'Web', 2), (2, 'Go', 0), (3, '数据', 4);
INSERT INTO loans (id, book_id, qty) VALUES
  (101, 1, 2), (102, 1, 1), (103, 2, 1);
""")
db.commit()
print("准备完成")
```

第一行导入 SQLite 工具。`":memory:"` 建立只属于这次连接的内存数据库。PRAGMA 这一行在这个 SQLite 连接启用外键约束。三个双引号包住多行 Python 字符串。executescript 把里面多条 SQL 交给数据库执行。先判断一行属于 Python 还是 SQL，再读它的标点。

| 写法 | 这张表里具体约定了什么 |
| --- | --- |
| `CREATE TABLE books ( … )` | 建表，括号里的几项用逗号分隔 |
| `INTEGER` 与 `TEXT` | 这里分别用来保存整数和文字。不同数据库检查类型的严格程度有差别 |
| `PRIMARY KEY` | 主键，用来唯一标识行。两本书不能都用编号 1 |
| `NOT NULL` | 不接受缺失值 NULL。数字 0 仍然是一个值 |
| `CHECK (stock >= 0)` | 约束库存不允许为负 |
| `REFERENCES books(id)` | 外键，借阅的 book_id 必须能找到对应的书目 |
| `INSERT INTO … VALUES …` | 向指定列插入对应数据，一对值括号代表一行 |

## 只取自己需要的列和行

```python
rows = db.execute("""
SELECT title, stock
FROM books
WHERE stock > ?
ORDER BY stock DESC, id ASC
""", (0,)).fetchall()
print(rows)
```

从 FROM 开始读会比较直观。先到 books 表。WHERE 只保留库存大于给定数值的行。SELECT 决定结果里只看标题和库存。ORDER BY 说明先按库存从高到低，相同库存再按编号从小到大。没有排序条件时不要依赖碰巧出现的顺序。

问号是 SQLite 这套接口的参数占位。给 execute 的第二项 `(0,)` 是只有一个成员的 Python 元组。末尾逗号让它区别于单纯包住 0 的括号。把值单独作为参数交给驱动，不要拼到 SQL 里。fetchall 取回所有结果，当前应打印 `[('数据', 4), ('Web', 2)]`。试把条件的 > 换为 >=，Go 的 0 也会出现。

## 两张表怎样连起来

```python
for row in db.execute("""
SELECT b.id, b.title, l.id, l.qty
FROM books AS b
LEFT JOIN loans AS l ON l.book_id = b.id
ORDER BY b.id, l.id
"""):
    print(row)
```

AS 给表起本次查询中较短的名字。b.id 是书号，l.id 是借阅编号。ON 规定两边的书号相等时配成一行。LEFT JOIN 要保留左边所有书。逐行配对后得到以下四行。

```text
(1, 'Web', 101, 2)
(1, 'Web', 102, 1)
(2, 'Go', 103, 1)
(3, '数据', None, None)
```

Web 对应两笔借阅，所以会出现两次。第三本找不到匹配记录，右边补 SQL 的 NULL，在 Python 中读出来是 None。改成普通 JOIN，再运行，最后那行就不见了。要判断缺失通常写 `IS NULL`。不要把缺失当作数字零。

## 把明细合并成每本书一行

```python
for row in db.execute("""
SELECT b.title, COUNT(l.id), COALESCE(SUM(l.qty), 0)
FROM books AS b
LEFT JOIN loans AS l ON l.book_id = b.id
GROUP BY b.id, b.title
ORDER BY b.id
"""):
    print(row)
```

GROUP BY 按书号和标题把刚才的明细分组。`COUNT(l.id)` 数右边真实存在的借阅编号，`SUM(l.qty)` 把数量相加。COALESCE 取第一个非 NULL 的值。没有借阅时，为这份报表把空的合计显示为 0。

Web 这一组有两笔共三本，Go 有一笔一本，数据有零笔零本。把 COUNT(l.id) 换成 COUNT(*) 试试。最后一组会变成 1，因为左连接保留了一行，哪怕借阅编号是空。数「连接后的行」和数「借阅记录」必须先说清楚。

## 最后试一次能撤销的修改

```python
db.execute("BEGIN")
changed = db.execute(
    "UPDATE books SET stock = stock - ? WHERE id = ? AND stock >= ?",
    (1, 1, 1)
)
print("影响行数", changed.rowcount)
print("事务内", db.execute("SELECT stock FROM books WHERE id=1").fetchone())
db.rollback()
print("撤销后", db.execute("SELECT stock FROM books WHERE id=1").fetchone())
db.close()
```

BEGIN 开始一段要作为整体处理的工作，称为事务。UPDATE 修改指定行。三个问号依次是扣几本、哪本书、至少要有几本。AND 表示两个条件同时成立。当前记录从 2 变成 1，影响一行。fetchone 只取一行，看到 `(1,)`。rollback 取消尚未提交的修改，重新读取变回 `(2,)`。如果改用 commit，就表示提交这批修改。不过内存数据库仍会在这次连接结束后消失。

<details>
<summary>自测　把参数换成 (3, 1, 3)，影响行数是多少？是否足够判断这本书不存在？</summary>

库存 2 小于 3，该行不满足条件，影响 0 行。换成一个根本不存在的书号也可能影响 0 行。要区分原因，还要按书号核对是否有这条记录，并在需要一致结果时按相应数据库的事务与并发规则处理。查询实际结果和判断业务原因是两步。

</details>

[SQLite 的 Python 接口](https://docs.python.org/3/library/sqlite3.html)　·　[SQLite 查询语义](https://sqlite.org/lang_select.html)　·　[PostgreSQL 连接表教程](https://www.postgresql.org/docs/current/tutorial-join.html)　·　[聚合教程](https://www.postgresql.org/docs/current/tutorial-agg.html)

---

[先猜结果，再一步步核对](../walk.md#walk-rollback)　·　[← 上一篇](python-env.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](ops.md)
