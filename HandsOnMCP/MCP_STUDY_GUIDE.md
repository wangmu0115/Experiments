# 用 Python 构建 MCP Server · 14 天学习指南

从现有的 [weather.py](src/handsonmcp/weather.py) 出发，先用官方 Python SDK 跑通一次工具调用，再用 FastMCP 组织多个服务。每天约 1～2 小时。每节先读第一条链接，按练习操作，最后对照验收条件检查结果。时间有限时先做第 1～5 天。

| 阶段 | 建议投入 | 阅读入口 | 学完能做什么 |
| --- | --- | --- | --- |
| 理解协议 | 20% | [MCP 2026-07-28 规范](https://modelcontextprotocol.io/specification/2026-07-28) | 解释客户端如何发现工具、构造请求和读取响应 |
| 实现和调试 | 40% | [MCP Python SDK v2](https://py.sdk.modelcontextprotocol.io/) | 设计工具，编写离线测试，追踪一次调用 |
| 组织和部署服务 | 40% | [FastMCP 4.x 入门](https://gofastmcp.com/docs/getting-started/quickstart) | 组合服务、记录耗时、设置访问权限并验证部署 |

**阅读顺序**　[第一周](#week1) · [第二周](#week2) · [按需选读](#extra) · [结业自查](#check)

[项目配置](pyproject.toml#L9-L15) 使用官方 `mcp` 包，[锁文件](uv.lock#L334-L335) 对应 2.3.0。第一周沿用 `from mcp.server import MCPServer`。第二周再试独立的 `from fastmcp import FastMCP`。两者的对应关系见 [FastMCP 的 SDK v2 迁移指南](https://gofastmcp.com/docs/getting-started/upgrading/from-mcp-sdk-v2)。

<a id="week1"></a>

## 第一周 · 从天气工具理解协议和 SDK

### 第 1 天 · Codex 怎样找到天气工具？

1. 读 [架构概览](https://modelcontextprotocol.io/docs/2026-07-28/learn/architecture)，区分 Host、Client 和 Server。画出一次查询经过的进程，标出谁负责启动 `weather`，谁负责请求天气数据。
2. 读 [STDIO 规范](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) 和 [SDK 第一个服务](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/)。对照 [命令行入口](pyproject.toml#L14-L15) 与 [main()](src/handsonmcp/weather.py#L97-L98)，解释为什么 STDIO 模式下普通调试日志应写到 stderr。
3. 对照 [服务发现及 instructions](https://modelcontextprotocol.io/specification/2026-07-28/server/discover)、[旧版初始化握手](https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle) 和 [Python 客户端的版本选择](https://py.sdk.modelcontextprotocol.io/protocol-versions/)。新版客户端可以用 `server/discover`，旧版使用 `initialize`。记录实际观察到的方法名，区分服务能力发现和工具列表查询。
4. 用 [MCP Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector) 查看工具列表，再按 [Codex 接入已有 MCP Server](https://learn.chatgpt.com/docs/extend/mcp?surface=app#connect-an-existing-mcp-server) 检查连接。已配置过同名服务时直接检查现有条目。

在已有虚拟环境的 `HandsOnMCP` 目录中，可以用下面的命令打开 Inspector。运行前参阅 [SDK 运行示例](https://py.sdk.modelcontextprotocol.io/)。

```bash
uv run mcp dev src/handsonmcp/weather.py
```

**验收**　能在工具列表中找到 [get_alters](src/handsonmcp/weather.py#L38-L54) 和 [get_forecast](src/handsonmcp/weather.py#L57-L94)，并说出 `instructions`、工具描述、参数规则各自放什么。项目目前拼作 `get_alters`，后续若改成 `get_alerts`，记得同步测试和调用方。

### 第 2 天 · Python 函数怎样变成工具？

先看 [协议中的 tools/list 和 tools/call](https://modelcontextprotocol.io/specification/2026-07-28/server/tools)，再读 [SDK 的 Tools](https://py.sdk.modelcontextprotocol.io/servers/tools/) 和 [Pydantic Field](https://docs.pydantic.dev/latest/concepts/fields/)。对照 [天气预报函数](src/handsonmcp/weather.py#L57-L64) 的签名、文档字符串和 Inspector 显示的 `inputSchema`。

**练习**　保留原函数体，把两个参数的类型注解分别改为下面的别名。再次列出工具，比较参数的类型、描述、必填项和范围。

```python
from typing import Annotated
from pydantic import Field

Latitude = Annotated[float, Field(ge=-90, le=90, description="纬度，单位为度")]
Longitude = Annotated[float, Field(ge=-180, le=180, description="经度，单位为度")]
```

**验收**　输入纬度 91 时，在请求天气 API 之前就会被拒绝。再为 `state` 增加两位字母的格式校验，并说明为什么通过格式校验的 `ZZ` 仍可能是无效州代码。

### 第 3 天 · 让调用方直接读取天气字段

读 [Structured Output](https://py.sdk.modelcontextprotocol.io/servers/structured-output/)，重点对照声明的 `outputSchema`、返回的 `structuredContent` 和供人阅读的 `content`。在 Python SDK 对象上，相关属性采用 `output_schema` 和 `structured_content`。

**练习**　将 [预报文本拼接逻辑](src/handsonmcp/weather.py#L79-L94) 改为构造下列模型，把工具的返回类型声明为 `ForecastResult`。保留温度单位，避免调用方猜测。

```python
from pydantic import BaseModel

class Forecast(BaseModel):
    name: str
    temperature: float
    temperature_unit: str
    wind_speed: str
    description: str

class ForecastResult(BaseModel):
    forecasts: list[Forecast]
```

**验收**　给一份固定的预报样本，客户端能直接读取第一期的温度和单位，无需拆分字符串。

### 第 4 天 · 离线测试成功、空结果和失败

先读 [进程内测试](https://py.sdk.modelcontextprotocol.io/get-started/testing/) 与 [Python Client](https://py.sdk.modelcontextprotocol.io/client/)，再读 [错误处理](https://py.sdk.modelcontextprotocol.io/servers/handling-errors/) 和 [AsyncMock](https://docs.python.org/3.12/library/unittest.mock.html#unittest.mock.AsyncMock)。重点区分有效的空结果、工具执行失败和协议错误。

下面的示例直接使用当前的代码，在 `HandsOnMCP` 目录运行。只模拟天气 API，保留工具注册、参数处理和结果转换。无需 Codex 或真实天气请求。

```bash
.venv/bin/python -B - <<'PY'
import asyncio
from unittest.mock import AsyncMock, patch
from mcp import Client
from handsonmcp import weather

async def main():
    async with Client(weather.mcp) as client:
        tools = (await client.list_tools()).tools
        print([(tool.name, tool.input_schema) for tool in tools])
        assert {"get_alters", "get_forecast"} <= {tool.name for tool in tools}

        cases = [
            ({"features": [{"properties": {"event": "Test alert"}}]}, False, "Test alert"),
            ({"features": []}, False, "No active alerts"),
            (None, True, "Unable to fetch alerts"),
        ]
        for data, expected_error, expected_text in cases:
            fake = AsyncMock(return_value=data)
            with patch.object(weather, "make_nws_request", fake):
                result = await client.call_tool("get_alters", {"state": "CA"})
            assert result.is_error == expected_error
            assert expected_text in result.content[0].text
            print("PASS", expected_text)

asyncio.run(main())
PY
```

**验收**　看到三行 `PASS`。前两个场景都成功，第三个场景的 `is_error` 为真。继续给 [两次请求的预报流程](src/handsonmcp/weather.py#L65-L77) 补充“第一次失败”和“第二次失败”两条用例。

### 第 5 天 · 让多个工具复用同一个 HTTP 客户端

按顺序读 [Context](https://py.sdk.modelcontextprotocol.io/handlers/context/)、[Lifespan](https://py.sdk.modelcontextprotocol.io/handlers/lifespan/) 和 [Dependencies](https://py.sdk.modelcontextprotocol.io/handlers/dependencies/)。分别找出请求数据、共享资源和依赖注入的入口。

**练习**　当前 [make_nws_request](src/handsonmcp/weather.py#L13-L23) 每次请求都创建一个 `httpx2.AsyncClient`。试着在服务生命周期入口创建它，通过 `ctx.request_context.lifespan_context` 传给工具，退出时关闭。调整第 4 天的模拟位置以适配新签名。

**验收**　同一生命周期内调用两次工具，只创建一次客户端。模拟上游超时后退出，仍能观察到资源释放。

### 第 6 天 · 怎样选择 Tool、Resource 和 Prompt？

| 需求 | 先看协议，再看 SDK | 动手练习 |
| --- | --- | --- |
| 调用外部系统完成一次查询 | [工具协议](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) · [Tools](https://py.sdk.modelcontextprotocol.io/servers/tools/) | 保留实时预报查询工具 |
| 读取带有 URI 的参考资料 | [资源协议](https://modelcontextprotocol.io/specification/2026-07-28/server/resources) · [Resources](https://py.sdk.modelcontextprotocol.io/servers/resources/) · [URI 模板](https://py.sdk.modelcontextprotocol.io/servers/uri-templates/) | 用 `weather://reference/units` 提供单位说明 |
| 复用一组分析指令 | [提示模板协议](https://modelcontextprotocol.io/specification/2026-07-28/server/prompts) · [Prompts](https://py.sdk.modelcontextprotocol.io/servers/prompts/) | 接受城市名，生成一份预报摘要模板 |

**验收**　通过 [Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector) 分别调用工具、读取资源、获取模板。记录每种请求的输入和返回内容。再检查目标客户端实际支持哪些能力。

### 第 7 天 · 跟踪一次工具注册和调用

先读 [Low-level Server](https://py.sdk.modelcontextprotocol.io/advanced/low-level-server/)，再按 [VS Code Python 调试指南](https://code.visualstudio.com/docs/python/debugging) 给第 4 天的 Python 示例打断点。调试依赖库时可以在调试配置中使用 `"justMyCode": false`。下表链接固定到项目锁定的 SDK v2.3.0。

| 顺序 | 源码入口 | 在断点处观察 |
| --- | --- | --- |
| 1. 注册 | [MCPServer.tool](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py#L669) → [add_tool](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py#L618) | 装饰器什么时候收到业务函数？ |
| 2. 生成定义 | [ToolManager.add_tool](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/tools/tool_manager.py#L39) → [Tool.from_function](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/tools/base.py#L65) | 名称、描述和输入 Schema 从哪里来？ |
| 3. 列出工具 | [MCPServer.list_tools](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py#L516) | 哪些字段发给客户端？ |
| 4. 分派调用 | [_handle_call_tool](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py#L437) → [MCPServer.call_tool](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py#L533) | 请求参数怎样进入 Context？ |
| 5. 执行并返回 | [ToolManager.call_tool](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/tools/tool_manager.py#L75) → [Tool.run](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/tools/base.py#L132) | 参数在哪里校验？异常在哪里转成 `is_error`？ |

**验收**　用同一个工具分别触发成功和失败，能指出业务代码运行前后各经过哪些 SDK 方法。

<a id="week2"></a>

## 第二周 · 用 FastMCP 组织和部署服务

### 第 8 天 · 先让官方 SDK 通过 HTTP 提供同一组工具

先读 [传输方式总览](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports)，对照 [STDIO](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) 和 [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)。再读 [SDK 启动方式](https://py.sdk.modelcontextprotocol.io/run/) 和 [连接真实客户端](https://py.sdk.modelcontextprotocol.io/get-started/real-host/)。

**练习**　保留现有 STDIO 入口。用下面的命令另起一个只监听本机的 HTTP 服务，通过 [Inspector](https://modelcontextprotocol.io/docs/2026-07-28/tools/inspector) 连接 `http://127.0.0.1:8000/mcp`，完成后按 Ctrl+C 停止进程。

```bash
.venv/bin/python -B -c 'from handsonmcp.weather import mcp; mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)'
```

**验收**　两种方式列出的工具名、必填参数和返回结构一致。能说明哪种方式由客户端启动子进程，哪种方式由服务独立监听端口。

### 第 9 天 · 用 FastMCP 复现已有工具

先看 [安装与版本核对](https://gofastmcp.com/docs/getting-started/installation) 和 [从 SDK v2 迁移](https://gofastmcp.com/docs/getting-started/upgrading/from-mcp-sdk-v2)，再查 [FastMCP Server](https://gofastmcp.com/docs/servers/server)、[工具注册](https://gofastmcp.com/docs/servers/tools) 和 [进程内测试](https://gofastmcp.com/docs/servers/testing)。

**练习**　在独立练习环境里使用 FastMCP 4.x，先迁移一个查询工具。保留原有天气请求函数和模拟数据，分别用两个框架的客户端调用。

| 对照项 | 官方 SDK v2 | FastMCP 4.x |
| --- | --- | --- |
| 服务类 | [MCPServer](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/) | [FastMCP](https://gofastmcp.com/docs/servers/server) |
| 注册工具 | [`@mcp.tool()`](https://py.sdk.modelcontextprotocol.io/servers/tools/) | [`@mcp.tool` 或 `@mcp.tool()`](https://gofastmcp.com/docs/servers/tools) |
| 测试客户端 | [`from mcp import Client`](https://py.sdk.modelcontextprotocol.io/get-started/testing/) | [`from fastmcp import Client`](https://gofastmcp.com/docs/servers/testing) |
| HTTP 启动参数 | [`transport="streamable-http"`](https://py.sdk.modelcontextprotocol.io/run/) | [`transport="http"`](https://gofastmcp.com/docs/deployment/running-server) |

**验收**　对照两个服务的工具名、参数限制、成功返回和错误表现。客户端可能用返回字段或抛出异常表示失败，测试要分别处理。

### 第 10 天 · 加入日志、计时和共享依赖

先读 [FastMCP Middleware](https://gofastmcp.com/docs/servers/middleware)，对照 [SDK Middleware](https://py.sdk.modelcontextprotocol.io/advanced/middleware/)。再查 [Context](https://gofastmcp.com/docs/servers/context)、[依赖注入](https://gofastmcp.com/docs/servers/dependency-injection) 和 [Lifespan](https://gofastmcp.com/docs/servers/lifespan)。

**练习**　写一个记录工具名、耗时和成功状态的中间件。把共享 HTTP 客户端的创建与释放留在生命周期中。复用第 4 天的三组样本，观察失败时是否也有日志。

**验收**　每次工具调用只产生一条计时记录，日志不包含完整参数、凭证或响应正文。在 STDIO 下，日志不会混入协议输出。

### 第 11 天 · 组合多个服务

精读 [Composing Servers](https://gofastmcp.com/docs/servers/composition) 中的 `mount()` 和 `namespace`，配合 [FastMCP 测试指南](https://gofastmcp.com/docs/servers/testing) 查看组合后的工具列表。

**练习**　下面的示例故意给两个子服务定义同名工具。先分别列出子服务的工具，再检查主服务如何区分它们。此示例在第 9 天的独立 FastMCP 环境中使用。

```python
from fastmcp import FastMCP

forecast = FastMCP("Forecast")
alerts = FastMCP("Alerts")

@forecast.tool(name="status")
def forecast_status() -> str:
    return "forecast ready"

@alerts.tool(name="status")
def alerts_status() -> str:
    return "alerts ready"

app = FastMCP("Weather")
app.mount(forecast, namespace="forecast")
app.mount(alerts, namespace="alerts")
```

**验收**　从主服务列出两个可区分的工具，按实际返回的名称分别调用，确认结果来自对应子服务。

### 第 12 天 · 代理已有服务并转换工具

读 [MCP Proxy Provider](https://gofastmcp.com/docs/servers/providers/proxy) 和 [Tool Transformation](https://gofastmcp.com/docs/servers/transforms/tool-transformation)。前者解决如何接入已有服务，后者解决向调用方展示什么名称、描述和参数。

**练习**　将第 8 天的本机 HTTP 服务作为上游，通过代理把原来的 `get_alters` 对外显示为 `get_alerts`。如果已经改过原名，可以换成 `list_active_alerts`。

**验收**　对照上游与代理各自的工具列表。用同一份固定样本验证新名称调用到原工具，记录上游不可用时客户端看到的错误。

### 第 13 天 · 区分身份认证与操作授权

| 问题 | 阅读 | 练习 |
| --- | --- | --- |
| 客户端怎样为远程请求获得访问权限？ | [MCP 授权规范](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization) · [SDK Authorization](https://py.sdk.modelcontextprotocol.io/run/authorization/) | 画出客户端、资源服务器、授权服务器之间的关系 |
| 如何识别调用方？ | [FastMCP Authentication](https://gofastmcp.com/docs/servers/auth/authentication) | 在本地测试环境区分无凭证和有效测试身份 |
| 某个身份可以调用哪些工具？ | [FastMCP Authorization](https://gofastmcp.com/docs/servers/authorization) | 用模拟角色验证只读身份可以查询，不能执行受限操作 |

**验收**　分别测未认证、已认证但权限不足、权限充足三种情况。对受限操作同时检查工具列表和直接调用结果，确认拒绝发生在业务操作执行前。

### 第 14 天 · 完成一个可验收的服务

阅读 [FastMCP 运行配置](https://gofastmcp.com/docs/deployment/running-server)、[HTTP 部署](https://gofastmcp.com/docs/deployment/http) 和 [官方 SDK 部署与扩展](https://py.sdk.modelcontextprotocol.io/run/deploy/)。用 [Codex 的 MCP 配置指南](https://learn.chatgpt.com/docs/extend/mcp?surface=app#connect-an-existing-mcp-server) 做最后一次客户端验证。

**练习**　选天气服务或模拟 SRE 服务。在一个主服务下组合两个模块，提供查询工具和一份可读资源。用固定数据覆盖成功、空结果、非法参数、上游故障和权限不足的情况。写下启动命令、连接地址、示例请求和预期结果。

**验收**　让另一个人只看运行说明就能启动服务、列出工具、完成查询，并判断一次失败来自客户端配置、参数校验、授权还是上游 API。

<a id="extra"></a>

## 按需选读

| 遇到的问题 | 对应章节 | 阅读时关注 |
| --- | --- | --- |
| 工具运行时间较长 | [进度反馈](https://py.sdk.modelcontextprotocol.io/handlers/progress/) · [取消请求](https://py.sdk.modelcontextprotocol.io/handlers/cancellation/) | 如何报告进度，取消后怎样释放资源 |
| 调用失败却没有可用线索 | [SDK 日志](https://py.sdk.modelcontextprotocol.io/handlers/logging/) · [FastMCP 中间件](https://gofastmcp.com/docs/servers/middleware) | 区分协议日志、进程日志和业务错误 |
| 缺少输入，需要继续询问 | [Elicitation](https://py.sdk.modelcontextprotocol.io/handlers/elicitation/) · [多轮请求](https://py.sdk.modelcontextprotocol.io/handlers/multi-round-trip/) | 区分旧版回调与新版补充输入后的重试 |
| 服务器希望请求模型采样或了解客户端工作目录 | [Sampling 与 Roots](https://py.sdk.modelcontextprotocol.io/handlers/sampling-and-roots/) · [协议版本](https://py.sdk.modelcontextprotocol.io/protocol-versions/) | 先确认协议版本及目标客户端是否支持 |
| 工具结果需要交互界面 | [FastMCP Apps](https://gofastmcp.com/docs/apps/overview) | 确认宿主支持哪些交互能力，并保留纯文本结果 |

<a id="check"></a>

## 结业自查

- [ ] 能根据 [发现响应](https://modelcontextprotocol.io/specification/2026-07-28/server/discover) 和 [工具定义](https://modelcontextprotocol.io/specification/2026-07-28/server/tools) 解释模型看到了哪些信息。
- [ ] 能用 [进程内测试](https://py.sdk.modelcontextprotocol.io/get-started/testing/) 验证参数、返回结构和失败分支，不依赖真实天气数据。
- [ ] 能用 [源码断点](https://github.com/modelcontextprotocol/python-sdk/blob/v2.3.0/src/mcp/server/mcpserver/server.py#L437) 从工具请求追踪到业务函数，再追踪到响应。
- [ ] 能用 [组合](https://gofastmcp.com/docs/servers/composition) 或 [代理](https://gofastmcp.com/docs/servers/providers/proxy) 接入第二个模块，并说明选择理由。
- [ ] 能按 [授权规则](https://gofastmcp.com/docs/servers/authorization) 验证允许与拒绝两条路径，再按 [部署文档](https://gofastmcp.com/docs/deployment/http) 在本机复现。
