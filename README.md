# CollocScope 语伴
### 词知其伴 —— 搭配强度与语义韵可视化分析器

> 《语言数据与人工智能》课程个人项目 · 杨子慧

---

## 一、项目简介

**一句话概括**：输入一个英文单词，即可看到它最爱和哪些词"做生意"，以及这个词的情感脾气是积极、消极还是中性。

### 解决的语言学问题

语料库语言学有一句名言（Firth, 1957）：

> **"You shall know a word by the company it keeps."**（观其伴，知其义）

本项目聚焦三个紧密相关的专业问题：

1. **搭配（collocation）的判定**：两个词频繁共现，究竟是稳定的语言搭配，还是偶然的统计巧合？这是词典编纂、二语词汇教学和 NLP 的共同基础问题。
2. **多种关联度量为何"吵架"**：PMI、t-score、对数似然比（Log-likelihood）、Dice 系数对同一批词的排名往往不同。本工具把四种度量并排展示，让"度量冲突"直接可见，帮助学习者理解各度量的统计取向。
3. **语义韵（semantic prosody, Louw 1993）**：有些词自身无明显褒贬，却总与某一情感色彩的词共现，从而"沾染"上这种色彩。例如 `cause` 常与 death、disease 相伴，`suffer` 更是典型的消极语义韵词。本工具用极性词典量化这种倾向。

### 创意点

- 把抽象的统计度量转化为**可交互的仪表盘与排行榜**；
- 用"**词的脾气**"这一拟人化视角讲解语义韵，适合课堂演示；
- "**度量冲突表**"直观呈现同一组搭配词在四种指标下的名次差异。

---

## 二、功能介绍

| 功能 | 说明 |
|---|---|
| 语料库分析引擎 | 基于 NLTK 的 Brown / Movie Reviews 语料库，可分析任意英文词 |
| 四种关联度量 | PMI、t-score、Log-likelihood、Dice 同时计算，支持任选其一排序 |
| 语义韵判定 | 基于极性词典计算积极/消极搭配占比，输出语义韵标签与得分 |
| 命令行工具 | 一行命令分析任意词，可导出 JSON 结果供二次开发 |
| 交互式网页 | 下拉选词、切换度量、实时条形图、语义韵仪表盘、度量冲突表 |
| 可复用设计 | 词表、语料、极性词典均可替换 |

---

## 三、运行说明

### 环境要求
- Python 3.8+
- 依赖：`nltk`

### 安装与准备
```bash
pip install nltk

python -c "import nltk; nltk.download('brown'); nltk.download('movie_reviews')"
```

### 命令行分析
```bash
# 分析 suffer 的搭配与语义韵（Movie Reviews 语料，显示前 15 个搭配词）
python src/collocscope.py --word suffer --corpus movie_reviews --top 15

# 改用 PMI 排序，并导出 JSON
python src/collocscope.py --word cause --sort PMI --export result.json

# 可选参数：--window 共现窗口、--min-freq 最小频次、--lexicon 自定义极性词典
```

输出示例（节选）：
```
CollocScope 语伴 | 节点词: suffer | 语料: movie_reviews
语义韵: 消极语义韵  (得分 -0.63, 积极 18.5% / 消极 81.5%)
搭配词        频次  共现    PMI   t-score  Log-likelihood   Dice   极性
...
```

### 本地查看网页
```bash
# 重新生成网页数据（可选）
python src/build_showcase.py

# 启动本地服务器
cd web
python -m http.server 8000
# 浏览器打开 http://localhost:8000
```

### 运行测试
```bash
python -m pytest tests/ -q
```

---

## 四、代码文件

| 文件 | 作用 |
|---|---|
| `src/collocscope.py` | 核心引擎：语料载入、四种关联度量、语义韵计算、CLI 入口 |
| `src/build_showcase.py` | 批量预计算 12 个示例词的画像，生成前端数据 |
| `web/index.html` | 网页结构：问题说明、交互分析台、运行说明 |
| `web/style.css` | 网页样式（响应式，无外部依赖） |
| `web/app.js` | 前端交互：下拉选词、条形图、仪表盘、度量冲突表 |
| `web/data.js` | 由引擎自动生成的示例数据（勿手工编辑） |
| `tests/test_collocscope.py` | 单元测试：列联表、四种度量的边界情况 |
| `examples/demo.ipynb` | Jupyter 演示：在 Notebook 中调用引擎 |
| `requirements.txt` | 依赖清单 |

---

## 五、在线演示

- **在线演示网站**：https://collocscope.app.workbuddy.host/?sharecode=S4F34N5XKI
- **GitHub 仓库**：https://github.com/zihuiyang210/CollocScope

---

## 六、理论依据

- Firth, J. R. (1957). *A synopsis of linguistic theory, 1930–1955*.
- Sinclair, J. (1991). *Corpus, Concordance, Collocation*.
- Louw, B. (1993). Irony in the text or insincerity in the writer? *Text and Technology*.
- Church, K. W., & Hanks, P. (1990). Word association norms, mutual information, and lexicography.

---

## 七、许可证

MIT License
