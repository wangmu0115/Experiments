# Python subprocess 学习指南

学完这份指南，你应该能用 Python 执行外部命令、处理失败和超时，并让两个进程通过管道连续交换消息。最后用仓库里的 [天气服务](../HandsOnMCP/src/handsonmcp/weather.py) 验证一次真实的 MCP STDIO 通信。

**先记住一个判断方法**。如果只关心命令跑完后的结果，先用 `subprocess.run()`。如果进程运行期间还要给它发消息、读响应或决定何时停止，就学 `subprocess.Popen()`。

| 学习顺序 | 重点 | 学完能回答的问题 |
| --- | --- | --- |
| 1 · 必学 | [执行命令与读取结果](#run) | 为什么终端打印了内容，`result.stdout` 却是 `None`？ |
| 2 · 必学 | [失败、超时与环境](#errors) | 程序没启动、执行失败、运行超时，怎么区分？ |
| 3 · 必学 | [管理子进程](#popen) | 怎么知道子进程还活着？怎样让它退出？ |
| 4 · 重点 | [管道与一次性通信](#pipes) | 为什么直接 `wait()` 有时会卡住？ |
| 5 · 重点 | [多轮通信与缓冲](#stdio) | 如何让同一进程连续回答两个请求？ |
| 6 · 进阶 | [异步子进程](#asyncio) | 怎样在事件循环中等待外部程序？ |
| 7 · 实战 | [连接天气 MCP Server](#mcp) | 谁负责启动服务？为什么日志要写到 `stderr`？ |

**运行方式**　从仓库根目录进入 `HandsOnPython`。第 1～6 节只用 Python 3.12 标准库，每个 Python 代码块都可独立运行。可以把代码保存为 `demo.py`，再执行 `.venv/bin/python demo.py`。第 7 节直接复制整段终端命令即可。

```bash
cd HandsOnPython
.venv/bin/python --version
```

> 文件名请避开 `subprocess.py` 和 `asyncio.py`，以免导入时遮蔽同名标准库。

<a id="run"></a>

## 1. 用 run() 执行命令，拿到结果

先用当前虚拟环境的 Python 启动另一个 Python 进程。`sys.executable` 是当前解释器的路径，`-c` 让子进程执行后面那段代码。

```python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-c", "print(input().upper())"],
    input="hello mcp\n",
    capture_output=True,
    text=True,
    check=True,
    timeout=5,
)

print(result.returncode)    # 0
print(repr(result.stdout))  # 'HELLO MCP\n'
print(repr(result.stderr))  # ''
```

`run()` 等待子进程结束，返回 [CompletedProcess](https://docs.python.org/zh-cn/3.12/library/subprocess.html#subprocess.CompletedProcess)。`result.args` 记录启动参数，`returncode` 是退出码。通常 `0` 表示成功，其他值的具体含义取决于命令。

| 参数 | 在示例里的作用 |
| --- | --- |
| `args` | 列表第一项是可执行程序，其余每一项是一个独立参数。路径含空格时仍然放在同一项里 |
| `input` | 把数据写入子进程的标准输入，发送完毕后关闭输入 |
| `capture_output=True` | 分别收集标准输出和标准错误。默认情况下，子进程继承父进程的标准流 |
| `text=True` | 按字符串读写。默认返回 `bytes`，已知编码时可以显式指定 `encoding="utf-8"` |
| `check=True` | 退出码非零时抛出 `CalledProcessError`，默认由调用者检查退出码 |
| `timeout=5` | 等待执行结果的超时时间为 5 秒 |

**动手试**　把 `capture_output` 改为 `False`。子进程的输出会直接出现在终端，`result.stdout` 和 `result.stderr` 都变成 `None`。再换成 `["node", "--version"]` 或 `["git", "status", "--short"]`，去掉 `input`，观察执行结果。

<a id="errors"></a>

## 2. 区分启动失败、运行失败和超时

这三个场景都可以离线复现。观察异常类型，尤其注意非零退出码和 `stderr` 之间的关系。

```python
import subprocess
import sys

commands = [
    ["./missing-program-for-subprocess-demo"],
    [sys.executable, "-c", "import sys; sys.exit('bad input')"],
    [sys.executable, "-c", "import time; time.sleep(5)"],
]

for cmd in commands:
    try:
        subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=1)
    except FileNotFoundError as exc:
        print("找不到程序", exc.filename)
    except subprocess.CalledProcessError as exc:
        print("执行失败", exc.returncode, exc.stderr.strip())
    except subprocess.TimeoutExpired as exc:
        print("等待超时", exc.timeout, "秒")
```

预期输出如下。第二条命令已经启动，第三条命令由 `run()` 在超时后终止并回收。

```text
找不到程序 ./missing-program-for-subprocess-demo
执行失败 1 bad input
等待超时 1 秒
```

**排查“终端能执行，Python 里找不到”** 时，按顺序检查下面三项。

1. 用 `shutil.which("node")` 看当前进程通过 `PATH` 找到了哪个可执行文件。运行 Python 子进程时优先使用 `sys.executable`，避免切换虚拟环境后调用了别的解释器。
2. 检查 `cwd`。它决定子进程的工作目录，影响相对路径的解析。指定的目录不存在也可能触发 `FileNotFoundError`。
3. 检查 `env`。显式传入的字典会替代默认继承的环境。只想增加一个变量时，可以先 `import os`，再传 `env={**os.environ, "APP_ENV": "dev"}`。

默认保持 `shell=False`，把程序和参数分开传入。此时 `|`、`>` 和 `*` 没有 Shell 中的特殊含义。确实需要 Shell 语法时，再参考 [Shell 与安全注意事项](https://docs.python.org/zh-cn/3.12/library/subprocess.html#security-considerations)，避免把外部输入拼进命令字符串。

<a id="popen"></a>

## 3. 用 Popen 管理仍在运行的进程

`Popen()` 启动程序后就把进程对象交给你。下面让子进程等待读取输入，从而稳定地观察“运行中”和“已退出”两种状态。

```python
import subprocess
import sys

cmd = [sys.executable, "-c", "import sys; sys.stdin.read()"]
with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
    print("PID", proc.pid)
    print("运行中", proc.poll())       # None
    proc.stdin.close()                # 子进程读到 EOF，read() 返回
    print("退出码", proc.wait(timeout=3))  # 0
```

| 接口 | 什么时候用 |
| --- | --- |
| `proc.pid` | 获取子进程 ID，便于与系统进程列表对照 |
| `proc.poll()` | 立即检查状态。运行中返回 `None`，退出后返回退出码 |
| `proc.wait(timeout=...)` | 等待子进程退出并取得退出码。它不会帮你读取管道 |
| `proc.returncode` | 查看最近一次检查得到的退出码。要刷新状态可调用 `poll()` |
| `proc.terminate()` | 在 macOS/Linux 上发送 `SIGTERM`，程序可以处理该信号 |
| `proc.kill()` | 在 macOS/Linux 上发送 `SIGKILL`，强制终止进程 |
| `proc.send_signal(sig)` | 需要发送特定信号时再学习 |

**容易踩坑**　用 `proc.poll() is None` 判断进程是否仍在运行。`if not proc.poll()` 会把正常退出的 `0` 和运行中的 `None` 混在一起。

对支持 EOF 退出的程序，先关闭输入，给它正常退出的机会。必要时用 `terminate()`，等待一段时间后仍未退出再用 `kill()`。发出信号后仍要等待进程结束。`with` 退出时会关闭文件并等待子进程，但不会自动终止卡住的程序。[Popen 接口说明](https://docs.python.org/zh-cn/3.12/library/subprocess.html#subprocess.Popen)

<a id="pipes"></a>

## 4. 用管道传输数据，避免双方互相等待

从子进程的视角看，`stdin` 是输入，`stdout` 和 `stderr` 是输出。父进程操作的是管道的另一端。

```text
父进程（客户端）                             子进程（服务端）
proc.stdin.write(...)   ───── 请求 ─────▶  sys.stdin        0
proc.stdout.readline()  ◀──── 响应 ──────  sys.stdout       1
proc.stderr.readline()  ◀──── 日志 ──────  sys.stderr       2
```

| 设置 | 含义 |
| --- | --- |
| `None`（默认） | 继承父进程的对应标准流 |
| `subprocess.PIPE` | 为指定方向建立一条管道，让父进程写入或读取 |
| `subprocess.DEVNULL` | 用于输出时丢弃内容，用于输入时立即返回 EOF |
| `stderr=subprocess.STDOUT` | 将错误输出合并到标准输出。需要单独解析协议消息时，应保持两者分离 |

### 一次发送，读完全部输出

当输入已知、输出量有限且子进程收到 EOF 后就会退出，可以使用 `communicate()`。它负责发送输入、关闭输入、读取两路输出并等待结束。

```python
import subprocess
import sys

code = """
import sys
data = sys.stdin.read()
print(data.upper())
print("done", file=sys.stderr)
"""

with subprocess.Popen(
    [sys.executable, "-c", code],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
) as proc:
    try:
        out, err = proc.communicate(input="hello", timeout=3)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, err = proc.communicate()  # 读完剩余输出并回收子进程
        raise

    print(proc.returncode, out.strip(), err.strip())  # 0 HELLO done
```

### 两个常见的阻塞原因

- **父进程等退出，子进程等输入**。上例中的 `sys.stdin.read()` 会一直读到 EOF。只写入数据但不关闭输入，子进程就可能一直等待。
- **父进程等退出，子进程等管道腾出空间**。如果把输出接到 `PIPE`，却先调用 `wait()`，大量输出可能填满管道。即使一直读 `stdout`，另一路无人读取的 `stderr` 也可能被写满。

输出量有限时用 [communicate()](https://docs.python.org/zh-cn/3.12/library/subprocess.html#subprocess.Popen.communicate)。它会把输出保存在内存里。日志很大时可直接重定向到文件。若必须同时处理两路实时输出，可用两个读取线程或异步任务分别读取。

| 超时发生在 | 子进程接下来怎样处理 |
| --- | --- |
| `run(timeout=...)` | Python 终止并等待直接子进程退出，然后抛出 `TimeoutExpired` |
| `proc.wait(timeout=...)` | 抛出 `TimeoutExpired`，调用者决定是否继续等待或终止进程 |
| `proc.communicate(timeout=...)` | 同样需要自行清理。若决定终止，可按上例再次调用 `communicate()` 收尾 |

<a id="stdio"></a>

## 5. 实战一 · 让一个子进程连续回答两个请求

先实现一个小型 JSON 回显程序。约定每行一条 JSON 消息，用 `id` 对应请求和响应。这里只练习消息传输，完整的 MCP 协议交给第 7 节的 SDK。

```python
import json
import subprocess
import sys

server = """
import json
import sys

for line in sys.stdin:
    request = json.loads(line)
    reply = {"id": request["id"], "result": request["text"].upper()}
    print(json.dumps(reply), flush=True)
"""

with subprocess.Popen(
    [sys.executable, "-c", server],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    text=True,
    encoding="utf-8",
) as proc:
    for i, word in enumerate(["hello", "mcp"], start=1):
        request = {"id": i, "text": word}
        print(json.dumps(request), file=proc.stdin, flush=True)
        line = proc.stdout.readline()
        if not line:
            raise RuntimeError("子进程在响应前关闭了输出")
        reply = json.loads(line)
        assert reply["id"] == i
        print(reply["id"], reply["result"])

    print("仍在运行", proc.poll() is None)
    proc.stdin.close()
    print("退出码", proc.wait(timeout=3))
```

```text
1 HELLO
2 MCP
仍在运行 True
退出码 0
```

理解这段代码，关键在三个动作。

1. **换行**标记一条消息的结束。`print()` 默认添加换行，另一端的 `readline()` 才能在进程继续运行时返回这一行。
2. **刷新**把数据从写入端的缓冲区送出。`flush=True` 相当于在写入后调用 `flush()`。父进程的 `bufsize` 无法替子进程刷新它自己的输出缓冲区。
3. **关闭输入**通知子进程不会再有新请求。子进程读到 EOF 后结束循环，父进程再调用 `wait()`。

示例让 `stderr` 继承终端，调试日志可直接用 `print("debug", file=sys.stderr)` 输出。这里的 `readline()` 是阻塞调用，末尾的 `wait(timeout=3)` 只限制等待退出的时间。接入响应时间不可控的服务时，单次读取也要有超时控制。

**动手试**　把 `server` 里的代码单独保存为 `server.py`，将启动参数改成 `[sys.executable, "server.py"]`。再加一个返回字符串长度的操作，用三条请求测试同一个进程，检查响应的 `id` 是否都能匹配。

<a id="asyncio"></a>

## 6. 进阶 · 在 asyncio 中等待子进程

在异步程序里直接调用同步的 `subprocess.run()` 会阻塞当前事件循环。下面同时启动两个独立的子进程，分别读取它们的输出。

```python
import asyncio
import sys

async def echo(word):
    proc = await asyncio.create_subprocess_exec(
        sys.executable, "-c", "import sys; print(sys.argv[1])", word,
        stdout=asyncio.subprocess.PIPE,
    )
    try:
        async with asyncio.timeout(3):
            out, _ = await proc.communicate()
    finally:
        if proc.returncode is None:
            proc.kill()
            await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"进程退出码为 {proc.returncode}")
    return out.decode().strip()

async def main():
    print(await asyncio.gather(echo("hello"), echo("mcp")))

asyncio.run(main())  # ['hello', 'mcp']
```

| 同步接口 | 异步接口 |
| --- | --- |
| `subprocess.Popen([program, arg])` | `await asyncio.create_subprocess_exec(program, arg)` |
| `proc.stdout.readline()` | `await proc.stdout.readline()`，读到的是字节串 |
| `proc.stdin.write(text)` 后 `flush()` | `proc.stdin.write(data)` 写入字节串，再 `await proc.stdin.drain()` 等待写入缓冲区有足够空间 |
| `proc.wait(timeout=3)` | 在 `asyncio.timeout(3)` 范围内执行 `await proc.wait()` |
| `proc.communicate()` | `await proc.communicate()` |

同步 API 的超时异常是 `subprocess.TimeoutExpired`。在 Python 3.12 中，`asyncio.timeout()` 超时后可在上下文外捕获内置的 `TimeoutError`。异步版本同样需要处理超时后的子进程清理。[asyncio 子进程文档](https://docs.python.org/zh-cn/3.12/library/asyncio-subprocess.html)

<a id="mcp"></a>

## 7. 实战二 · 通过 STDIO 列出天气服务的工具

打开 [weather.py](../HandsOnMCP/src/handsonmcp/weather.py)，找到 `mcp.run(transport="stdio")`。再看 [项目配置的 weather 命令](../HandsOnMCP/pyproject.toml)。客户端启动该命令后，通过子进程的标准输入输出传输 MCP 消息。

在 `HandsOnPython` 目录执行下面的命令。这个示例使用相邻项目 `HandsOnMCP` 已有的虚拟环境和 MCP Python SDK。它只请求工具列表，不调用天气 API。

```bash
../HandsOnMCP/.venv/bin/python -B - <<'PY'
import asyncio
from pathlib import Path
from mcp import Client
from mcp.client.stdio import StdioServerParameters

async def main():
    weather = Path("../HandsOnMCP/.venv/bin/weather").resolve()
    server = StdioServerParameters(command=str(weather))
    async with asyncio.timeout(10):
        async with Client(server) as client:
            result = await client.list_tools()
            print(sorted(tool.name for tool in result.tools))

asyncio.run(main())
PY
```

当前项目的预期输出为 `['get_alerts', 'get_forecast']`。

| 第 5 节的练习 | 天气服务里对应的动作 |
| --- | --- |
| 传入子进程启动参数 | `StdioServerParameters` 指定可执行程序，客户端进入连接上下文后启动服务 |
| 写入 JSON，读取响应并匹配 ID | SDK 处理协议协商、JSON-RPC 消息和响应匹配，调用方使用 `client.list_tools()` |
| 在循环结束后关闭输入并等待进程退出 | 离开 `async with Client(...)` 时由 SDK 管理连接清理 |

**为什么客户端能用 `print()`，服务端却要小心？** 客户端示例把最终结果打印到你的终端。服务端的 `stdout` 已经连到客户端的协议解析器，只能写合法的 MCP 消息。普通日志应写入 `stderr`，也不要把它合并进协议输出。参阅 [MCP STDIO 规范](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) 和 [Python SDK 客户端文档](https://py.sdk.modelcontextprotocol.io/client/)。

## 学完后自测

- [ ] 写一个 `run_command(args, timeout)`，执行 `node --version`，能区分程序缺失、非零退出和超时。
- [ ] 解释没有捕获输出时的 `None` 与捕获到空文本时的 `''` 有何区别。
- [ ] 解释为什么 `poll()` 返回 `0` 时，子进程已经退出。
- [ ] 画出三条标准流的方向，解释换行、刷新和 EOF 各解决什么问题。
- [ ] 能描述管道写满时双方分别在等什么，并为短命令和长时间运行的服务选择合适的读取方式。
- [ ] 让同一个子进程处理多条 JSON 请求，最终正常退出。
- [ ] 能通过 STDIO 列出天气服务的工具，指出哪些工作由客户端 SDK 完成。

**可以稍后再学**　读到旧代码时再查 `call()`、`check_call()` 和 `check_output()`。当一个命令还会派生其他子进程时，再深入研究进程组、`start_new_session` 与信号传播。回到 MCP 学习时可继续阅读 [HandsOnMCP 学习指南](../HandsOnMCP/MCP_STUDY_GUIDE.md)。
