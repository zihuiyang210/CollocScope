# -*- coding: utf-8 -*-
"""CollocScope 核心引擎单元测试"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from collocscope import (  # noqa: E402
    _contingency, pmi, t_score, log_likelihood, dice,
    analyze_word, POSITIVE_WORDS, NEGATIVE_WORDS,
)


def test_contingency():
    a, b, c, d = _contingency(10, 20, 5, 100)
    assert (a, b, c, d) == (5, 5, 15, 75)


def test_pmi_perfect_association():
    # 节点词与搭配词总是共现 -> PMI > 0
    assert pmi(10, 10, 10, 100) > 0


def test_pmi_independent():
    # 恰好独立：f(w,c) = f(w)*f(c)/N -> PMI = 0
    assert abs(pmi(10, 20, 2, 100)) < 1e-9


def test_dice_range():
    v = dice(10, 20, 5, 100)
    assert 0.0 <= v <= 1.0
    assert abs(v - 2 * 5 / 30) < 1e-9


def test_t_score_zero_when_no_joint():
    assert t_score(10, 20, 0, 100) == 0.0


def test_log_likelihood_non_negative():
    assert log_likelihood(10, 20, 5, 100) >= 0


def test_analyze_word_on_toy_corpus():
    # 构造一个小语料：good 总与 wonderful 共现，确保出现积极搭配
    tokens = []
    for _ in range(20):
        tokens += ["a", "good", "wonderful", "film"]
        tokens += ["a", "terrible", "awful", "film"]
    p = analyze_word(tokens, "good", window=3, min_freq=1, top=10,
                     positive=POSITIVE_WORDS, negative=NEGATIVE_WORDS)
    assert p.node_frequency == 20
    assert p.prosody_label in ("积极语义韵", "混合语义韵", "消极语义韵", "中性 / 无明显语义韵")
    assert any(c.word == "wonderful" for c in p.collocates)


if __name__ == "__main__":
    import pytest
    sys.exit(pytest.main([__file__, "-q"]))
