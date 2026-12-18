# 基于国产 RAG 的口腔健康科普智能问答系统

毕业设计项目：Python 3.11 + Milvus + 国产大模型 API + Streamlit，
本地文档（PDF/Word）解析 → 分块 → 向量化入库 → 语义检索 → 定制提示词生成 → 带出处的科普回答，
并支持按城市与诊疗项目推荐口腔诊疗机构。

## 环境

- 解释器：`D:\Anaconda\envs\rag_dental\python.exe`（Python 3.11.18，conda 环境 `rag_dental`）
- 已安装：pymilvus 3.0.3、pymupdf 2.1、python-docx、torch 2.15.0(CPU)、transformers、
  sentence-transformers 6.3.0、openai、streamlit 1.67.0、pandas、jieba、rank_bm25

激活环境（PowerShell）：

```
& 'D:\Anaconda\Scripts\activate.bat' rag_dental
```

或直接用绝对路径调用，不必激活：

```
D:\Anaconda\envs\rag_dental\python.exe scripts\check_env.py
```

## 目录

```
D:\毕业设计
├─ app\            界面与服务入口
├─ config.yaml     全局参数（分块、检索、模型、拒答阈值）
├─ .env            密钥（由 .env.example 复制而来，勿提交）
├─ data\           分块结果、向量库文件、机构表、测试集
├─ knowledge\      原始语料（pdf\、docx\）
├─ models\         本地向量化模型
├─ scripts\        建库、检索、评估脚本
├─ tests\          测试用例
├─ docs\           论文与开题材料
└─ logs\           运行日志
```

## 快速开始

1. `.env` 已填好阿里云百炼 Key（`DASHSCOPE_API_KEY`），可用 `scripts\check_api.py` 自检；
2. 把科普语料放进 `knowledge\`（PDF、Word 都支持）；
3. 向量化走百炼 `text-embedding-v3`（1024 维），**无需下载本地 BGE 模型**；
   若要改成本地模型，把 `config.yaml` 里 `embedding.provider` 改成 `local`；
4. 按顺序跑：解析分块 → 向量化入库 → 检索测试 → 启动界面。

## 设计要点（对应任务书）

- 分块 300～500 字、重叠 50～80 字；Top-5 召回；相似度低于 0.45 直接拒答；
- 提示词限定只依据检索片段作答，回答须标注来源，不做诊断、不开药、不承诺疗程与费用；
- 机构推荐先做“地区 + 诊疗项目 + 机构类型”结构化过滤，再语义排序，返回 3～5 家并标注来源与采集日期。
