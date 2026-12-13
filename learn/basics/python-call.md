# 一行 Python 调用为什么能接住三个值

[← 上一篇](python.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](python-env.md)

[先猜结果，再一步步核对](../walk.md#walk-unpack)

在接口练习中你会遇到 `_, h, book = request("GET", path)`。先把网络完全拿掉。在一个新文件 `practice_call.py` 写下一个返回相同形状数据的函数，运行 `python practice_call.py`。

```python
def request(method, path="/books/7"):
    print("收到", method, path)
    status = 200
    headers = {"ETag": '"v1"'}
    body = {"title": "小城", "read": False}
    return status, headers, body

path = "/books/7"
result = request("GET", path)
print(result)
print(result[1]["ETag"])
```

## 把它分为三次阅读

**第一遍只看定义。** def 给一段可以反复用的动作取名 request。括号里 method 和 path 是调用时要接收的两个输入，叫参数。`path="/books/7"` 提供一个默认值，调用者不指定第二项时就用它。冒号后缩进的行是函数体。仅定义它还没有执行里面的 print。

**第二遍看调用。** 程序运行到 `result = request("GET", path)` 才开始调用。`"GET"` 带引号，把三个字母原样交进去。path 没有引号，先找到外面的变量值 `"/books/7"` 再交进去。函数内部的 method 和 path 得到这两个值。改变外面的变量名不会改变里面参数的名字。

**第三遍看返回。** status 是一个数字，headers 和 body 各是一个字典。`return status, headers, body` 将三项组合成一个有顺序的元组（tuple）并交还给调用处。第 0 项是数字 200，第 1 项是头字段字典，第 2 项是书目字典。`result[1]["ETag"]` 先取第二项再按名称取值。外层单引号用来界定字符串，内部双引号也是数据的一部分，所以会打印 `"v1"`。

## 从按下标取值到一次拆开

在刚才的文件末尾追加下面几行。

```python
code, h, book = result
print(code, h["ETag"], book["title"])
_, h, book = request("GET", path)
print(h["ETag"], book["read"])
```

`code, h, book = result` 叫序列解包。由位置一一对应，变量名你可以自己决定。

| 等号左边第几项 | 从哪来 | 此刻的值 |
| --- | --- | --- |
| code | result[0] | 200 |
| h | result[1] | 含 ETag 的字典 |
| book | result[2] | 含 title、read 的字典 |

`_` 是一个合法的普通变量名。这里按习惯表示「这个位置要接住，但后面不打算用」。它仍会被赋值。`_, h, book = request(...)` 先新调用一次函数，再把返回的三项拆开。你会又看到一条「收到」。如果写成 `h, book = result`，右边有三项而左边只有两个位置，会出现 ValueError。

## 同一个函数为什么可以少传好几个参数

配套客户端里的真实定义稍长。先只读函数头和下面缩短的函数体。

```python
def describe(method, path="/books", body=None, *, version=None, known=None,
             media="application/json"):
    print(method, path, body, version, known, media)

describe("GET")
describe("POST", body={"title": "小城", "read": False})
describe("PATCH", "/books/7", {"read": True}, version='"v1"',
         media="application/merge-patch+json")
```

None 是 Python 表示「这里没有具体值」的对象。`body=...` 在调用时指名把数据给 body，这叫关键字参数，可以跳过有默认值的 path。单独的星号标明后面的参数必须按名传，防止版本和类型的位置被弄混。圆括号还没闭合时可以换行继续写。看第三个调用，前三项按位置交给 method、path、body，后两项按名给 version、media，known 沿用 None。

## 真实函数从哪里来

在 `practice/01-resource` 目录可以找到 client.py。`from client import request, create` 让 Python 从叫 client 的模块里取出两个名字，在当前文件中使用。不要把你自己的调用脚本也命名为 client.py。真实的 request 会给本机服务发送请求，需先启动 server.py。上面的模拟函数只展示返回结构。不要把同名模拟函数粘在真实 import 后面覆盖它。

## 失败时是怎么跳走的

```python
def title_of(book):
    if not isinstance(book, dict):
        raise ValueError("需要一本书的字典")
    return book["title"]

for value in [{"title": "小城"}, None, {}]:
    try:
        print(title_of(value))
    except (ValueError, KeyError) as error:
        print("这次读不到书名", error)
```

isinstance 检查是不是某种类型，dict 指字典。raise 主动报告异常，当前正常流程在这里中断。try 包起可能出错的一段，except 指出哪些错误可以在此处理，as 给抓到的错误取名字。三次分别读出书名、发现没有字典、发现字典里没有 title。处理完已知错误，循环可以看下一项。

<details>
<summary>合上表格试读　只需要书名和版本。位置可以写成 book, h, _ = request("GET") 吗？</summary>

那样 book 接到的是数字 200，名字不会帮你重新排列数据。写成 `_, headers, book = request("GET")`，再读 `book["title"]` 和 `headers["ETag"]`。如果状态可能失败，建议先接住 code 并确认是否得到可用书目。

</details>

[函数与关键字参数](https://docs.python.org/zh-cn/3/tutorial/controlflow.html)　·　[元组与解包](https://docs.python.org/zh-cn/3/tutorial/datastructures.html)　·　[模块导入](https://docs.python.org/zh-cn/3/tutorial/modules.html)　·　[异常处理](https://docs.python.org/zh-cn/3/tutorial/errors.html)

---

[先猜结果，再一步步核对](../walk.md#walk-unpack)　·　[← 上一篇](python.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](python-env.md)
