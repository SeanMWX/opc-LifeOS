# Skill 创建文档（中文版）

这份文档是 `skill-creator` 的中文说明，面向仓库维护和后续创建新 skill 的工作流程。

说明：
- 这是一份本地辅助文档，方便中文阅读和协作。
- distributable skill 的最小必需内容仍然是 `SKILL.md`，以及按需存在的 `scripts/`、`references/`、`assets/`。

## 1. Skill 是什么

Skill 是一个自包含的目录，用来把某一类任务的流程、工具使用方式、领域知识和可复用资源打包给另一个 Codex 使用。它不是普通说明文档，而是给代理执行任务时看的操作规范。

Skill 的价值主要来自四类内容：
- 专项流程：把复杂任务拆成可重复执行的步骤。
- 工具集成：告诉代理如何使用特定脚本、文件格式或 API。
- 领域知识：沉淀 schema、业务规则、术语和判断标准。
- 可复用资源：把脚本、模板、参考资料等放进目录，减少重复劳动。

## 2. 最小目录结构

标准结构如下：

```text
skill-name/
├── SKILL.md
├── scripts/        # 可选
├── references/     # 可选
└── assets/         # 可选
```

规则：
- `SKILL.md` 必须存在。
- `scripts/`、`references/`、`assets/` 只在确实需要时创建。
- 不要默认创建 README、CHANGELOG、QUICK_REFERENCE 之类的辅助文件。

## 3. 编码与换行规范

这是当前仓库必须遵守的额外约定，因为你的 Windows 环境存在 GBK 默认编码问题。

统一规则：
- 所有文本文件使用 `UTF-8` 编码。
- 所有文本文件优先使用 `LF` 换行。
- 脚本里读写文本时显式指定编码，不依赖系统默认编码。

当前目录中的脚本已经按这个方向调整：
- `scripts/init_skill.py` 生成的新文本文件会使用 `UTF-8 + LF`。
- `scripts/quick_validate.py` 会按 `UTF-8` 读取 `SKILL.md`，并兼容 `UTF-8 BOM`。

实践建议：
- 新建 skill 时，正文尽量保持纯 UTF-8 文本。
- 文件名默认优先使用 ASCII，除非确实需要中文文件名。
- 如果某个工具可能按系统默认编码读文件，要优先修成显式 `encoding="utf-8"`。

## 4. SKILL.md 的职责

`SKILL.md` 由两部分组成：

1. YAML frontmatter
2. Markdown 正文

### 4.1 Frontmatter

核心字段是：

```yaml
---
name: my-skill
description: Explain what the skill does and when it should be used.
---
```

字段要求：
- `name`：skill 名称。
- `description`：不仅写“这个 skill 做什么”，还要写“什么情况下应该触发这个 skill”。

本地脚本里的实际情况：
- `quick_validate.py` 目前允许 `name`、`description`、`license`、`allowed-tools`、`metadata`。
- 但 `SKILL.md` 主文档里仍然建议把 frontmatter 收敛到最核心的 `name + description`。

后续默认做法：
- 如果没有特别需求，优先只写 `name` 和 `description`。

### 4.2 正文

正文负责说明：
- skill 的核心工作方式
- 该读哪些参考文件
- 该执行哪些脚本
- 在什么条件下切换不同流程

正文不应该做的事：
- 重复 frontmatter 里本该承担的触发条件
- 堆砌所有长篇资料
- 写成面向终端用户的营销文案

## 5. 三类可选资源怎么用

### 5.1 `scripts/`

适合放：
- 反复会重写的代码
- 对稳定性要求高的操作
- 可以直接执行的自动化脚本

典型场景：
- 文件转换
- 数据清洗
- 批量生成
- API 调用封装

原则：
- 加进来的脚本要真的跑过。
- 如果只是一次性逻辑，不一定要沉淀成脚本。

### 5.2 `references/`

适合放：
- 详细 API 文档
- schema
- 复杂流程说明
- 领域规范
- 只在特定场景才需要的长文说明

原则：
- `SKILL.md` 只保留总流程和入口说明。
- 详细内容移到 `references/`，并在 `SKILL.md` 里明确写出“什么时候去读哪一个 reference 文件”。

### 5.3 `assets/`

适合放：
- 模板
- 字体
- 图片
- 样板工程
- 需要被复制或直接产出给用户的文件

原则：
- `assets/` 是给输出使用的，不是给上下文加载用的。

## 6. Skill 设计原则

### 6.1 保持精简

默认假设 Codex 已经足够聪明，不需要把常识写得很长。只保留对任务真正有帮助、且模型不一定稳定掌握的内容。

### 6.2 让自由度和任务风险匹配

不同 skill 需要不同约束强度：
- 高自由度：适合开放式文本指导。
- 中自由度：适合伪代码、参数化脚本、推荐模式。
- 低自由度：适合脆弱流程、固定顺序、容错空间小的任务。

### 6.3 渐进加载

推荐分三层：

1. `name + description`
2. `SKILL.md` 正文
3. 按需加载 `scripts/`、`references/`、`assets/`

设计目标：
- 让主文件足够短，便于触发后快速理解。
- 把大块内容拆到按需文件，避免浪费上下文。

## 7. 推荐正文组织方式

可以根据 skill 类型选择结构：

