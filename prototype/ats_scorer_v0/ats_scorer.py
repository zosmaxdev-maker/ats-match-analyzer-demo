#!/usr/bin/env python3
"""
ATS Resume Scorer — 通用 ATS 简历评分系统
================================================

模拟主流 ATS (Applicant Tracking System) 的解析与排序逻辑,对一份简历针对某个 JD
(Job Description) 进行 0-100 打分,并输出缺失关键词和可执行的改进建议。

打分维度 (Weight):
  1. Keyword Match      40%  — JD 关键词在简历中的覆盖率 (硬技能加权)
  2. Parseability       20%  — 能否被 ATS 正确解析 (单栏、无表格/图片、标准章节)
  3. Content Quality    20%  — 量化成果、强动词、要点结构、篇幅
  4. Searchability      20%  — 联系信息、职位标题、日期、章节完整度

用法:
  python ats_scorer.py --resume resume.pdf --jd job.txt
  python ats_scorer.py --resume resume.docx --jd job.txt --json out.json
  python ats_scorer.py --resume resume.pdf            # 仅做格式/可解析性体检(无 JD)

依赖: pdfplumber (PDF), python-docx (docx)。纯 txt 简历无需额外依赖。
"""

import argparse
import json
import os
import re
import sys
from collections import Counter

# --------------------------------------------------------------------------- #
# 1. 文本提取
# --------------------------------------------------------------------------- #

def extract_resume(path):
    """返回 dict: {text, source, structure_flags}
    structure_flags 记录 ATS 可解析性相关的结构问题。"""
    ext = os.path.splitext(path)[1].lower()
    flags = {"tables": 0, "images": 0, "text_boxes": 0, "columns_hint": False,
             "pages": None, "extractable": True}
    text = ""

    if ext == ".pdf":
        try:
            import pdfplumber
        except ImportError:
            sys.exit("需要 pdfplumber: pip install pdfplumber --break-system-packages")
        with pdfplumber.open(path) as pdf:
            flags["pages"] = len(pdf.pages)
            parts = []
            for page in pdf.pages:
                parts.append(page.extract_text() or "")
                # 表格会破坏 ATS 解析顺序
                try:
                    flags["tables"] += len(page.find_tables())
                except Exception:
                    pass
                flags["images"] += len(page.images)
                # 多栏启发式: 若同一行存在大间隔的两簇文字
                words = page.extract_words()
                if _looks_multicolumn(words, page.width):
                    flags["columns_hint"] = True
            text = "\n".join(parts)
        if len(text.strip()) < 50:
            flags["extractable"] = False  # 大概率是扫描件/图片型 PDF

    elif ext == ".docx":
        try:
            import docx
        except ImportError:
            sys.exit("需要 python-docx: pip install python-docx --break-system-packages")
        d = docx.Document(path)
        paras = [p.text for p in d.paragraphs]
        flags["tables"] = len(d.tables)
        # docx 里表格中的文字单独取出
        for t in d.tables:
            for row in t.rows:
                for cell in row.cells:
                    paras.append(cell.text)
        # 图片
        flags["images"] = sum(1 for r in d.part.rels.values()
                              if "image" in r.reltype)
        text = "\n".join(paras)
        flags["pages"] = None  # docx 无固定页数

    elif ext in (".txt", ".md"):
        with open(path, encoding="utf-8", errors="ignore") as f:
            text = f.read()
    else:
        sys.exit(f"不支持的简历格式: {ext} (支持 pdf/docx/txt/md)")

    return {"text": text, "source": ext, "flags": flags}


def _looks_multicolumn(words, page_width):
    """粗略判断页面是否疑似多栏布局。"""
    if not words or not page_width:
        return False
    mid = page_width / 2
    left = sum(1 for w in words if w["x1"] < mid * 0.85)
    right = sum(1 for w in words if w["x0"] > mid * 1.15)
    # 左右两簇都很密集 → 可能是双栏
    return left > 25 and right > 25 and right > 0.4 * left


