# MedicalAgent Pro 智能医疗导诊系统项目执行方案

## 一、项目概述

### 1. 项目定位

MedicalAgent Pro 是一个基于 Python、FastAPI、LangGraph、RAG、LoRA 微调和多 Agent 协作架构构建的智能医疗导诊系统。系统面向医院线上咨询、科室推荐、挂号预约、检查说明和报告解读等场景，提供多轮对话式医疗服务入口。

项目采用“轻量级多 Agent + RAG 知识检索 + LoRA 能力增强”的技术路线，先完成可运行的导诊闭环，再逐步增强知识库、挂号工具、评估体系和微调能力。

### 2. 项目目标

1. 实现一个可运行的医疗导诊对话系统，支持用户通过自然语言描述症状并获得科室 Top3 推荐。
2. 基于 LangGraph 构建轻量级多 Agent 工作流，实现任务识别、导诊分诊、知识检索和挂号预约协作。
3. 接入 Redis 保存多轮会话上下文，支持连续追问、槽位补充和状态恢复。
4. 建设医疗知识库 RAG 系统，支持科室介绍、检查说明、挂号流程和常见问题检索。
5. 使用 MySQL 模拟用户、科室、医生、排班和预约数据，实现基础挂号、改约、取消预约流程。
6. 引入 AgentTrace 记录执行链路，方便调试、演示和评估。
7. 构建评估集，统计意图识别、槽位提取、科室推荐、RAG 检索和端到端响应效果。
8. 在基础系统稳定后，引入 Qwen2.5-7B + LLaMA-Factory 进行 LoRA 微调，对医疗意图识别和科室推荐能力做增强实验。

### 3. 核心技术栈

| 类型 | 技术 |
| --- | --- |
| 后端服务 | Python、FastAPI |
| Agent 编排 | LangGraph |
| 大模型 | Qwen2.5 |
| 知识库检索 | RAG、Milvus、Embedding、Rerank |
| 缓存与会话 | Redis |
| 业务数据 | MySQL |
| 微调 | LoRA、LLaMA-Factory |
| 评估 | RAGAS、自定义测试集 |
| 部署 | Docker、Docker Compose |
| 可观测性 | AgentTrace、日志、trace_id |

## 二、总体架构

### 1. 系统链路

```text
用户输入
  ↓
FastAPI 接口
  ↓
Redis 会话管理
  ↓
LangGraph 多 Agent 工作流
  ↓
Supervisor Agent 任务调度
  ├─ Triage Agent 导诊分诊
  ├─ Knowledge Agent 医疗知识检索
  └─ Appointment Agent 挂号预约
  ↓
Supervisor Agent 汇总结果并进行安全校验
  ↓
返回最终回答 + trace_id
```

### 2. 四类 Agent 职责

| Agent | 职责 |
| --- | --- |
| Supervisor Agent | 负责意图识别、任务路由、上下文管理、最终回复整合和医疗安全兜底 |
| Triage Agent | 负责症状分析、槽位填充、危险信号识别和科室 Top3 推荐 |
| Knowledge Agent | 负责 RAG 检索医疗知识库，支撑科室介绍、检查说明、报告解读和流程问答 |
| Appointment Agent | 负责医生排班查询、预约创建、改约、取消预约等挂号工具调用 |

### 3. 数据存储设计

| 存储 | 用途 |
| --- | --- |
| Redis | 保存 session_id、对话历史、临时槽位、上下文缓存 |
| MySQL | 保存用户、科室、医生、排班、预约记录、AgentTrace |
| Milvus | 保存医疗知识向量，用于 RAG 检索 |
| 本地文件或对象存储 | 保存知识库原始文件、报告文本、PDF、图片和评估集 |

## 三、功能范围

### 1. MVP 必做功能

1. `POST /api/chat` 多轮对话接口。
2. 支持 `session_id` 识别用户会话。
3. 支持导诊场景：症状描述、槽位补充、科室 Top3 推荐。
4. 支持 Redis 保存上下文。
5. 支持基础医疗知识库 RAG 检索。
6. 支持返回 `trace_id`，用于查看 Agent 执行链路。
7. 支持医疗安全提示，避免确诊式表达。

### 2. 第二阶段增强功能

