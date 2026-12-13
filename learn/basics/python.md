# Python 从第一行 print 到筛选一本书

[← 上一篇](network.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](python-call.md)

[先猜结果，再一步步核对](../walk.md#walk-py)

Python 程序是一份按 Python 语法写的文本。我们让解释器读这份文本，按照里面的步骤算出一本书值多少钱，再算出整份待读书单的总价。只需 Python 3，无需安装其他库。

## 把代码保存在哪里

新建一个空文件夹，里面放 `price.py`。先将下方四行写进文件，保存。在这个文件夹里打开终端，运行 `python price.py`。如果你的电脑用 `py` 或 `python3` 启动 Python，就换成相应的命令。后续代码都接在同一文件后面，每次改好要保存，再从头运行文件。

```python
title = "小城"
price = 30
count = 2
print(title, price * count)
```

看见「小城 60」就完成了第一步。title、price、count 是变量名，分别表示书名、单价和数量。`=` 先读右边的值，再让左边这个名字指向它。Python 这里不用另外写 let 或 const。引号包住的是字符串，30 和 2 没有引号，是整数。星号做乘法。`print(...)` 是调用一个现成的函数，把括号里的值显示在终端，几项之间用逗号分开。

试把 30 改成 `"30"`。输出会变成「小城 3030」。Python 让字符串乘以一个整数时会重复文字。想把字符串还原成整数可以用 `int("30")`。先把 price 改回数字 30 再继续。

## 条件、冒号与缩进

```python
amount = price * count
if amount >= 50:
    due = amount - 5
    print("达到优惠门槛")
else:
    due = amount
print("应付", due)
```

`>=` 比较左边是否大于或等于右边，产生 True 或 False，首字母大写。if 检查这个真假值。冒号表明后面要跟一组语句。下一行向右缩进四个空格，同样深度的两行在这个条件成立时一起运行。else 和 if 左边对齐，表示不成立时走另一组。最后一行顶格，所以两条路都会打印应付。

把 count 设为 2，小计 60，输出优惠提示和应付 55。改成 1，小计 30，不出现优惠提示，输出应付 30。如果把最后一行缩进到与 else 内的 due 对齐，第一种情况会失去应付提示。Python 中缩进是语法，建议都用空格，别混用制表符。行内 `#` 后面的文字在字符串外表示注释，帮助人读代码。

## 一本书用字典，多本书用列表

```python
first = {"title": "小城", "price": 30, "read": False}
second = {"title": "远山", "price": 20, "read": True}
books = [first, second]
print(len(books))
print(books[0]["title"])
print(books[1].get("author", "未知作者"))
```

- 花括号把几对关联信息放在一起，叫**字典**。`"title"` 是键，`"小城"` 是这个键对应的值，用冒号相连。read 是是否读过，False 表示没有。
- 等号右边的方括号创建**列表**。里面的项按顺序排列。`len(books)` 取项数，得到 2。
- `books[0]` 取第一项，因为下标从 0 开始。结果是 first 指向的字典。再用 `["title"]` 按键查，得到小城。第一对方括号按位置，第二对按键。
- 字典本身提供 get 这个功能。点号后写功能名字，再用圆括号传参数，叫**调用方法**。作者字段不存在，get 返回第二项「未知作者」。用 `["author"]` 则会报 KeyError。必填数据丢失时通常应报告错误，不能用默认值掩盖。

## 不知道书有几本，怎样算出未读总价

```python
wanted = []
total = 0
for book in books:
    if not book["read"]:
        wanted.append(book["title"])
        total = total + book["price"]
print("未读", wanted, "合计", total)
```

`for book in books` 表示每次从 books 拿出一项，暂时叫它 book，执行完缩进部分再取下一项。这叫循环。not 把真假翻转。append 在列表末尾添加一项。`total = total + ...` 先用旧的 total 加本书价格，再把结果交还给 total。

| 本轮取到 | read | not 后 | wanted | total |
| --- | --- | --- | --- | ---: |
| 还没进循环 | | | 空列表 | 0 |
| 第一本小城 | False | True | 小城 | 30 |
| 第二本远山 | True | False | 小城 | 30 |

## 为什么下面一行也能算出书名列表

```python
short = [b["title"] for b in books if b["read"] is False]
print(short)
```

这是列表推导式。先从中间读 `for b in books`，每次选一本。再读右边的 if，只要 read 恰好为布尔值 False 的项。最后读左边 `b["title"]`，把符合条件的书名收进新列表。`is False` 只认这个布尔对象，前面的 not 还会把 0、空字符串等当假。数据结构可靠时两种写法在本例得到相同结果。若不确定数据类型，先验证它。

<details>
<summary>独立修改　只收录价格不超过 25 元的未读书。先保持原数据运行，再把远山改成未读。</summary>

把循环内的条件改为 `if not book["read"] and book["price"] <= 25:`。and 表示两项都成立。原数据一本也没有，总价 0。远山改成未读后留下它，合计 20。若用列表推导式，记得把价格条件也加进去。

</details>

[Python 官方教程的数字、字符串与列表](https://docs.python.org/zh-cn/3/tutorial/introduction.html)　·　[条件和循环](https://docs.python.org/zh-cn/3/tutorial/controlflow.html)　·　[列表推导式和字典](https://docs.python.org/zh-cn/3/tutorial/datastructures.html)

---

[先猜结果，再一步步核对](../walk.md#walk-py)　·　[← 上一篇](network.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](python-call.md)
