# CherryQuant

## 配置说明（简要）

CherryQuant 的全局配置采用**单一 TOML 文件**，不做隐式覆盖（避免不确定性，便于教学与排障）。

- 全局配置文件：`config/config.toml`（项目默认配置，建议提交到仓库）
- 用户级覆盖：`~/.config/cherryquant/config.toml`（优先级最高；包含敏感信息时不要提交）
- 加载优先级：**用户级** > **项目级** > **代码默认值**
- 期货静态字典：`config/futures_config.toml`（由 `src/cherryquant/config/futures_loader.py` 加载）
- Prompt 目录：`~/.config/cherryquant/prompts` > `config/prompts`（同名覆盖）

示例：创建用户级配置（推荐）

```bash
mkdir -p ~/.config/cherryquant
cp config/config.toml ~/.config/cherryquant/config.toml
# 然后编辑 ~/.config/cherryquant/config.toml，填入 API Key / Token 等敏感信息
```

## 运行

```bash
uv sync  # 安装依赖
uv run pytest  # 运行测试
```
