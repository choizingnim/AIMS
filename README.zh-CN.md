<div align="center">
  <img src="src/sbms/static/logo.png" alt="AIMS" width="190">
  <h1>Agent Infrastructure Management System</h1>
  <p><strong>让组织经验成为可发现、可复用、可追溯的能力资产。</strong></p>
  <p>
    <a href="https://github.com/choizingnim/AIMS/actions/workflows/ci.yml"><img src="https://github.com/choizingnim/AIMS/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
    <a href="https://github.com/choizingnim/AIMS/releases"><img src="https://img.shields.io/github/v/release/choizingnim/AIMS?color=24292f" alt="最新版本"></a>
    <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-24292f" alt="MIT 许可证"></a>
    <img src="https://img.shields.io/badge/Python-3.12%2B-24292f" alt="Python 3.12 及以上">
  </p>
  <p><a href="README.md">English</a> · <strong>简体中文</strong></p>
  <p><a href="#快速开始">快速开始</a> · <a href="#界面导览">界面导览</a> · <a href="docs/api.md">API</a> · <a href="docs/architecture.md">系统架构</a> · <a href="docs/roadmap.md">路线图</a></p>
</div>

AIMS 是一个可以自行部署的 Agent 能力管理工作空间。它由 **SBMS（SkillBase Management System，技能库管理系统）** 演进而来，以可运行的 Skill 子系统为基础，逐步扩展到 MCP 服务、Agent 与其他能力资产的管理。

**v0.3.0 交付 AIMS 平台界面与按部门组织的技能库。** 当前可以导入标准技能包、管理不可变版本、进行中英文混合检索，并通过 API 或 CLI 加载指定版本。MCP、Agents、Assets 已有导航入口，本版仍为预留页面。

![AIMS 首页：平台介绍与 Skills、MCP、Agents、Assets 导航](docs/images/aims-home.png)
*首页展示平台的长期方向：知识复用、能力生命周期管理与组织经验积累。目前可用的是 Skills 模块，其余模块按路线图逐步实现。*

## 当前能做什么？

| 能力 | 状态 | 当前实现 |
|---|---|---|
| 技能资产管理 | 已实现 | ZIP 导入导出、指令与资源文件、标签、来源记录 |
| 版本与状态 | 已实现 | 不可变版本、当前版本切换、停用与弃用、软删除与恢复 |
| 部门工作空间 | 已实现 | 七个部门入口、部门列表与检索过滤、技能详情独立链接 |
| 能力发现 | 已实现 | 关键词、语义和 RRF 混合检索，支持命名空间、标签、部门过滤 |
| Agent 接入 | 已实现 | REST API、指定版本加载、资源下载和客户端示例 |
| 部署 | 已实现 | SQLite 本地启动，或 PostgreSQL + pgvector 容器部署，可设置管理员密钥 |
| 统计总览 | 演示 | 部门分布、调用曲线与增长率使用模拟数据展示交互 |
| MCP / Agents / Assets | 规划中 | 已有导航与占位页，尚无对应注册和治理后端 |

## 快速开始

