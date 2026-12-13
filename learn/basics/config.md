# 读懂 JSON、YAML、TOML 和环境变量

[← 上一篇](ops.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](java.md)

[先猜结果，再一步步核对](../walk.md#walk-conf)

下载项目看到一份配置文件，先找三个东西。**哪个程序会读它，打开哪一个键，那个值是什么类型。** 一个文件即使语法完全正确，放错目录、拼错键名、在程序启动之后才去改，也可能不起作用。

假设一个工具需要知道四件事。要读的目录叫 public，本机端口是 8300，是否预览为真，要处理两页，分别叫 home 和 help。先看这组事实可以怎么写，再真正用程序取出来。

## 同一份信息，三种记法

下面是一个 JSON 文件。保存为 `site.json`。UTF-8 编码，文件后缀不要多出 .txt。

```json
{
  "site": {
    "folder": "public",
    "port": 8300,
    "preview": true,
    "pages": ["home", "help"]
  }
}
```

最外面花括号包着一组「名字对应值」的数据，叫对象。site 这个名字对应的值又是对象。要找 folder，先打开 site，才能看到它。键和字符串都用英文双引号。键与值用冒号隔开，项目之间用逗号，最后一项结尾没有逗号。普通 JSON 中不要加注释。方括号表示列表，方括号里两项的顺序有意义。

| 写法 | 类型 | 能怎么理解 |
| --- | --- | --- |
| `"8300"` | 字符串 | 四个数字字符组成的文本 |
| `8300` | 数字 | 可以直接参与加法 |
| `true` | 布尔值 | 表示真，与字符串 "true" 不同 |
| `["home", "help"]` | 数组 | 第一项是 home，第二项是 help |

同一组信息换成 YAML，可以保存为 `site.yml`。这里只用键值、列表和缩进。

```yaml
site:
  folder: public
  port: 8300
  preview: true
  pages:
    - home
    - help
```

这里每层用两个空格。YAML 主要靠**相对缩进**表示层级。folder 和 port 左侧空格数相同，都是 site 里的键。pages 下一层用短横线加空格开始每一项。把 port 顶格写，它就跑到了 site 的外面。文件可能照样能被解析，可程序再去 site 下查找时已经找不到。缩进不要使用 Tab。若希望看似数字、日期或真假值的内容始终按文字处理，给它加上引号。井号可用来引出普通注释。

同样的内容也可以写成 TOML，保存为 `site.toml`。

```toml
[site]
folder = "public"
port = 8300
preview = true
pages = ["home", "help"]
```

单独一行的 `[site]` 在这里是表名，接下来的键属于它。等号分隔键与值。等号右边的方括号是数组。某些配置还会出现 `[[headers]]` 这类双方括号，表示给一组表增加一项，常用来列出多条规则。不要照搬 JSON 的行尾逗号。

## 真正读一遍配置

使用 Python 3.11 或更高版本，把 site.json、site.toml 和下面的 read.py 放在同一目录。在这个目录运行 `python read.py`。Windows 若使用 Python 启动器，可以试 `py -3 read.py`。

```python
import json
import tomllib

with open("site.json", encoding="utf-8") as f:
    data = json.load(f)
with open("site.toml", "rb") as f:
    second = tomllib.load(f)

print(data == second)
site = data["site"]
print(site["folder"])
print(site["port"] + 1)
print(site["pages"][1])
```

import 借用标准库中的读取工具。`with open(…) as f` 打开文件，在缩进的代码里把它叫作 f，退出这个范围时文件会关闭。rb 表示按二进制读取，这是这里 tomllib.load 接收的文件形式。load 将文件的记法变成程序能访问的对象。

第一行输出 True，表示这两个文件在这里被读成相等的数据。再依次得到 public、8301、help。`site["pages"][1]` 分两步，先按名字取得列表，再从 0 开始编号取第 1 项，也就是第二个。YAML 例子只用于对照阅读，这段 Python 没有加载它。不同工具实际读取哪个文件，要看工具的约定。

试把 JSON 的 port 改成带双引号的 `"8300"`。第一次比较变 False。运行加一时会遇到类型错误。改回数字。再把 folder 改名为 folders，看看报错中找不到的是哪个键。每次只动一处，更容易判断错误的来源。

## 临时给程序一个值

环境变量是启动程序时可以传给它的一组有名字的文本值。适合把每台电脑不同的端口、目录等从源文件里分开。用下方内容新建 `port.py`。

```python
import os

text = os.environ.get("DEMO_PORT", "8300")
port = int(text)
print(port + 1)
```

先单独运行 `python port.py`，没有设置时会用默认文字 "8300"，转成数字再加一，输出 8301。

在 **PowerShell** 中继续执行，三个命令各占一行。最后一行清掉本练习刚设置的临时值。

```powershell
$env:DEMO_PORT = "8400"
python port.py
Remove-Item Env:DEMO_PORT
```

在 **Bash** 里可以只给这一次启动提供值。

```sh
DEMO_PORT=8400 python3 port.py
```

两者都应打印 8401。赋值的写法是终端解释的，程序里取值用的是名字 DEMO_PORT。某个已经运行的服务一般不会因为另一个终端后来设置了值就自动变化。要核对程序真正启动时继承到了什么。环境变量与配置文件谁优先由读取它们的程序决定。

## 哪些文字应该换，哪些要原样保留

教程写 `<your-project>` 常意指把这一整段替换成实际项目名。HTML 里的 `<main>` 却是要原样保留的标签。`$name`、`${name}`、`{{ name }}` 都可能由不同语言在不同阶段处理。先看代码块是什么语言、哪一个工具会读这行。不要因为一份 JSON 字符串里出现占位符就假设它会自动展开。

练习只使用虚构的名称与端口。不要把真实口令、令牌、私钥或含有它们的配置上传到公开仓库。即使构建时从环境变量读取，一旦编进前端文件，访问页面的人也可以拿到相应内容。

<details>
<summary>自测　工具说找不到 site.folder，可文件里明明有 folder，先核对哪几项？</summary>

确认进程读的是刚才编辑的那份文件。再核对 folder 是否在 site 下面、大小写是否相同、值是否为工具要求的类型。最后看这个配置是在构建前还是启动时读，需不需要重建或重启。仅凭文件里能搜索到单词 folder 还不能判定路径正确。

</details>

[JSON 阅读基础](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Scripting/JSON)　·　[YAML 规范](https://yaml.org/spec/1.2.2/)　·　[TOML 规范](https://toml.io/en/v1.0.0)　·　[Python 读取 TOML](https://docs.python.org/3/library/tomllib.html)　·　[PowerShell 环境变量](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_environment_variables)　·　[Python 进程环境](https://docs.python.org/3/library/os.html#os.environ)

---

[先猜结果，再一步步核对](../walk.md#walk-conf)　·　[← 上一篇](ops.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](java.md)
