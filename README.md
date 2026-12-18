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

## 云端部署（Streamlit Community Cloud，免费）

部署后是一个固定网址，电脑关机也能访问，不再依赖内网穿透。

### 已做的适配

- `data/vectors.npy`：1006 条知识块的向量矩阵（3.9 MB，已 L2 归一化），行顺序与 `chunks.jsonl` 一致。
  程序检测到这个文件就用内存矩阵算余弦相似度，不再需要 Milvus 服务。
- `app/config.py`：密钥按 `st.secrets` → 环境变量 → `.env` 顺序读取；
  `config.yaml` 里写死的 `D:/毕业设计/...` 在云端自动回退到项目内同名目录。
- `requirements.txt` 已精简为云端必需项（去掉 torch、transformers、pymupdf、pymilvus 等）。
  本地重建索引时改用 `requirements-dev.txt`。

### 部署步骤

1. 在 GitHub 新建一个仓库，把本目录推送上去（`.env`、Milvus 库文件、tools 已被 `.gitignore` 排除）。
2. 打开 <https://share.streamlit.io>，用 GitHub 账号登录，点 **New app**。
3. Repository 选刚建的仓库，Branch 填 `main`，**Main file path 填 `app/ui.py`**。
4. 展开 **Advanced settings → Secrets**，粘贴：

   ```toml
   DASHSCOPE_API_KEY = "sk-你的百炼密钥"
   DASHSCOPE_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
   ```

5. 点 **Deploy**，首次构建约 3～5 分钟。拿到网址后再回到 Secrets 追加一行，二维码就会指向公网地址：

   ```toml
   PUBLIC_URL = "https://你的应用名.streamlit.app"
   ```

### 免费版的两个限制

- 应用空闲约 12 分钟会休眠，再次访问需等 20～40 秒唤醒；
- 容器重启后本地写入的文件会丢失——本系统只读 `data/` 下的静态文件，不受影响。

