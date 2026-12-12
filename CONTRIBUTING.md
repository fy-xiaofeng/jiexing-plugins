# 贡献新的社区扩展动作

贡献一个新动作只需 3 步：

1. 在 `plugins/<plugin-id>/` 下创建 `plugin.json` 和入口脚本（`main.py` 或 `main.js`）。
2. 如需调用界行基础动作（点击、输入、打开网页、读取文本等），在 `registry.json` 的 `files` 中加上 `"sdk/jiexing_sdk.py"`，客户端安装时会自动一并下载到插件目录。
3. 在根目录 `registry.json` 的 `plugins` 数组中登记你的插件信息并提交 PR，GitHub Actions 会自动校验格式与语法。
