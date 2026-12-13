# 终端在哪里打开，命令中的空格、路径和参数怎样读

[← 上一篇](files.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](network.md)

[先猜结果，再一步步核对](../walk.md#walk-folder)

教程里写「在这一章的目录运行 python server.py」。它包含三个动作，先找到文件夹，再打开能接收命令的窗口，最后让一个程序读取另一个文件。现在逐个做一遍。

## 先练习查看，不修改文件

Windows 在文件资源管理器里打开准备练习的文件夹。在空白处右键选择「在终端中打开」，或在地址栏输入 `powershell` 并回车。看到类似 `PS …>` 的提示，说明 PowerShell 在等你输入一条命令。提示符由它自己显示，输入时不要把前面的路径、PS 或 > 抄进去。

以下每行输完按一次回车，等待下一次提示。前三条命令只用来查看。

```powershell
Get-Location
Get-ChildItem
Get-ChildItem -Name
```

第一行显示当前工作目录，第二行列出它的内容，第三行只列名字。当前工作目录决定相对文件名从哪里找。`-Name` 是给命令的选项，告诉它这次要怎样列。命令名中间的连字符则是名字的一部分。

在某个专题的根目录，看见 practice 后试以下命令。

```powershell
Set-Location -LiteralPath ".\practice"
Get-ChildItem -Name
Set-Location -LiteralPath ".."
```

`.` 表示当前目录，`..` 表示上一级，反斜杠在这里分隔两层。`-LiteralPath` 后面是要进入的路径。引号把带空格的路径也作为完整一项交给命令。第三行让你回到起点。后面再遇到「进入某个目录」，你也可以直接用文件管理器打开该目录并重新开终端。

如果用 macOS 或 Linux，打开终端，查看当前位置用 `pwd`，列文件用 `ls`，进入 practice 用 `cd ./practice`，返回上一级用 `cd ..`。本书出现 `.venv/bin/python` 的地方，斜杠是这种路径分隔符。

## 读懂四种常见命令

| 输入 | 第一个词指谁 | 后面的部分是什么意思 |
| --- | --- | --- |
| `python --version` | Python 解释器 | 只显示版本号 |
| `python server.py` | 同一个解释器 | 打开当前目录的 server.py，照其中的 Python 语句执行 |
| `node --version` | 在浏览器外运行 JS 的 Node.js | 显示版本号 |
| `npm run dev` | 随 Node.js 常见安装一起提供的包管理工具 | 读取当前项目 package.json 中名为 dev 的脚本并运行 |

**解释器**指能读懂特定语言并执行程序的软件。输入 `python` 后如果看见 `>>>`，说明进入了 Python 交互环境，接下来可以试 `print(2 + 3)`。它显示 5。输入 `exit()` 返回终端，才能继续执行其他终端命令。不要在 `>>>` 后面再写 `python server.py`。

按章节需要安装工具即可。可以从 [Python 官网](https://www.python.org/downloads/) 或 [Node.js 官网](https://nodejs.org/en/download) 获取与章节兼容的版本。Windows 有些安装方式用 `py` 启动 Python，macOS 或 Linux 常用 `python3`。安装后重新打开终端再查版本。若 PowerShell 里 npm 脚本因执行策略受限，已装 Node.js 的 Windows 常可直接运行 `npm.cmd --version` 和 `npm.cmd run dev`，无需为例子放宽系统策略。

## 为什么一个终端一直不回来

脚本可以算完打印结果就退出。服务程序则要继续等下一次请求。假如看到 `http://127.0.0.1:8321` 并且没有新的命令提示，通常表示这台电脑上有一个正在等待访问的程序。复制章节指定的**完整网址**到浏览器。有的程序只在 `/books` 有内容。

```text
窗口甲  python server.py  →  保持运行，等请求
窗口乙  python client.py  →  发一次请求，打印结果后退出
浏览器  输入完整网址        →  可以再发一次请求
```

练完在窗口甲按 Ctrl+C 结束自己启动的前台服务。某些演示程序会打印 KeyboardInterrupt，意思是收到了键盘中断。下次再用时重启即可。切换窗口或打开浏览器不会自动切换另一个终端的当前目录。

## 根据第一条有用的错误决定下一步

1. 提示找不到 python，先运行版本检查，确认解释器安装和名称是否正确。
2. 提示找不到 server.py，说明解释器可能已经启动。列出当前目录，看文件名与扩展名。
3. 提示找不到某个模块，表示程序已开始读源码，检查本章有没有安装依赖的步骤，以及安装与运行用的是不是同一个解释器。
4. 提示端口已被占用，检查自己上一个练习窗口是否已有服务。只停止自己确认启动的实例，不能随意关闭别的进程。
5. 能访问地址却得到 404，说明已有服务应答，核对路径和端口。

运行命令前先读清楚它会下载、写入或启动什么。特别是安装第三方依赖和会产生云费用的步骤，要用自己可控制的练习环境。普通入门示例通常无需管理员权限。

<details>
<summary>小测　窗口显示 Python 的三个大于号，想运行同目录的 demo.py，该输入哪两步？</summary>

先输入 `exit()` 回到命令行，确认当前目录里有 demo.py，再输入 `python demo.py` 或本机对应启动命令。编辑器、终端、Python 交互窗口可以在同一个软件里出现，关键是看当前谁在接收输入。

</details>

[PowerShell 位置与路径](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.management/set-location)　·　[Python 解释器的交互模式](https://docs.python.org/zh-cn/3/tutorial/interpreter.html)　·　[npm run](https://docs.npmjs.com/cli/commands/npm-run/)

---

[先猜结果，再一步步核对](../walk.md#walk-folder)　·　[← 上一篇](files.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](network.md)
