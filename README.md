# MailPilot

一个基于 LangGraph 和 Streamlit 的邮件自动处理 AI Agent 框架，默认提供可直接演示的 Mock 邮件源，并预留了真实 Gmail API、BERT 紧急度模型和回复生成模块的扩展接口。

## 目标能力

- 通过 `MailProvider` 抽象拉取邮件，当前支持 `Mock` 和 `Gmail`
- 通过 `LangGraph` 编排处理流程，节点职责清晰，便于替换和插拔
- 进行标签分类、紧急度分析、日程提取、回复草稿生成
- 提供 `Streamlit` 可视化前端，方便演示和人工审核
- 预留公开邮件数据集微调 BERT 的训练入口

## 目录结构

```text
mailpilot/
  agent/         # LangGraph 状态定义、服务装配、工作流
  classifiers/   # 邮件标签分类器
  extractors/    # 日程提取器
  providers/     # 邮件来源适配层（Mock / Gmail）
  responders/    # 回复草稿生成器
  training/      # BERT 紧急度模型训练脚本
data/
  sample_emails.json
app.py           # Streamlit 前端入口
```

## 快速开始

1. 安装基础依赖

```bash
pip install -e .
```

2. 如果要接 Gmail API

```bash
pip install -e ".[gmail]"
```

3. 如果要接 Transformers / BERT

```bash
pip install -e ".[ml]"
```

4. 启动前端

```bash
streamlit run app.py
```

默认会读取 `data/sample_emails.json` 作为演示数据，无需真实账号即可跑通完整工作流。

## Gmail 接入

1. 在 Google Cloud Console 创建 OAuth 客户端
2. 将凭据文件放到 `secrets/gmail_client_secret.json`
3. 首次运行时会自动触发 OAuth 授权并生成 `secrets/gmail_token.json`
4. 在左侧侧边栏将 Provider 切换为 `gmail`

## 紧急度模型接入

框架内置两种模式：

- `keyword`：默认启用，无需额外模型
- `transformers`：加载本地或 Hugging Face 上的序列分类模型

如果你已经用公开邮件数据集训练了 BERT，只需要把模型目录填到前端的 `Urgency model` 输入框，或通过环境变量 `MAILPILOT_URGENCY_MODEL_NAME` 指定即可。

## 训练 BERT 紧急度模型

训练脚本入口：

```bash
python -m mailpilot.training.urgency --dataset path/to/urgency_dataset.csv --output-dir models/urgency-bert
```

数据集格式要求：

- CSV 文件
- 必须包含 `text` 和 `label` 两列
- `label` 建议使用 `low` / `medium` / `high`

## 扩展建议

- 新增企业邮箱适配器时，只需实现 `MailProvider.fetch_messages`
- 更换标签分类器时，只需实现 `BaseLabelClassifier.classify`
- 更换紧急度模型时，只需实现 `UrgencyAnalyzer.predict`
- 接入真实大模型回复时，只需替换 `ReplyGenerator.generate`

## 当前默认策略

为了让框架开箱可跑，当前默认实现采用：

- 规则标签分类
- 关键词紧急度分析
- 基于时间表达式的日程提取
- 模板化回复生成

这些实现都是占位但可运行的版本，适合后续逐步替换成你的真实模型和业务规则。