def read_text_file(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        return f.read()


# --------------------------------------------------------------------------- #
# 2. 关键词处理
# --------------------------------------------------------------------------- #

STOPWORDS = set("""
a an the and or but if then else for to of in on at by with from as is are was were be
been being this that these those it its we you they he she i our your their his her
will would can could should may might must shall do does did have has had not no nor
so such than too very just also into over under more most other some any each every
will role team work working experience years year ability strong excellent good great
plus etc using use used used including include includes across within via per about
who what when where which while you'll we're our you our we job description requirements
responsibilities qualifications preferred required must-have nice candidate ideal looking
""".split())

# 常见硬技能 / 技术词典 — 命中这些的词权重更高(ATS 对技能关键词权重最大)
HARD_SKILLS = set(s.lower() for s in """
java python javascript typescript golang go rust c++ c# scala kotlin ruby php swift
spring spring-boot springboot kafka apache-kafka kubernetes k8s docker terraform ansible
aws azure gcp ec2 s3 lambda dynamodb rds redshift bigquery snowflake databricks
microservices grpc rest restful graphql api kafka rabbitmq redis memcached elasticsearch
postgresql mysql mongodb cassandra dynamodb nosql sql etl airflow spark hadoop flink
react angular vue node nodejs express django flask fastapi
ci/cd jenkins github gitlab circleci argocd helm prometheus grafana datadog
llm gpt rag agent agents agentic langchain langgraph pytorch tensorflow ml machine-learning
nlp embedding embeddings vector pinecone openai anthropic fine-tuning prompt
distributed systems scalability latency throughput observability sre devops
privacy compliance gdpr ccpa dma security oauth saml encryption pii
linux unix bash git agile scrum tdd unit-testing integration
""".split())

# 多词技能 (需要短语匹配)
HARD_SKILL_PHRASES = [
    "spring boot", "apache kafka", "machine learning", "deep learning",
    "distributed systems", "data pipeline", "ci/cd", "real-time", "trust and safety",
    "large language model", "multi-agent", "message queue", "event-driven",
    "infrastructure as code", "site reliability", "a/b testing", "rest api",
    "micro services", "data privacy", "feature flag", "load balancing",
]

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9\+\#\.\-/]*")


def normalize(text):
    return text.lower()


def tokenize(text):
    return [t.lower().strip(".-/") for t in TOKEN_RE.findall(text)]


def extract_jd_keywords(jd_text, top_n=30):
    """从 JD 提取关键词,区分硬技能与一般关键词,按重要性排序。"""
    norm = normalize(jd_text)
    tokens = [t for t in tokenize(jd_text) if t and t not in STOPWORDS and len(t) > 1]
    freq = Counter(tokens)

    keywords = []  # list of (term, weight, is_hard)
    seen = set()

    # 短语技能优先
    for ph in HARD_SKILL_PHRASES:
        if ph in norm and ph not in seen:
            keywords.append((ph, 3.0, True))
            seen.add(ph)

    # 单词硬技能
    for tok, c in freq.most_common():
        if tok in seen:
            continue
        if tok in HARD_SKILLS:
            keywords.append((tok, 3.0 + min(c, 3) * 0.5, True))
            seen.add(tok)

    # 其余高频名词性关键词 (一般关键词)
    for tok, c in freq.most_common():
        if tok in seen or len(tok) < 3:
            continue
        if c >= 2:  # 至少出现两次才算 JD 重点
            keywords.append((tok, 1.0 + min(c, 4) * 0.25, False))
            seen.add(tok)
        if len(keywords) >= top_n:
            break

    return keywords


def keyword_match(resume_text, jd_keywords):
    """返回 (score_0_100, matched, missing_hard, missing_soft)。"""
    norm = normalize(resume_text)
    matched, missing_hard, missing_soft = [], [], []
    total_w = sum(w for _, w, _ in jd_keywords) or 1.0
    got_w = 0.0
    for term, w, is_hard in jd_keywords:
        # 词边界匹配 (短语直接子串)
        if " " in term:
            hit = term in norm
        else:
            hit = re.search(r"(?<![A-Za-z0-9])" + re.escape(term) + r"(?![A-Za-z0-9])", norm) is not None
        if hit:
            matched.append(term)
            got_w += w
        else:
            (missing_hard if is_hard else missing_soft).append(term)
    return round(got_w / total_w * 100), matched, missing_hard, missing_soft


# --------------------------------------------------------------------------- #
# 3. 可解析性 (Parseability)
# --------------------------------------------------------------------------- #

STANDARD_SECTIONS = [
    ("experience", ["experience", "work experience", "employment", "professional experience"]),
    ("education", ["education", "academic"]),
    ("skills", ["skills", "technical skills", "technologies"]),
]

CONTACT_PATTERNS = {
    "email": re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}"),
    "phone": re.compile(r"(\+?\d[\d\-\.\s\(\)]{7,}\d)"),
    "linkedin": re.compile(r"linkedin\.com/", re.I),
}


