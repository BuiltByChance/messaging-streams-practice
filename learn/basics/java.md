# Java 的第一份文件，从输出一个数字到拥有两份不同的库存

[← 上一篇](config.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](java-values.md)

[先猜结果，再一步步核对](../walk.md#walk-plus)

从空目录开始。安装 JDK 17，它包括编译和运行 Java 程序需要的工具。在终端运行 `javac -version` 和 `java -version`。前者用来编译，后者用来运行。都能显示 17 再继续。找不到 javac 时，检查是否安装的是含开发工具的 JDK，以及当前终端的 PATH 能否找到它。

## 只做一次减法

用纯文本编辑器新建 `Shelf.java`，大写 S。输入下面的程序并保存为 UTF-8。不要把代码块标记和行号写进去。

```java
public class Shelf {
    public static void main(String[] args) {
        int stock = 2;
        int take = 1;
        int left = stock - take;
        System.out.println("剩余 " + left);
    }
}
```

终端进入该文件所在目录，依次执行下面两行。第一行成功一般没有输出，目录里多一个 Shelf.class。第二行才真正运行，应该看到「剩余 1」。

```sh
javac -encoding UTF-8 Shelf.java
java -cp . Shelf
```

第一条把人写的源文件编译成 Java 虚拟机能执行的字节码。第二条让 Java 从类路径 -cp 指定的位置找要运行的类。一个点代表当前目录，Shelf 是类名。改完源文件需要再次编译，否则运行的可能还是旧字节码。若第一行失败，先修好它。

### 从最里层读出来

`int stock = 2;` 告诉 Java，声明一个名为 stock 的整数变量，初值为 2。int 是类型。一个等号把右边的计算结果赋给左边的变量。分号结束这一条语句。第三行内层语句读取 2 和 1，计算后把 1 放进 left。把 take 改为 2，重新编译运行，应该看到剩余 0。

`System.out.println(…)` 通过系统提供的标准输出写一行文字。点号让我们逐层找到对象或它的操作。引号内是字符串，左边已经是文字时加号会把数字也接成文字。`"剩余 " + stock + take` 会得到「剩余 21」，想先减再接要写 `"剩余 " + (stock - take)`。

### 最外面的几行是在安排程序入口

- class 用来定义一类对象，类名为 Shelf。public 表示公开可访问。这个公开类的名字和文件名一致。
- 两对大括号分别围出类和方法的范围。方法可以理解成一段有名字、能被调用的程序。`main` 是这种 Java 程序启动时进入的方法。
- `static` 说明这个方法属于类本身，可以在创建具体书架之前调用。`void` 表示方法不交回计算结果。显示文字与返回一个值是两回事。
- `String[] args` 表示一个字符串数组，名字叫 args。启动命令中类名之后的命令行参数会放在这里，本例用不到它。大小写有意义，String 与 string 不同。

## 创建两个各管各的对象

将整份 Shelf.java 替换为下面内容。仍执行刚才的两条命令。

```java
public class Shelf {
    private int stock;

    public Shelf(int start) {
        this.stock = start;
    }

    public boolean take(int count) {
        if (count < 1 || count > stock) {
            return false;
        }
        stock = stock - count;
        return true;
    }

    public static void main(String[] args) {
        Shelf a = new Shelf(2);
        Shelf b = new Shelf(5);
        System.out.println(a.take(2));
        System.out.println(a.take(1));
        System.out.println(a.stock);
        System.out.println(b.stock);
    }
}
```

从 main 开始。`new Shelf(2)` 创建一份新的书架对象，执行同名的构造方法 `Shelf(int start)`。这个特殊方法没有返回类型。2 传给 start，this 指本次正在创建的对象，`this.stock = start` 就把它内部的库存设为 2。左边 `Shelf a` 声明一个能引用 Shelf 对象的变量，a 记住这个对象。下一行另建一个对象，初始是 5。

`private int stock` 写在方法外、类里面，表示对象自己的字段。private 将这个字段的直接访问限制在类的内部。这里 main 仍在 Shelf 内，所以能直接读它。`boolean` 是只有 true 和 false 两个值的类型。`a.take(2)` 先找到 a 指的对象，再调用方法，count 此刻等于 2。

| 操作 | 判断与变化 | 输出 | a 的库存 | b 的库存 |
| --- | --- | --- | ---: | ---: |
| a.take(2) | 2 没有小于 1，也没有大于 2，扣掉 2 | true | 0 | 5 |
| a.take(1) | 1 大于 0，在 if 中提前返回 | false | 0 | 5 |
| 读 a.stock | 只读取 | 0 | 0 | 5 |
| 读 b.stock | 只读取 | 5 | 0 | 5 |

`||` 表示「或者」，两侧只要有一项为真就进入大括号。`&&` 表示「并且」，要求两边为真。return 结束本次方法调用并把结果交给调用者。if 中已经返回时，后面的减法不会执行。试着将 `count > stock` 改成 `count >= stock`，重新编译。正好借完会被误拒，后面那次借 1 反而成功。

<details>
<summary>想一想　把创建 b 的那行改成 Shelf b = a，为什么最后的数字也跟着 a 变了？</summary>

先恢复原来的大于判断。`Shelf b = a;` 把同一个对象的引用交给 b，没有执行第二次 new。现在 a 和 b 都能找到同一份库存。执行完两次 take 后，最后两行都是 0。若想让两份库存互不影响，得创建两个对象。

</details>

[Oracle 的第一个 Java 程序](https://dev.java/learn/getting-started/)　·　[变量、表达式和控制流程](https://dev.java/learn/language-basics/)　·　[类和对象](https://dev.java/learn/classes-objects/)

---

[先猜结果，再一步步核对](../walk.md#walk-plus)　·　[← 上一篇](config.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](java-values.md)
