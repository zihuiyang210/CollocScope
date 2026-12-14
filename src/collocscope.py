# -*- coding: utf-8 -*-
"""
CollocScope / 语伴 —— 搭配强度与语义韵可视化分析器
====================================================

解决的语言学问题
----------------
语料库语言学的核心问题之一（Firth, 1957; Sinclair, 1991）：
    "You shall know a word by the company it keeps."
两个词频繁共现，究竟是**真正的搭配**（collocation）还是**偶然巧合**？
不同的关联度量（Mutual Information / t-score / Log-likelihood / Dice）
给出的排序常常相互矛盾——这是词典编纂、二语词汇教学和自然语言处理
中真实存在的专业难题。

本工具提供：
  1. 四种关联度量的并排计算与对比；
  2. 语义韵（semantic prosody, Louw 1993）检测：节点词的搭配词
     整体偏向积极还是消极；
  3. 词项画像（word profile）：可导出为 JSON 供可视化使用。

依赖：nltk（语料库数据需本地已安装 brown / movie_reviews）
用法：
    python src/collocscope.py --word fail --corpus brown --top 15
    python src/collocscope.py --word love --export ../data/showcase.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, asdict
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

import nltk
from nltk.corpus import brown, movie_reviews


# --------------------------------------------------------------------------- #
# 1. 语料库访问层
# --------------------------------------------------------------------------- #

CORPORA = {
    "brown": lambda: list(brown.words()),
    "brown-news": lambda: list(brown.words(categories="news")),
    "movie_reviews": lambda: list(movie_reviews.words()),
}


def load_corpus(name: str) -> List[str]:
    """载入语料并统一小写、滤掉纯标点，返回词元列表。"""
    if name not in CORPORA:
        raise ValueError("未知语料: %s，可选: %s" % (name, ", ".join(CORPORA)))
    words = [w.lower() for w in CORPORA[name]()]
    return [w for w in words if re.search(r"[a-z]", w)]


# --------------------------------------------------------------------------- #
# 2. 关联度量（Association Measures）
# --------------------------------------------------------------------------- #

def _contingency(node_freq: int, coll_freq: int, joint: int, total: int) -> Tuple[int, int, int, int]:
    """构造 2x2 列联表 (a, b, c, d)。

              collocate   ¬collocate
    node          a            b
    ¬node         c            d
    """
    a = joint
    b = node_freq - a
    c = coll_freq - a
    d = total - a - b - c
    return a, b, c, d


def pmi(node_freq: int, coll_freq: int, joint: int, total: int) -> float:
    """点互信息：衡量两个词共现超出独立期望的程度。对低频词极敏感。"""
    if joint <= 0 or node_freq <= 0 or coll_freq <= 0:
        return 0.0
    p_joint = joint / total
    p_indep = (node_freq / total) * (coll_freq / total)
    return math.log2(p_joint / p_indep)


def t_score(node_freq: int, coll_freq: int, joint: int, total: int) -> float:
    """t 分数：偏向高频搭配，结果稳定，适合_tail_词表。"""
    if joint <= 0:
        return 0.0
    expected = node_freq * coll_freq / total
    return (joint - expected) / math.sqrt(joint)


def log_likelihood(node_freq: int, coll_freq: int, joint: int, total: int) -> float:
    """对数似然比 G²：统计上最稳健的搭配度量，对高低频词都表现良好。"""
    a, b, c, d = _contingency(node_freq, coll_freq, joint, total)
    def cell_entropy(obs: int, exp: float) -> float:
        if obs <= 0:
            return 0.0
        return obs * math.log(obs / exp) if exp > 0 else 0.0
    n1, n2 = a + b, c + d
    r1, r2 = a + c, b + d
    e1, e2 = n1 * r1 / total, n1 * r2 / total
    e3, e4 = n2 * r1 / total, n2 * r2 / total
    return 2.0 * (cell_entropy(a, e1) + cell_entropy(b, e2)
                  + cell_entropy(c, e3) + cell_entropy(d, e4))


def dice(node_freq: int, coll_freq: int, joint: int, total: int) -> float:
    """Dice 系数：共现次数占两词频次之和的比例，取值 [0, 1]。"""
    if node_freq + coll_freq <= 0:
        return 0.0
    return 2.0 * joint / (node_freq + coll_freq)


MEASURES = {
    "PMI": pmi,
    "t-score": t_score,
    "Log-likelihood": log_likelihood,
    "Dice": dice,
}

MEASURE_NOTE = {
    "PMI": "偏好低频、专属搭配；数据稀疏时不稳定",
    "t-score": "偏好高频搭配；排序稳定，适合教学词表",
    "Log-likelihood": "统计最稳健；兼顾高低频，推荐默认使用",
    "Dice": "直观的共现比例，便于解释",
}


# --------------------------------------------------------------------------- #
# 3. 语义韵（Semantic Prosody）
# --------------------------------------------------------------------------- #

# 功能词停用表：搭配分析中通常不把冠词/介词当作有意义的搭配词
STOPWORDS = set("""
a an the and or but if then of to in on at by for with from as is are was were
be been being this that these those it its he she they them his her their we
you i me my our your who whom which what when where why how do does did done
have has had will would can could shall should may might must not no nor so
than too very more most some any all each every one two there here about into
over under again further only own same such also upon out up down off
""".split())

# 极性词典（教学演示用；可通过 --lexicon 替换为更大规模词典）
POSITIVE_WORDS = set("""
good great wonderful excellent amazing beautiful happy joy love likes enjoy
success successful succeed win winner benefit beneficial helpful positive
strong brave kind nice pleasant perfect best better hope peaceful comfortable
clever intelligent excellent favorable approve approval achievements triumph
victory valuable excellent brilliant outstanding generous friendly warm gentle
""".split())

NEGATIVE_WORDS = set("""
bad terrible awful horrible ugly sadness anger hate dislikes suffering pain
failure fail failed losing loser harm harmful negative weak coward cruel
worst disaster dangerous risk problems trouble crimes violent terrible
difficult harsh severe criticize criticism oppose opposition concern worried
decline defeat damage destruction threaten threat tragic evil hostile
""".split())


def load_lexicon(path: Optional[str] = None) -> Tuple[set, set]:
    """从 JSON 文件载入自定义极性词典。格式: {"positive": [...], "negative": [...]}"""
    if not path:
        return POSITIVE_WORDS, NEGATIVE_WORDS
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return set(w.lower() for w in data["positive"]), set(w.lower() for w in data["negative"])


@dataclass
class Collocate:
    word: str
    frequency: int
    joint: int
    pmi: float
    t_score: float
    log_likelihood: float
    dice: float
    polarity: str  # positive / negative / neutral

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class WordProfile:
    node: str
    corpus: str
    total_tokens: int
    node_frequency: int
    collocates: List[Collocate]
    prosody_score: float
    prosody_label: str
    pos_share: float
    neg_share: float
    note: str

    def as_dict(self) -> dict:
        d = asdict(self)
        return d


def analyze_word(
    tokens: Sequence[str],
    node: str,
    window: int = 5,
    min_freq: int = 3,
    top: int = 20,
    corpus_name: str = "brown",
    positive: Optional[set] = None,
    negative: Optional[set] = None,
) -> WordProfile:
    """分析单个节点词的搭配与语义韵。

    参数
    ----
    tokens     : 语料词元序列
    node       : 节点词（小写）
    window     : 左右各取多少个词作为共现窗口
    min_freq   : 搭配词在语料中的最小频次（过滤噪音）
    top        : 返回的搭配词数量
    """
    node = node.lower()
    positive = positive if positive is not None else POSITIVE_WORDS
    negative = negative if negative is not None else NEGATIVE_WORDS

    global_freq = Counter(tokens)
    total = len(tokens)
    node_freq = global_freq[node]
    if node_freq == 0:
        raise ValueError("词 '%s' 不在语料中" % node)

    joint = Counter()
    for i, w in enumerate(tokens):
        if w != node:
            continue
        left = tokens[max(0, i - window):i]
        right = tokens[i + 1:i + 1 + window]
        for c in left + right:
            if c != node and c not in STOPWORDS and global_freq[c] >= min_freq:
                joint[c] += 1

    rows: List[Collocate] = []
    for c, j in joint.items():
        cf = global_freq[c]
        pol = "positive" if c in positive else ("negative" if c in negative else "neutral")
        rows.append(Collocate(
            word=c, frequency=cf, joint=j,
            pmi=pmi(node_freq, cf, j, total),
            t_score=t_score(node_freq, cf, j, total),
            log_likelihood=log_likelihood(node_freq, cf, j, total),
            dice=dice(node_freq, cf, j, total),
            polarity=pol,
        ))

    # 语义韵：按共现次数加权的极性占比
    pos_joint = sum(r.joint for r in rows if r.polarity == "positive")
    neg_joint = sum(r.joint for r in rows if r.polarity == "negative")
    all_joint = pos_joint + neg_joint
    if all_joint == 0:
        score, label = 0.0, "中性 / 无明显语义韵"
    else:
        score = (pos_joint - neg_joint) / all_joint
        if score > 0.35:
            label = "积极语义韵"
        elif score < -0.35:
            label = "消极语义韵"
        else:
            label = "混合语义韵"

    # 默认按对数似然排序（统计最稳健）
    rows.sort(key=lambda r: (-r.log_likelihood, -r.joint))
    return WordProfile(
        node=node, corpus=corpus_name, total_tokens=total,
        node_frequency=node_freq, collocates=rows[:top],
        prosody_score=round(score, 4), prosody_label=label,
        pos_share=round(pos_joint / all_joint, 4) if all_joint else 0.0,
        neg_share=round(neg_joint / all_joint, 4) if all_joint else 0.0,
        note="语义韵由内置极性词典计算，仅作教学演示；可替换词典。",
    )


MEASURE_ATTR = {
    "PMI": "pmi",
    "t-score": "t_score",
    "Log-likelihood": "log_likelihood",
    "Dice": "dice",
}


def rank_by(profile: WordProfile, measure: str) -> List[Collocate]:
    """按指定度量重新排序，用于展示'度量冲突'。"""
    if measure not in MEASURES:
        raise ValueError("未知度量: %s" % measure)
    attr = MEASURE_ATTR[measure]
    return sorted(profile.collocates, key=lambda r: -getattr(r, attr))


# --------------------------------------------------------------------------- #
# 4. 命令行界面
# --------------------------------------------------------------------------- #

def main() -> None:
    ap = argparse.ArgumentParser(
        description="CollocScope 语伴：搭配强度与语义韵可视化分析器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--word", "-w", required=True, help="要分析的节点词（英文）")
    ap.add_argument("--corpus", "-c", default="brown", choices=list(CORPORA), help="语料库")
    ap.add_argument("--window", type=int, default=5, help="共现窗口（默认 5）")
    ap.add_argument("--top", type=int, default=15, help="显示前 N 个搭配词")
    ap.add_argument("--min-freq", type=int, default=3, help="搭配词最小频次")
    ap.add_argument("--sort", default="Log-likelihood", choices=list(MEASURES), help="排序度量")
    ap.add_argument("--export", help="导出 JSON 文件路径")
    ap.add_argument("--lexicon", help="自定义极性词典 JSON 路径")
    args = ap.parse_args()

    tokens = load_corpus(args.corpus)
    pos, neg = load_lexicon(args.lexicon)
    profile = analyze_word(tokens, args.word, args.window, args.min_freq,
                           args.top, args.corpus, pos, neg)

    print("=" * 72)
    print("CollocScope 语伴 | 节点词: %s | 语料: %s" % (profile.node, profile.corpus))
    print("语料规模: %d 词次 | 节点词频次: %d" % (profile.total_tokens, profile.node_frequency))
    print("语义韵: %s  (得分 %.3f, 积极 %.1f%% / 消极 %.1f%%)"
          % (profile.prosody_label, profile.prosody_score,
             profile.pos_share * 100, profile.neg_share * 100))
    print("=" * 72)
    print("%-18s %6s %6s %9s %9s %13s %8s %10s"
          % ("搭配词", "频次", "共现", "PMI", "t-score", "Log-likelihood", "Dice", "极性"))
    print("-" * 72)
    for r in rank_by(profile, args.sort):
        print("%-18s %6d %6d %9.3f %9.3f %13.3f %8.3f %10s"
              % (r.word, r.frequency, r.joint, r.pmi, r.t_score,
                 r.log_likelihood, r.dice, r.polarity))

    if args.export:
        os.makedirs(os.path.dirname(os.path.abspath(args.export)), exist_ok=True)
        with open(args.export, "w", encoding="utf-8") as f:
            json.dump(profile.as_dict(), f, ensure_ascii=False, indent=2)
        print("\n已导出 JSON: %s" % args.export)


if __name__ == "__main__":
    main()