1. `/appointment/create` 创建预约。
2. `/appointment/reschedule` 改约。
3. `/appointment/cancel` 取消预约。
4. `/report/explain` 报告解读。
5. `/admin/knowledge/import` 导入知识库。
6. `/admin/eval` 运行评估集并输出指标。

### 3. 暂不纳入首版范围

1. 真实医院 HIS、排班、支付系统对接。
2. 图片报告 OCR 自动识别。
3. 线上真实医疗诊断。
4. 大规模 10w+ 数据一次性建设。
5. 复杂权限后台和多租户系统。

## 四、模块设计

### 1. 后端目录建议

```text
app/
  main.py
  api/
    chat.py
    appointment.py
    report.py
    admin.py
  graph/
    medical_graph.py
    state.py
  agents/
    supervisor.py
    triage.py
    knowledge.py
    appointment.py
  services/
    llm.py
    redis_store.py
    mysql.py
    milvus_store.py
    rag.py
    rerank.py
    trace.py
  schemas/
    chat.py
    appointment.py
    report.py
  tools/
    appointment_tools.py
    department_tools.py
  data/
    knowledge/
    eval/
  scripts/
    import_knowledge.py
    run_eval.py
```

### 2. LangGraph 状态设计

```python
class MedicalState(TypedDict):
    session_id: str
    user_input: str
    history: list
    intent: str
    slots: dict
    risk_flags: list
    department_candidates: list
    retrieved_docs: list
    tool_result: dict
    trace_id: str
    final_answer: str
```

### 3. 意图类型

| intent | 说明 |
| --- | --- |
| guide_patient | 导诊、科室推荐 |
| appointment_create | 创建挂号预约 |
| appointment_reschedule | 改约 |
| appointment_cancel | 取消预约 |
| report_explain | 报告解读 |
| knowledge_qa | 检查说明、流程 FAQ、科室介绍 |
| emergency | 疑似紧急风险 |
| fallback | 无法判断或超出能力范围 |

### 4. 关键接口设计

#### POST /api/chat

请求：

```json
{
  "session_id": "session_001",
  "message": "我头疼三天了，还恶心，应该挂什么科？"
}
```

响应：

```json
{
  "session_id": "session_001",
  "answer": "根据你的描述，建议优先考虑神经内科，同时可根据症状变化考虑急诊科或消化内科。若出现剧烈头痛、意识异常、肢体无力、持续呕吐等情况，请立即急诊就医。",
  "intent": "guide_patient",
  "departments": [
    {"name": "神经内科", "score": 0.91},
    {"name": "急诊科", "score": 0.76},
    {"name": "消化内科", "score": 0.63}
  ],
  "trace_id": "trace_001"
}
```

#### POST /appointment/create

用于创建预约，入参包含 `session_id`、`department`、`doctor_id`、`date`、`time_slot`。

#### POST /report/explain

用于报告解读，入参包含 `session_id`、`report_text`，由 Knowledge Agent 检索相关检查说明后生成解释。

#### POST /admin/knowledge/import

用于导入 JSONL 医疗知识数据，完成清洗、切分、向量化和写入 Milvus。

## 五、数据与知识库建设

### 1. 知识库数据类型

1. 科室介绍：科室名称、适用症状、常见疾病、就诊建议。
2. 挂号流程：预约、改约、取消、缴费、取号。
3. 检查说明：CT、MRI、血常规、胃镜、B 超等。
4. 常见问题：发热、头痛、腹痛、咳嗽、胸痛等。
5. 报告解读：常见指标含义、异常提示和就医建议。

### 2. JSONL 数据格式

```json
{
  "id": "dept_neurology_001",
  "category": "department",
  "title": "神经内科适用症状",
  "content": "神经内科主要处理头痛、头晕、癫痫、脑血管疾病、肢体麻木等问题...",
  "metadata": {
    "department": "神经内科",
    "source": "hospital_doc",
    "version": "v1"
  }
}
```

### 3. RAG 流程

```text
原始数据
  ↓
清洗去重
  ↓
语义 chunk 切分
  ↓
Embedding 向量化
  ↓
写入 Milvus
  ↓
查询召回 TopK=20
  ↓
Rerank 重排
  ↓
取 Top3~5 拼入 Prompt
  ↓
LLM 生成最终回答
```

### 4. 检索策略