def score_parseability(resume_text, flags):
    issues, good = [], []
    score = 100
    norm = normalize(resume_text)

    if not flags.get("extractable", True):
        score -= 60
        issues.append("简历文字无法被提取 — 很可能是扫描件/图片型 PDF,ATS 会直接读到空白。务必导出为可选中文字的 PDF。")
    if flags.get("tables"):
        score -= min(25, flags["tables"] * 12)
        issues.append(f"检测到 {flags['tables']} 个表格 — 表格会打乱 ATS 的阅读顺序,建议改用纯文本要点排版。")
    else:
        good.append("无表格,阅读顺序安全")
    if flags.get("images"):
        score -= min(15, flags["images"] * 8)
        issues.append(f"检测到 {flags['images']} 张图片/图标 — ATS 无法识别图片中的文字,关键信息不要放进图片。")
    if flags.get("columns_hint"):
        score -= 20
        issues.append("疑似多栏(双栏)排版 — 多数 ATS 会把两栏文字交错混读,强烈建议改为单栏。")
    else:
        good.append("单栏布局")

    # 章节标题
    found_sections = []
    for key, variants in STANDARD_SECTIONS:
        if any(v in norm for v in variants):
            found_sections.append(key)
    missing_sections = [k for k, _ in STANDARD_SECTIONS if k not in found_sections]
    if missing_sections:
        score -= len(missing_sections) * 8
        issues.append(f"缺少标准章节标题: {', '.join(missing_sections)} — ATS 靠标准标题归类内容。")
    else:
        good.append("包含 Experience / Education / Skills 标准章节")

    # 页数
    pages = flags.get("pages")
    if pages and pages > 2:
        score -= 8
        issues.append(f"共 {pages} 页 — SWE 简历建议 1-2 页。")

    return max(0, min(100, score)), issues, good


def score_searchability(resume_text, flags):
    issues, good = [], []
    score = 100
    contact_found = {}
    for name, pat in CONTACT_PATTERNS.items():
        contact_found[name] = bool(pat.search(resume_text))

    if not contact_found["email"]:
        score -= 25
        issues.append("未检测到邮箱 — ATS 用邮箱建立候选人档案,这是硬伤。")
    else:
        good.append("含邮箱")
    if not contact_found["phone"]:
        score -= 15
        issues.append("未检测到电话号码。")
    else:
        good.append("含电话")
    if not contact_found["linkedin"]:
        score -= 5
        issues.append("未检测到 LinkedIn 链接(可选,但建议加)。")

    # 日期 (工作时间区间)
    date_hits = re.findall(r"\b(?:19|20)\d{2}\b", resume_text)
    if len(set(date_hits)) < 2:
        score -= 15
        issues.append("工作经历日期偏少 — ATS 靠 'YYYY–YYYY' 计算工龄,每段经历都应标明起止年月。")
    else:
        good.append("含工作日期")

    return max(0, min(100, score)), issues, good, contact_found


