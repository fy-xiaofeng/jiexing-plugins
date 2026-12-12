# 界行社区扩展动作仓库（`jiexing-plugins`）

本仓库是 **界行（AutoRPA.Core）** 的官方社区脚本插件仓库。

核心理念：**保持界行核心动作精简稳定，将各类业务场景与高阶组合动作以轻量脚本的形式沉淀在本仓库**——每个扩展动作只需 `plugin.json` + 几十行 Python/JS 脚本，即可直接调用界行的基础动作（`action.open`、`action.click`、`action.input`、`action.getText` 等）和「连接管理」中的 DPAPI 加密凭证。

## 在界行中一键安装

1. 打开界行桌面端 → 进入左侧 **「扩展中心」** → 切换到 **「GitHub 社区仓库」** 标签。
2. 仓库地址保持默认 `fy-xiaofeng/jiexing-plugins`，点击 **「拉取仓库列表」**。
3. 找到需要的扩展动作，点击 **「一键安装」**，重启桌面端后即可在流程编辑器「扩展动作」Tab 中拖入使用。

## 已收录扩展动作

| 插件目录 | `actionId` | 类别 | 说明 |
| :--- | :--- | :--- | :--- |
| [`plugins/web-open-and-extract/`](./plugins/web-open-and-extract/) | `plugin.web.openAndExtract` | 网页采集 | 组合 `action.open` + `action.activate` + `action.getText`，一步打开网页并读取目标文本 |
| [`plugins/web-form-login/`](./plugins/web-form-login/) | `plugin.web.formLogin` | 网页自动化 | 组合 `action.open` + `action.input` + `action.click`，一步完成网页表单登录 |
| [`plugins/dingtalk-notify/`](./plugins/dingtalk-notify/) | `plugin.dingtalk.notify` | 协同办公 | 复用「连接管理」中的钉钉群机器人连接（自动加签）发送群通知 |

## 用 10 行 Python 组合界行基础动作

仓库内置零依赖 SDK [`sdk/jiexing_sdk.py`](./sdk/jiexing_sdk.py)，界行运行时会自动向插件进程注入 `JIEXING_API_URL` 与 `JIEXING_API_TOKEN`：

```python
from jiexing_sdk import call_action, fail, ok, read_input

payload = read_input()
cfg = payload["config"]

call_action("action.open", {"targetRef": "web:browser", "url": cfg["url"]})
res = call_action("action.getText", {
    "targetRef": "web:browser",
    "selector": {"target": "web", "strategy": "css", "value": cfg["selector"]}
})
ok(res.get("outputs", {}).get("value"))
```

欢迎提交 Pull Request 贡献更多扩展动作，详见 [CONTRIBUTING.md](./CONTRIBUTING.md)。
