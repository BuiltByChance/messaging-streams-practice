# 读懂 Java 的尖括号、集合、空值、异常与箭头

[← 上一篇](java.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](maven.md)

[先猜结果，再一步步核对](../walk.md#walk-null)

第一节已经见过类、对象和方法。现在要把许多书放在一起，查一本可能不存在的书，还要让同一个类能换用两种不同的查找办法。以下三个例子都在普通空目录里运行，不需要安装 Spring。

## 为什么库存表的类型写得这么长

新建 `Books.java`。运行 `javac -encoding UTF-8 Books.java`，再运行 `java -cp . Books`。

```java
import java.util.HashMap;
import java.util.List;
import java.util.Map;

public class Books {
    public static void main(String[] args) {
        Map<Integer, Integer> stock = new HashMap<>();
        stock.put(1, 2);
        stock.put(2, 0);

        for (int id : List.of(1, 2, 9)) {
            Integer amount = stock.get(id);
            if (amount == null) {
                System.out.println(id + " 没有这本书");
            } else {
                System.out.println(id + " 剩 " + amount);
            }
        }
    }
}
```

import 让下面能用短名字引用其他包的类型。Map 描述通过键查值的操作，HashMap 是实现它的一种具体类。大于号、小于号在这里成对出现，放的是类型参数，称为泛型。`Map<Integer, Integer>` 左边的 Integer 规定键是整数对象，右边规定值也是整数对象。右侧 `new HashMap<>()` 里的空尖括号让编译器从左边推断相应类型。

为什么不用 int？Java 的这类泛型要求引用类型。Integer 能把一个整数装成对象，put 时 Java 可把 1 和 2 自动装成相应的 Integer。get 取回的 Integer 还可能是 null，表示这里没有对象。对于这份没有存入 null 的表，可以用它判断未找到。先用 int 去接缺失项会在自动拆成基本整数时触发 NullPointerException。0 本却是正常的数值 0。

List 按顺序存一组值。`List.of(1, 2, 9)` 创建一份不能直接增删元素的列表。for 圆括号中的冒号可读作「依次从右边选一个交给左边」。三次循环会输出「1 剩 2」「2 剩 0」「9 没有这本书」。试着在循环前增加 `stock.put(1, 8);`，原来 1 对应的 2 被替换成 8。

## 当方法没法给出一个正常结果

新建 `ReadCount.java`，执行 `javac -encoding UTF-8 ReadCount.java` 和 `java -cp . ReadCount`。

```java
public class ReadCount {
    static int parse(String text) {
        int n = Integer.parseInt(text);
        if (n < 1) {
            throw new IllegalArgumentException("至少借一本");
        }
        return n;
    }

    public static void main(String[] args) {
        String[] inputs = {"2", "0", "abc"};
        for (String text : inputs) {
            try {
                System.out.println(parse(text));
            } catch (NumberFormatException problem) {
                System.out.println("数字格式不对");
            } catch (IllegalArgumentException problem) {
                System.out.println(problem.getMessage());
            }
        }
    }
}
```

第一轮 `Integer.parseInt("2")` 交回整数 2，正常输出。第二轮解析成功却小于 1，throw 创建并抛出一个异常对象，普通的 return 不再执行。程序到最近的适用 catch 中处理，problem 就是接住的异常。getMessage 读出「至少借一本」。第三轮连整数都解析不出来，parseInt 自身抛出 NumberFormatException，于是先一条 catch 打印「数字格式不对」。

catch 按顺序寻找能处理该类型的分支。NumberFormatException 是更具体的一种 IllegalArgumentException，范围小的分支应放在前面。把两者调换，编译器会报告后面的分支已被捕获。try 后面有时会接一对圆括号，里面定义需要关闭的资源，离开这段代码时自动调用关闭方法。

## 接口和箭头怎样连起来

把下面存为 `Reader.java`，编译并运行 `javac -encoding UTF-8 Reader.java`、`java -cp . Reader`。

```java
public class Reader {
    interface Stock {
        int left(int id);
    }

    static void show(Stock source) {
        System.out.println(source.left(1));
        System.out.println(source.left(2));
    }

    public static void main(String[] args) {
        Stock real = id -> id == 1 ? 2 : 0;
        Stock fixed = id -> 8;
        show(real);
        show(fixed);
    }
}
```

interface 定义一组约定。Stock 要求提供 left，输入一个 int 书号，交回一个 int 库存。这里声明到分号就结束，没写如何找书。像这样满足只有一个抽象方法等条件的接口叫函数式接口，可以通过一段 Lambda 表达式给出实现。

`id -> id == 1 ? 2 : 0` 左边是收到的参数，箭头右边是方法被调用时要计算的结果。`条件 ? 值甲 : 值乙` 先判断条件，真时只取甲，假时只取乙。`id -> 8` 也接一个参数，但不管输入都返回 8。程序依次打印 2、0、8、8。`() -> …` 前面一对空括号则表示调用时不需要参数。

在实际项目里还会看到三种紧凑写法。`var a = new Reader();` 用右边推断局部变量的类型。`final` 限定变量不可反复赋值，但变量指向的对象内部仍可能变化。`@Override` 等以 @ 开头的注解会把一条说明附在声明上，编译器或框架按各自规则解释它。使用框架时要知道究竟是谁在读取这条说明。

<details>
<summary>小练习　只改一行，让 1 号书余 10，2 号书余 20，其他编号返回 0</summary>

把 real 的右边改为 `id -> id == 1 ? 10 : (id == 2 ? 20 : 0)`。对书号 2，第一层条件为假，第二层条件为真。再给 show 加 `System.out.println(source.left(9));`，两轮输出为 10、20、0 和 8、8、8。分支多了就改用 Map 或具名方法，便于阅读和测试。

</details>

[Java 泛型](https://dev.java/learn/generics/)　·　[异常](https://dev.java/learn/exceptions/)　·　[接口](https://dev.java/learn/interfaces/)　·　[Lambda 表达式](https://dev.java/learn/lambdas/first-lambdas/)　·　[Map 的读写约定](https://docs.oracle.com/en/java/javase/17/docs/api/java.base/java/util/Map.html)

---

[先猜结果，再一步步核对](../walk.md#walk-null)　·　[← 上一篇](java.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[下一篇 →](maven.md)