# --------------------------------------------------------------------------- #
# 4. 内容质量 (Content Quality)
# --------------------------------------------------------------------------- #

WEAK_VERBS = set("""responsible worked helped assisted involved participated handled
dealt tried various successfully duties tasked""".split())

STRONG_VERBS = set("""built designed architected led launched shipped reduced increased
optimized scaled migrated automated implemented developed delivered drove owned
spearheaded improved cut accelerated streamlined engineered deployed mentored""".split())

FIRST_PERSON = re.compile(r"(?<![A-Za-z])(i|me|my|we|our)(?![A-Za-z])", re.I)


def score_content(resume_text):
    issues, good = [], []
    score = 100
    norm = normalize(resume_text)
    words = tokenize(resume_text)
    wc = len(words)

    # 量化成果: 含数字/百分比/金额的行占比
    lines = [l for l in resume_text.splitlines() if len(l.strip()) > 25]
    if lines:
        quant_lines = sum(1 for l in lines if re.search(r"(\d+%|\$\d|\d[\d,\.]*\s?(x|×|k|m|million|billion|users|txns|requests|ms|qps|tps)|\b\d{2,})", l, re.I))
        quant_ratio = quant_lines / len(lines)
        if quant_ratio < 0.25:
            score -= 25
            issues.append(f"量化成果偏少 (只有约 {round(quant_ratio*100)}% 的要点带数字) — ATS 之后的人工筛选偏好量化结果,如 '降低延迟 60%'、'处理 7M+ 交易'。")
        else:
            good.append(f"约 {round(quant_ratio*100)}% 要点含量化数据")

    # 强/弱动词
    weak = [w for w in words if w in WEAK_VERBS]
    strong = [w for w in words if w in STRONG_VERBS]
    if len(strong) < 4:
        score -= 15
        issues.append("强动作动词偏少 — 多用 Built / Designed / Led / Reduced / Scaled 等开头要点。")
    else:
        good.append(f"含 {len(strong)} 个强动词")
    if weak:
        score -= min(12, len(weak) * 3)
        issues.append(f"出现弱表述 ({', '.join(sorted(set(weak))[:5])}) — 替换为具体动作动词。")

    # 第一人称
    fp = FIRST_PERSON.findall(resume_text)
    if len(fp) > 3:
        score -= 8
        issues.append("出现第一人称 (I/my/we) — 简历惯例省略主语,直接用动词开头。")

    # 篇幅
    if wc < 250:
        score -= 15
        issues.append(f"内容偏短 (~{wc} 词) — 可能信息不足,难以命中关键词。")
    elif wc > 1100:
        score -= 8
        issues.append(f"内容偏长 (~{wc} 词) — 建议精简到 1-2 页。")
    else:
        good.append(f"篇幅适中 (~{wc} 词)")

    return max(0, min(100, score)), issues, good


# --------------------------------------------------------------------------- #
# 5. 汇总
# --------------------------------------------------------------------------- #

WEIGHTS = {"keyword": 0.40, "parseability": 0.20, "content": 0.20, "searchability": 0.20}


def grade(score):
    if score >= 85: return "A — 可直接投递"
    if score >= 75: return "B — 小幅优化后投递"
    if score >= 60: return "C — 需补关键词/改格式"
    return "D — 需大改"