安装 **Python 3.12+** 和 [uv](https://docs.astral.sh/uv/)，然后运行：

```bash
git clone https://github.com/choizingnim/AIMS.git
cd AIMS
uv sync --frozen
uv run aims serve
```

打开 [管理界面](http://127.0.0.1:8000) 或 [API 文档](http://127.0.0.1:8000/docs)。本地数据库、技能包和模型缓存保存在 `.sbms/` 中。

另开一个终端，导入示例并体验检索：

```bash
# 导入 8 个示例技能，对比三种检索方式。
uv run python benchmarks/evaluate.py --seed

# 查找能力。
uv run aims search '从 PDF 报告中提取表格' --namespace demo

# 演示 Agent 获取候选技能并加载确定的历史版本。
uv run python examples/agent_client.py
```

首次语义操作会下载约 **220 MB** 的多语言模型，后续在本机计算。暂时只使用关键词时，可运行 `SBMS_EMBEDDING_PROVIDER=none uv run aims serve`，并使用 `--mode keyword` 搜索；之后启用模型，再执行 `uv run aims reindex`。

> **升级兼容：**GitHub 仓库已更名为 `choizingnim/AIMS`；Python 包名 `sbms`、`SBMS_*` 环境变量和 `.sbms/` 数据目录沿用原名。新增 `aims` 命令，原 `sbms` 命令继续可用。v0.3 与 v0.2 使用相同数据库结构。

## 界面导览

### 1. 从部门理解组织能力

部门目录包含研发、运维、市场、财务、人力资源、产品和销售。进入部门可浏览对应的真实技能列表；Overview 用于展示组织能力分布与调用统计的界面设计。

![AIMS 部门总览：技能调用曲线和部门分布](docs/images/department-overview.png)

> **演示数据说明：**图中的 **10,000 个技能**、**+12.8% 增长率**、各部门数量与调用曲线均为模拟展示数据，不代表真实遥测、当前部署规模或万级性能测试结果。具体技能目录通过后端 API 获取数据。

### 2. 在技能目录中查找与复用

部门内提供响应式技能列表、搜索、过滤和分页。打开某个技能，可以查看执行指令、附属文件和版本历史；上传完整的新包会创建新版本。

![AIMS 研发部门技能目录：三栏列表、搜索、过滤与分页](docs/images/skill-library.png)
*图中包括内置示例和模拟研发技能。下面的可选脚本通过 API 添加 50 个明确标记的演示技能，用于复现目录浏览效果；它不会生成真实执行历史。*

```bash
# 先导入 8 个基础示例，再针对本地服务运行。
uv run python scripts/seed_development_skills.py
```

界面导入时以所选部门作为命名空间；原 `demo` 技能通过只读映射归入各部门，其他未归类命名空间暂归 Development。**部门分类尚不提供权限隔离。** CLI 和 API 支持不限定部门的全局搜索。

## 从任务到技能加载

Agent 提交任务描述后，系统返回少量候选技能摘要；Agent 选择技能并加载确定版本，需要时再下载参考资料或脚本。技能实际执行由 Agent 的运行环境负责。

```bash
# 将真实技能目录导入研发部门。
uv run aims import ./my-skill --namespace development --tags review,code

# 查找、上传新版本、导出历史版本。
uv run aims search '审查 API 变更' --namespace development --limit 5
uv run aims import ./my-skill --skill-id SKILL_ID --tags review,code
uv run aims export SKILL_ID 1 ./skill-r1.zip
```

将 `SKILL_ID` 替换为导入或列表接口返回的标识。每次更新需提供完整技能包、标签和来源；状态切换、版本回退及资源接口见 [API 指南](docs/api.md)。

## PostgreSQL 部署

```bash
cp .env.example .env
docker compose up --build -d
```

Compose 启动 AIMS 和 PostgreSQL + pgvector，默认仅绑定本机 `127.0.0.1:8000`。数据保存在命名卷中：`docker compose down` 保留数据，添加 `-v` 则删除数据。

共享服务时应设置 `SBMS_API_KEY` 并配置 TLS。本版使用单个管理员密钥，多用户角色和租户隔离仍在规划中。环境变量、嵌入模型和部署说明见 [配置文档](docs/configuration.md)。

## 项目组织

```text
src/sbms/             API、存储、技能包校验、嵌入、检索和 CLI
  static/             AIMS 界面、标识、字体和浏览器资源
docs/                 架构、接口、配置、路线图与验证记录
  images/             README 使用的三张界面截图
examples/             8 个基础技能和 Agent 客户端
scripts/              演示数据导入及可选的视觉资源工具
benchmarks/           中英文检索流程评测
tests/                存储、检索、认证和部门功能的回归测试
```

系统采用模块化单体结构，将技能身份、不可变版本和可重建索引分开管理。SQLite 使用 FTS5 与进程内向量计算；PostgreSQL 使用全文检索和 pgvector 余弦距离。详细设计见 [架构说明](docs/architecture.md)。

## 开发与验证

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run pytest -q
uv build
```

CI 分别验证 SQLite 和 PostgreSQL。已有真实模型的 8 技能评测仅用于验证流程；页面中的模拟统计是另一类展示数据，二者不可混用。测试范围与历史测量见 [验证记录](docs/verification.md)。

当前采用精确向量检索和同步索引，仍需在真实语料上验证大规模检索、延迟与并发。后续优先补齐 MCP 接入、资产依赖、资源级权限、执行反馈和评测，再扩展审批与持续演化能力。

## 进一步了解

[系统架构](docs/architecture.md) · [API 指南](docs/api.md) · [配置说明](docs/configuration.md) · [发展路线](docs/roadmap.md) · [验证记录](docs/verification.md) · [更新日志](CHANGELOG.md)

## 许可证

项目代码和内置示例采用 [MIT](LICENSE)。第三方技能、依赖与模型保留各自许可证。随仓库分发的 Geist 字体附有 [授权文件](src/sbms/static/fonts/geist/)，可选轮廓图形的来源见 [资源说明](src/sbms/static/home-type/README.md)。
