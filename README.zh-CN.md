# SBMS：SkillBase Management System

**像管理数据库一样管理技能。**

SBMS v0.2.0 提供标准 Skill 包导入、CRUD、不可变版本、关键词/语义/混合检索，以及面向 Agent 的按需加载接口。包含中文管理界面、REST API、CLI 和 Docker 配置。

## 本地运行

需要 Python 3.12+ 和 uv。

```bash
git clone https://github.com/choizingnim/SBMS.git
cd SBMS
uv sync --frozen
uv run sbms serve
```

浏览器打开 http://127.0.0.1:8000；API 文档位于 `/docs`。另开终端导入示例并测试：

```bash
uv run python benchmarks/evaluate.py --seed
uv run sbms search '从 PDF 报告中提取表格' --namespace demo
uv run python examples/agent_client.py
```

默认使用本地多语言模型，第一次使用会下载约 220 MB 模型文件，之后在本机计算。模型和数据库不会上传 GitHub。暂时不需要语义检索时，可以运行 `SBMS_EMBEDDING_PROVIDER=none uv run sbms serve`，并使用 `--mode keyword` 搜索。之后启用模型时，执行 `uv run sbms reindex`。

## PostgreSQL 部署

```bash
cp .env.example .env
docker compose up --build -d
```

Compose 启动 PostgreSQL + pgvector 和 SBMS，默认仅绑定本机 8000 端口。数据保存在 Docker volumes。不要用 `docker compose down -v`，除非确实希望删除数据。

## 工作方式

每个技能由命名空间和名称标识。导入时保留 `SKILL.md`、脚本及附属资源；更新生成新版本，并将其设为当前版本。可切换回历史版本，版本号继续递增。删除是软删除，通过状态接口可恢复。技能导入和查看都不会执行其中的脚本。

搜索只返回当前启用的技能，可按命名空间和标签过滤。关键词检索使用 FTS5 / PostgreSQL 全文检索，包含基础中文字符与二元词切分。语义检索使用真实多语言嵌入，混合检索通过 RRF 合并两种排名。Agent 先获取候选摘要，再按固定版本加载指令和所需资源。

当前向量检索使用精确距离计算。8 个示例的评测用于验证流程，不代表已证明万级技能库的性能或任务完成率。多用户权限、依赖解析、SkillQL、MCP 和自动执行暂不属于 v0.2。

## GitHub 仓库内容

仓库包含源码、测试、锁定依赖、部署配置、示例、API 和架构文档。`.env`、密钥、本地数据库、模型缓存及运行时技能包由 `.gitignore` 排除。

详细配置、CLI 命令和限制见 [English README](README.md)。对外提供服务前设置 `SBMS_API_KEY`；本版使用单个管理员密钥，不提供租户级访问隔离。

许可证：[MIT](LICENSE)。