def run(resume_path, jd_path=None, top_n=30):
    r = extract_resume(resume_path)
    text, flags = r["text"], r["flags"]

    parse_s, parse_issues, parse_good = score_parseability(text, flags)
    search_s, search_issues, search_good, contact = score_searchability(text, flags)
    content_s, content_issues, content_good = score_content(text)

    result = {
        "resume": os.path.basename(resume_path),
        "components": {
            "parseability": {"score": parse_s, "issues": parse_issues, "good": parse_good},
            "searchability": {"score": search_s, "issues": search_issues, "good": search_good,
                              "contact": contact},
            "content": {"score": content_s, "issues": content_issues, "good": content_good},
        },
    }

    if jd_path:
        jd_text = read_text_file(jd_path)
        jd_kws = extract_jd_keywords(jd_text, top_n=top_n)
        kw_s, matched, miss_hard, miss_soft = keyword_match(text, jd_kws)
        result["components"]["keyword"] = {
            "score": kw_s, "matched": matched,
            "missing_hard_skills": miss_hard, "missing_keywords": miss_soft,
            "jd_keywords": [k for k, _, _ in jd_kws],
        }
        overall = round(
            kw_s * WEIGHTS["keyword"] + parse_s * WEIGHTS["parseability"]
            + content_s * WEIGHTS["content"] + search_s * WEIGHTS["searchability"]
        )
    else:
        # 无 JD: 把 keyword 权重按比例分给其余三项
        w = {"parseability": 0.34, "content": 0.33, "searchability": 0.33}
        overall = round(parse_s * w["parseability"] + content_s * w["content"]
                        + search_s * w["searchability"])

    result["overall"] = overall
    result["grade"] = grade(overall)
    return result


# --------------------------------------------------------------------------- #
# 6. 报告输出
# --------------------------------------------------------------------------- #

def print_report(res):
    C = res["components"]
    line = "=" * 64
    print(line)
    print(f"  ATS 评分报告 — {res['resume']}")
    print(line)
    print(f"\n  总分: {res['overall']}/100   评级: {res['grade']}\n")
    print("  分项得分:")
    if "keyword" in C:
        print(f"    • 关键词匹配  Keyword Match     {C['keyword']['score']:>3}/100  (权重 40%)")
    print(f"    • 可解析性    Parseability      {C['parseability']['score']:>3}/100  (权重 {'20' if 'keyword' in C else '34'}%)")
    print(f"    • 内容质量    Content Quality   {C['content']['score']:>3}/100  (权重 {'20' if 'keyword' in C else '33'}%)")
    print(f"    • 可检索性    Searchability     {C['searchability']['score']:>3}/100  (权重 {'20' if 'keyword' in C else '33'}%)")

    if "keyword" in C:
        kw = C["keyword"]
        print("\n  ── 关键词匹配 ──")
        if kw["missing_hard_skills"]:
            print(f"    ❌ 缺失硬技能关键词 (优先补): {', '.join(kw['missing_hard_skills'])}")
        if kw["missing_keywords"]:
            print(f"    ⚠️  缺失一般关键词: {', '.join(kw['missing_keywords'][:15])}")
        if not kw["missing_hard_skills"] and not kw["missing_keywords"]:
            print("    ✅ JD 关键词覆盖良好")

    print("\n  ── 需改进 ──")
    any_issue = False
    for name in ["parseability", "searchability", "content"]:
        for iss in C[name]["issues"]:
            print(f"    ✗ {iss}")
            any_issue = True
    if not any_issue:
        print("    ✅ 无重大问题")

    print("\n  ── 已做对 ──")
    for name in ["parseability", "searchability", "content"]:
        for g in C[name]["good"]:
            print(f"    ✓ {g}")
    print("\n" + line)


def main():
    ap = argparse.ArgumentParser(description="通用 ATS 简历评分系统")
    ap.add_argument("--resume", required=True, help="简历文件 (pdf/docx/txt/md)")
    ap.add_argument("--jd", help="JD 文件 (txt/md);省略则只做格式体检")
    ap.add_argument("--json", help="把结果写入指定 JSON 文件")
    ap.add_argument("--top-n", type=int, default=30, help="从 JD 提取的关键词数量")
    args = ap.parse_args()

    res = run(args.resume, args.jd, top_n=args.top_n)
    print_report(res)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print(f"\n结果已写入: {args.json}")


if __name__ == "__main__":
    main()
