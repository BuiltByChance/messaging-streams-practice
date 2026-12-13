# 从一个 .java 文件到 Maven 项目，第三方代码从哪里来

[← 上一篇](java-values.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[去本专题的逐篇讲解](../README.md)

[先猜结果，再一步步核对](../walk.md#walk-cp)

只写整数减法时，JDK 自带的类已经够用。用到 JUnit、Spring 或数据库驱动时，编译器还需要找到这些库。一个完整项目要说明要用哪个版本、哪些库只供测试、哪些文件需要编译、怎样把结果装成文件。Maven 是能根据项目说明完成这些任务的构建工具。

## 从最短的包名实验开始

新建空目录。在它里面建一个名为 study 的目录，在 study 里面保存 `Welcome.java`。

```java
package study;

public class Welcome {
    public static void main(String[] args) {
        System.out.println("book=" + args[0]);
    }
}
```

在 study 的**上一级**目录打开终端，执行下面命令。

```sh
javac -encoding UTF-8 -d out study/Welcome.java
java -cp out study.Welcome 7
jar --create --file hello.jar -C out .
jar --list --file hello.jar
java -cp hello.jar study.Welcome 9
```

第一行 -d 指定编译输出目录。`package study;` 把类组织在包 study 中，所以会得到 out/study/Welcome.class。第二行把 out 放进类路径，运行的完整名字带上包名，7 是第一个命令行参数，`args[0]` 取到文字 7。数组下标从 0 开始。忘了传参数会得到数组越界错误，先看报错指向自己文件哪一行。

第三行 jar 把文件打包。`-C out .` 先以 out 为起点，纳入它下面的内容。查看清单应该有 study/Welcome.class。最后一行换成从 JAR 中找类，打印 book=9。JAR 是可装许多类和资源的归档文件。这个小包没有指定默认入口，所以仍然要写类名。

## 再读 Maven 的目录

装好 Maven 3.9，执行 `mvn -version`。检查当前 Java 版本和 JDK 位置。进入一个已提供 pom.xml 的 Java 实作目录，先列出里面的文件。以下是常见布局，不同章节按需要提供其中一部分。

```text
pom.xml
src/
  main/
    java/          应用源码
    resources/     配置或模板
  test/
    java/          测试代码
    resources/     测试专用资源
target/            构建后才会出现
```

pom.xml 是用 XML 写的项目说明。看下面一小段就能读懂依赖的基本含义。这是项目依赖列表中的条目，不能单独当作完整 pom 使用。

```xml
<dependency>
  <groupId>org.junit.jupiter</groupId>
  <artifactId>junit-jupiter</artifactId>
  <version>6.0.3</version>
  <scope>test</scope>
</dependency>
```

一对开始、结束标签之间放值。groupId、artifactId、version 可以一起定位发布在制品仓库中的一份库，分别表示组、项目和版本。scope=test 表示这里只为测试编译和执行使用。没写 version 时要看父项目或依赖管理部分是否已提供。这个小段的 JUnit 版本用于本系列的 Java 入门实作。

## 跟着三个命令看文件变化

在有 pom.xml 的目录分别执行 `mvn compile`、`mvn test`、`mvn package`。只要执行最后一个，它通常已经包含这条构建流程中排在前面的两个阶段。分开做是为了观察每个阶段。

| 命令 | 在本系列常见的 JAR 项目中看哪里 |
| --- | --- |
| compile | target/classes 中的应用字节码 |
| test | target/test-classes 和 target/surefire-reports 中的测试报告 |
| package | target 中打包的 JAR，是否能直接 java -jar 取决于打包配置 |

第一次可能需要联网下载依赖、构建插件及其依赖，之后同一版本通常可以从本地仓库复用。运行命令的目录不对会报找不到项目说明。遇到 Could not resolve 先看是哪一个库和仓库不可用。遇到 compilation failure 先找具体的源文件、行号和 message。测试失败再看预期与实际，末尾 BUILD FAILURE 只告诉你整体结果。

<details>
<summary>自查　普通 java 命令能运行 Welcome，为何 javac 直接编译 Spring 代码却报告包不存在？</summary>

JDK 自带 java.lang 中的基础类，可以直接用于 Welcome。第三方 Spring 类需要额外类路径。先用项目提供的 pom.xml 和 Maven 命令准备依赖，再核对源码放在 main 还是 test。只有 test 作用域的库无法作为主程序的普通编译依赖。

</details>

[Maven 五分钟入门](https://maven.apache.org/guides/getting-started/maven-in-five-minutes.html)　·　[构建阶段](https://maven.apache.org/guides/introduction/introduction-to-the-lifecycle.html)　·　[Java 编译器参数](https://docs.oracle.com/en/java/javase/17/docs/specs/man/javac.html)

---

[先猜结果，再一步步核对](../walk.md#walk-cp)　·　[← 上一篇](java-values.md)　·　[基础目录](README.md)　·　[查术语与代码符号](symbols.md)　·　[去本专题的逐篇讲解](../README.md)