1. 导诊场景优先检索 `department` 类文档。
2. 报告解读场景优先检索 `check`、`report` 类文档。
3. 流程咨询优先检索 `process`、`faq` 类文档。
4. 返回结果中保留文档 `id`、`title`、`score`，便于 trace 记录和评估。

## 六、数据库设计

### 1. MySQL 表

| 表名 | 作用 |
| --- | --- |
| users | 用户信息 |
| departments | 科室信息 |
| doctors | 医生信息 |
| doctor_schedules | 医生排班 |
| appointments | 预约记录 |
| agent_traces | Agent 执行链路 |

### 2. 核心业务字段

`departments`：`id`、`name`、`description`、`symptoms`、`created_at`。

`doctors`：`id`、`department_id`、`name`、`title`、`specialty`。

`doctor_schedules`：`id`、`doctor_id`、`date`、`time_slot`、`available_count`。

`appointments`：`id`、`user_id`、`doctor_id`、`schedule_id`、`status`、`created_at`。

`agent_traces`：`trace_id`、`session_id`、`intent`、`steps`、`latency_ms`、`created_at`。

## 七、实施计划

### 第一阶段：MVP 导诊闭环

周期：第 1 周至第 2 周

任务：

1. 搭建 FastAPI 项目骨架。
2. 实现 `POST /api/chat` 单轮接口。
3. 接入 LLM 服务，完成基础回答。
4. 定义 `MedicalState`。
5. 使用 LangGraph 实现 Supervisor、Triage、Knowledge 的基础链路。
6. 实现症状槽位提取、科室 Top3 推荐和安全提示。

交付物：

1. 可运行的导诊接口。
2. 基础 Agent 工作流。
3. 示例导诊对话。

### 第二阶段：多轮会话与 Redis

周期：第 3 周

任务：

1. 接入 Redis。
2. 保存会话历史、槽位和上下文。
3. 支持多轮追问和信息补充。
4. 实现 session 过期策略。

交付物：

1. 多轮导诊能力。
2. Redis 会话管理模块。

### 第三阶段：RAG 医疗知识库

周期：第 4 周至第 5 周

任务：

1. 准备第一版高质量医疗知识数据。
2. 统一整理为 JSONL。
3. 实现知识清洗、chunk 切分、Embedding 和 Milvus 写入。
4. 实现检索、Rerank 和 Prompt 拼接。
5. 将 Knowledge Agent 接入 RAG。

交付物：

1. 医疗知识库导入脚本。
2. Milvus 向量检索服务。
3. 支持 RAG 的导诊和知识问答。

### 第四阶段：挂号预约工具

周期：第 6 周

任务：

1. 设计 MySQL 表结构。
2. 准备模拟科室、医生、排班数据。
3. 实现排班查询、预约创建、改约和取消工具。
4. 接入 Appointment Agent。
5. 完成挂号类多轮确认流程。

交付物：

1. 预约相关接口。
2. Appointment Agent。
3. MySQL 模拟业务数据。

### 第五阶段：AgentTrace 与评估体系

周期：第 7 周

任务：

1. 为每次请求生成 `trace_id`。
2. 记录 Agent 节点、检索结果、工具调用、耗时和最终输出。
3. 构建 `test_cases.jsonl` 评估集。
4. 统计意图识别准确率、槽位提取 F1、科室推荐 Top1/Top3 准确率。
5. 使用 RAGAS 评估回答忠实度、相关性、context precision 和 context recall。

交付物：

1. AgentTrace 链路记录。
2. 评估脚本。
3. 第一版评估报告。

### 第六阶段：LoRA 微调实验

周期：第 8 周至第 9 周

任务：

1. 构建 300 至 500 条第一版医疗指令数据集。
2. 使用 Qwen2.5-7B + LLaMA-Factory 进行 LoRA 微调。
3. 优先微调医疗意图识别和科室推荐理解能力。
4. 对比微调前后指标变化。
5. 如果效果稳定，再扩展至 3000 条数据。

交付物：

1. LoRA 训练数据集。
2. 微调配置。
3. 微调前后评估对比报告。

### 第七阶段：容器化与项目交付

周期：第 10 周

任务：

1. 编写 Dockerfile。
2. 编写 Docker Compose，编排 FastAPI、Redis、MySQL、Milvus。
3. 整理环境变量和启动说明。
4. 完成 README、接口文档、架构图和演示脚本。

