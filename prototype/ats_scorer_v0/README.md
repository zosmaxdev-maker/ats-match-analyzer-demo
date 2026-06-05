# ATS Resume Scorer — 通用 ATS 简历评分系统

模拟主流 ATS（Workday / Greenhouse / Lever 等）的解析与排序逻辑，针对某个 JD 给简历打 0–100 分，
输出**缺失关键词**和**可执行改进建议**。不依赖任何付费服务，全部本地运行。

## 安装依赖（一次）

```bash
pip install pdfplumber python-docx --break-system-packages
```

## 用法

针对某个职位打分（最常用）：

```bash
python ats_scorer.py --resume z.zheng_resume_26.pdf --jd job.txt
```

只做格式 / 可解析性体检（不需要 JD）：

```bash
python ats_scorer.py --resume z.zheng_resume_26.pdf
```

把结果存成 JSON（方便接入 jobs_pipeline.json 或后续自动化）：

```bash
python ats_scorer.py --resume resume.pdf --jd job.txt --json result.json
```

`--jd` 接受 txt / md 文件：把目标职位的 JD 原文粘贴进一个 `.txt` 即可。

## 打分维度

| 维度 | 权重 | 看什么 |
|------|------|--------|
| Keyword Match 关键词匹配 | 40% | JD 关键词在简历中的覆盖率，**硬技能加权 3 倍** |
| Parseability 可解析性 | 20% | 单栏 vs 多栏、表格、图片、扫描件、标准章节标题、页数 |
| Content Quality 内容质量 | 20% | 量化成果占比、强动作动词、弱表述、第一人称、篇幅 |
| Searchability 可检索性 | 20% | 邮箱、电话、LinkedIn、工作日期（用于算工龄） |

评级：**A ≥85 直接投** · **B 75–84 小改** · **C 60–74 补关键词** · **D <60 大改**

## 推荐工作流

1. 找到目标职位 → 把 JD 粘进 `job.txt`
2. 跑评分 → 看 `缺失硬技能关键词`
3. 让我（或用 `resume-cover-letter` skill）针对缺口**如实改写**要点
4. 重新跑分 → 迭代到 85+ → 投递

## 已知设计取舍

- 关键词词典内置常见 SWE / AI / 后端技能；偏门技术词靠 JD 词频自动识别。
- 多栏检测是启发式：若报 `疑似多栏`，说明 PDF 可能被 ATS 交错混读 —— 这是真实风险信号。
- 这是**通用 ATS 标准**，不掺入 FindJobs 项目的 5-track 打分（那是另一套"职位匹配度"逻辑）。
