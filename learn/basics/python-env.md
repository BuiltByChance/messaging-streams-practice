# Python 的类、对象、with 和虚拟环境怎样连起来

[← 上一篇](python-call.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](sql.md)

[先猜结果，再一步步核对](../walk.md#walk-objects)

看到 `conn = http.client.HTTPConnection(...)`，很难猜它和普通的加法函数有什么区别。先自己造两个互不干扰的计数器，再回过头看 HTTP 连接。下面第一个实验只需要已安装的 Python 3。

## 先认识类与对象

在一个空的练习目录新建 `counter_demo.py` 并运行。

```python
class Counter:
    def __init__(self, start=0):
        self.value = start

    def add(self, delta):
        self.value = self.value + delta
        return self.value

a = Counter()
b = Counter(10)
print(a.add(2))
print(b.add(2))
print(a.value, b.value)
```

class 定义一类对象可以拥有哪些数据和行为。Counter 是类名。`Counter()` 创建一个具体对象，也叫实例。这个过程中会执行初始化方法 `__init__`，两边各有两个下划线。第一个参数 self 指这一次正在处理的那个实例。

执行 `a = Counter()` 时没有给 start 传值，使用 0。`self.value = start` 就在 a 指向的对象上保存 0。创建 b 时提供 10，b 自己保存 10。调用 `a.add(2)` 时，Python 自动把 a 代表的对象交给 self，2 交给 delta。一次调用后 a 的 value 为 2。b 另算得到 12。最后一行输出 2 和 12。

记住这两种点号。`a.value` 读取对象上的值，`a.add(2)` 找到对象上的方法并执行。`a.add` 没有圆括号时得到可以稍后调用的方法本身。

## 阅读标准库里的连接代码

这是 HTTP 客户端的一个完整例子。先在 HTTP 专题的 `practice/01-resource` 启动 `python server.py`，另开终端运行下面这个文件。

```python
import http.client
import json

conn = http.client.HTTPConnection("127.0.0.1", 8321, timeout=3)
try:
    conn.request("GET", "/books")
    res = conn.getresponse()
    raw = res.read()
    print(type(raw), json.loads(raw))
finally:
    conn.close()
```

import 载入模块。http.client 是 Python 自带的网络客户端模块，HTTPConnection 是它提供的类。括号里给出主机、端口和超时参数。conn 记住一个连接对象。request 让它发送请求，getresponse 得到响应对象，read 再从响应对象中读出字节。type 打印类型，bytes 表示一串字节。JSON 是一种文本数据格式，json.loads 把这里的字节解析为 Python 字典。finally 包住收尾动作，即使上面的正常路径因异常中断也会尝试关闭连接。

## with 替你安排收尾

```python
from io import StringIO

with StringIO("第一行\n第二行") as f:
    print(f.readline().strip())
    print(f.closed)

print(f.closed)
```

StringIO 让一段文字像一个可读文件那样使用。`\n` 在该字符串里代表换行。with 进入受管理的一段操作，把得到的对象叫作 f。readline 读出一行，strip 去掉首尾空白，包括末尾换行。缩进里的输出是第一行、False，离开这块后自动关闭，输出 True。只有实现相应管理约定的对象才能这样写。网络响应和普通文件都常见这种用法。

## 第三方库为什么要装到单独的环境里

标准库随 Python 一起提供。比如某些 Web 框架需要另外安装。不同项目可能要求同一个库的不同版本。虚拟环境就是在项目中安排一套相互隔离的 Python 包安装位置。

在 Windows PowerShell 的练习目录里执行下面两行。第一行会创建 `.venv` 文件夹。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip --version
```

`-m` 表示让这个解释器以程序方式运行后面的模块。venv 是创建环境的模块，.venv 是你为目录取的名字。第二行直接指定项目环境中的 Python 来运行包管理工具 pip。这样知道依赖装给谁，不必另学激活脚本。macOS 或 Linux 对应的解释器通常是 `.venv/bin/python`。

如果这一章提供了 requirements.txt，查看里面声明的依赖后，按该章说明执行 `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`。`-r` 表示从这个文件读取需求。运行实验也要使用同一解释器，例如 `.\.venv\Scripts\python.exe demo.py`，把 demo.py 换成本章指定的文件名。没有依赖清单的基础示例无需执行安装。

<details>
<summary>排错题　pip 列表中明明有这个库，为什么 import 还是提示找不到？</summary>

可能安装和运行使用了不同的 Python。在出错脚本最前面加入 `import sys` 和 `print(sys.executable)`，看实际解释器位置。再用这个位置执行 `-m pip --version`，核对包安装位置。还要检查本章给出的安装包名和导入名，它们不一定完全一致。

</details>

[类与实例](https://docs.python.org/zh-cn/3/tutorial/classes.html)　·　[with 与文件](https://docs.python.org/zh-cn/3/tutorial/inputoutput.html)　·　[虚拟环境](https://docs.python.org/zh-cn/3/tutorial/venv.html)　·　[HTTPConnection](https://docs.python.org/zh-cn/3/library/http.client.html)

---

[先猜结果，再一步步核对](../walk.md#walk-objects)　·　[← 上一篇](python-call.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](sql.md)
