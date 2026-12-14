# -*- coding: utf-8 -*-
"""预计算展示数据：为一批节点词生成搭配画像，导出为前端可直接读取的 JSON。"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from collocscope import load_corpus, analyze_word, MEASURE_ATTR, MEASURES  # noqa: E402

WORDS = [
    "cause", "achieve", "suffer", "enjoy", "commit", "avoid",
    "provide", "risk", "lead", "result", "contribute", "face",
]
CORPUS = "movie_reviews"


def rank(profile, measure):
    attr = MEASURE_ATTR[measure]
    return sorted(profile.collocates, key=lambda r: -getattr(r, attr))


def main():
    tokens = load_corpus(CORPUS)
    data = {"corpus": CORPUS, "total_tokens": len(tokens), "measures": list(MEASURES),
            "words": {}}
    for w in WORDS:
        try:
            p = analyze_word(tokens, w, window=5, min_freq=5, top=18, corpus_name=CORPUS)
        except ValueError:
            continue
        entry = p.as_dict()
        # 各度量下的前 8 名，用于展示"度量冲突"
        entry["rankings"] = {
            m: [c.word for c in rank(p, m)[:8]] for m in MEASURES
        }
        data["words"][w] = entry
        print("built:", w, "freq", p.node_frequency, "prosody", p.prosody_label)

    out = os.path.join(os.path.dirname(__file__), "..", "web", "data.js")
    with open(out, "w", encoding="utf-8") as f:
        f.write("// 由 src/build_showcase.py 自动生成，请勿手工编辑\n")
        f.write("window.SHOWCASE = ")
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write(";\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