### 7.1 Workflow-Based

适合有明确步骤的任务，例如：
- 读文件
- 判断类型
- 进入不同处理分支
- 产出结果

### 7.2 Task-Based

适合工具集型 skill，例如：
- 合并
- 拆分
- 提取
- 转换

### 7.3 Reference/Guidelines

适合规范型 skill，例如：
- 品牌规范
- 代码规范
- 输出格式要求

### 7.4 Capabilities-Based

适合多能力协同的 skill，例如：
- 产品管理
- 运维助手
- 复杂平台操作

## 8. 命名规则

Skill 名称规则：
- 只用小写字母、数字、连字符
- 不超过 64 个字符
- 不以连字符开头或结尾
- 不出现连续连字符

推荐：
- 名称尽量短
- 尽量体现动作或用途
- 必要时按工具命名空间区分，例如 `gh-address-comments`

目录名必须和 skill 名完全一致。

## 9. 标准创建流程

### 第 1 步：先搞清楚使用场景

要先明确：
- 这个 skill 解决什么问题
- 用户会怎么提需求
- 哪些说法应该触发它
- 哪些任务不属于它

### 第 2 步：提炼可复用内容

针对典型任务，判断哪些内容应该沉淀：
- 需要反复执行的代码，放进 `scripts/`
- 容易反复查找的资料，放进 `references/`
- 要复用的模板和素材，放进 `assets/`

### 第 3 步：初始化 skill

使用当前目录的初始化脚本：

```bash
python scripts/init_skill.py <skill-name> --path <output-directory>
```

带资源目录：

```bash
python scripts/init_skill.py <skill-name> --path <output-directory> --resources scripts,references,assets
```

带示例文件：

```bash
python scripts/init_skill.py <skill-name> --path <output-directory> --resources scripts,references --examples
```

脚本会做这些事：
- 规范化 skill 名
- 创建 skill 目录
- 生成模板 `SKILL.md`
- 按需创建资源目录
- 可选写入示例文件

当前已知实现细节：
- 生成的文本文件会用 `UTF-8 + LF`

### 第 4 步：补完内容

完成初始化后，继续做：
- 把 `SKILL.md` 里的 TODO 改成真实内容
- 增加真正需要的脚本、参考文件、模板文件
- 删除无用示例文件

写作原则：
- 用祈使句或操作式语言
- 多写“怎么做”，少写空泛概念
- 如果细节很长，拆到 `references/`

### 第 5 步：校验

执行：

```bash
python scripts/quick_validate.py <skill-directory>
```

当前校验器主要检查：
- `SKILL.md` 是否存在
- YAML frontmatter 格式是否正确
- `name` 是否符合命名规则
- `description` 是否为合法字符串

注意：
- 当前校验器偏“基础检查”，并不会完全评估正文质量。
- 它更像是结构门槛，不是完整质量评审。

### 第 6 步：打包

执行：

```bash
python scripts/package_skill.py <path/to/skill-folder>
```

或者指定输出目录：

```bash
python scripts/package_skill.py <path/to/skill-folder> ./dist
```

行为说明：
- 先调用校验器
- 校验通过后，把整个 skill 目录打成 `.skill`
- 打包时会保留顶层 skill 文件夹结构

### 第 7 步：真实任务中迭代

推荐迭代方式：

1. 让 skill 先处理真实任务
2. 观察它卡在哪里、重复问什么、哪些地方理解不稳定
3. 再反向改 `SKILL.md` 或资源文件

## 10. 当前本地 `skill-creator` 的已知特点

### 10.1 本地文档与系统版本有差异

系统内置的 `skill-creator` 和你仓库里的 `skill-creator` 不完全一致，例如：
- 系统版本提到 `agents/openai.yaml`
- 本地版本主要围绕 `SKILL.md`、`scripts/`、`references/`、`assets/`

后续如果你让我在这个仓库里创建 skill，我会优先以本地版本为准。

### 10.2 `license.txt` 不是创建必需项

当前 `license.txt` 没有被初始化脚本和打包脚本直接引用，所以它不是最小创建骨架的一部分。

### 10.3 当前 validator 原先有 GBK 风险

之前的 `quick_validate.py` 使用系统默认编码读取 `SKILL.md`，在 Windows GBK 环境里会因为非 GBK 字符直接报错。

这个问题现在已经被规避：
- 改为显式按 UTF-8 读取
- 并兼容 UTF-8 BOM
- 读取后统一换行符，避免 CRLF/LF 差异影响 frontmatter 检查

## 11. 后续我们创建新 skill 的默认约定

除非你明确指定别的规则，我后续会默认这样做：

1. 所有文本文件使用 `UTF-8`
2. 所有文本文件优先使用 `LF`
3. skill 文件名默认优先用 ASCII
4. frontmatter 默认只写 `name` 和 `description`
5. 只创建真正需要的 `scripts/`、`references/`、`assets/`
6. 长说明拆到 `references/`，不把 `SKILL.md` 写得过长
7. 新增脚本会先跑通，再交付

如果你下一步要我正式创建某个新 skill，只要给我这四项信息就够了：
- skill 目标
- 典型触发语句
- 是否需要 `scripts/`、`references/`、`assets/`
- 是否需要最终打包成 `.skill`