交付物：

1. 一键启动环境。
2. 项目说明文档。
3. 演示用例。

## 八、实现顺序

1. FastAPI + 单轮 `chat` 接口。
2. 接入 LLM，返回基础回答。
3. 接入 LangGraph，拆分 Supervisor、Triage、Knowledge Agent。
4. 接入 Redis，实现多轮上下文。
5. 准备科室知识库，接入 Milvus RAG。
6. 实现科室推荐 Top3。
7. 接入 MySQL，模拟挂号、改约、排班。
8. 增加 Appointment Agent。
9. 增加 AgentTrace。
10. 构建评估集和指标统计。
11. 做 LoRA 微调和对比实验。
12. 使用 Docker Compose 完成一键启动。

## 九、测试与验收标准

### 1. 功能测试

1. 用户输入症状后，系统能识别导诊意图。
2. 症状信息不足时，系统能主动追问。
3. 症状信息充分时，系统能返回 Top3 科室推荐。
4. 多轮对话中，系统能记住前文信息。
5. 报告解读问题能调用 Knowledge Agent 检索相关知识。
6. 挂号请求能查询排班并完成模拟预约。
7. 每次请求都能返回 `trace_id`。

### 2. 安全测试

1. 输出不得使用“你已经确诊为”等确诊式表达。
2. 遇到胸痛、呼吸困难、意识障碍、大出血、高热不退等危险信号时，必须提示立即急诊。
3. 报告解读必须提示结合医生判断。
4. 对超出能力范围的问题，应说明无法替代医生诊断。

### 3. 指标验收

| 指标 | 目标 |
| --- | --- |
| 意图识别准确率 | 第一版不低于 85% |
| 槽位提取 F1 | 第一版不低于 80% |
| 科室推荐 Top3 准确率 | 第一版不低于 85%，优化后冲刺 95% |
| RAG Recall@K | K=20 时不低于 85% |
| 平均响应时间 | 常规请求控制在 5 秒以内 |
| trace 覆盖率 | 100% 请求生成 trace_id |

## 十、风险与应对

| 风险 | 表现 | 应对 |
| --- | --- | --- |
| 医疗回答风险 | 模型输出过度诊断或误导用户 | Supervisor 内置安全校验，统一安全提示模板 |
| RAG 数据质量不足 | 检索结果不准，影响推荐 | 优先建设高质量小规模数据，再逐步扩充 |
| Agent 过度复杂 | 工作流难维护、调试困难 | 保持 4 个 Agent，不再拆碎角色 |
| 微调收益不明显 | LoRA 后指标提升有限 | 微调只用于意图识别和科室推荐，不替代 RAG |
| 响应速度慢 | 多节点调用导致延迟高 | 缓存会话和常见检索结果，限制 TopK 和 Prompt 长度 |
| 业务数据不真实 | 预约演示可信度不足 | 设计合理模拟数据，清楚标注为演示环境 |

## 十一、项目交付清单

1. FastAPI 后端源码。
2. LangGraph 多 Agent 工作流代码。
3. Redis 会话管理模块。
4. Milvus RAG 知识库导入与检索模块。
5. MySQL 表结构和模拟数据。
6. Appointment 工具调用模块。
7. AgentTrace 链路记录模块。
8. 评估集与评估脚本。
9. LoRA 数据集样例与训练配置。
10. Docker Compose 部署文件。
11. README、接口文档、架构说明和演示用例。

## 十二、最终效果描述

项目完成后，用户可以通过统一对话入口描述症状、咨询检查说明、查询科室和完成模拟挂号。系统能够在多轮对话中保存上下文，根据用户输入动态路由到不同 Agent，并结合 RAG 检索结果生成安全、克制、可执行的医疗服务建议。

最终项目亮点包括：

1. 基于 LangGraph 的轻量级四 Agent 医疗协作架构。
2. RAG + LoRA 双路径增强，分别解决知识可信补充和医疗意图理解问题。
3. 支持导诊、科室推荐、报告解读、预约挂号等多场景闭环。
4. 支持 AgentTrace 链路追踪，具备可解释、可调试和可评估能力。
5. 具备 Docker Compose 一键部署能力，适合作为完整工程项目展示。

