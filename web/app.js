/* CollocScope 语伴 —— 前端交互逻辑（无外部依赖） */
(function () {
  "use strict";
  const DATA = window.SHOWCASE;
  if (!DATA) {
    document.body.innerHTML = "<p style='padding:40px'>数据未加载，请先运行 python src/build_showcase.py</p>";
    return;
  }

  const wordSel = document.getElementById("wordSelect");
  const measureSel = document.getElementById("measureSelect");
  const measureNote = document.getElementById("measureNote");
  const NOTES = {
    "PMI": "偏好低频、专属搭配；数据稀疏时不稳定",
    "t-score": "偏好高频搭配；排序稳定，适合教学词表",
    "Log-likelihood": "统计最稳健；兼顾高低频，推荐默认使用",
    "Dice": "直观的共现比例，便于解释"
  };
  const ATTR = { "PMI": "pmi", "t-score": "t_score", "Log-likelihood": "log_likelihood", "Dice": "dice" };
  const MEASURES = ["PMI", "t-score", "Log-likelihood", "Dice"];

  Object.keys(DATA.words).sort().forEach(function (w) {
    const o = document.createElement("option");
    o.value = w; o.textContent = w; wordSel.appendChild(o);
  });

  function stat(k, v, cls) {
    return '<div class="stat ' + (cls || "") + '"><div class="k">' + k +
      '</div><div class="v">' + v + "</div></div>";
  }

  function render() {
    const w = wordSel.value, m = measureSel.value, p = DATA.words[w];
    if (!p) return;
    measureNote.textContent = NOTES[m] || "";
    document.getElementById("measureLabel").textContent = m;

    // 概览统计
    const pos = Math.round(p.pos_share * 100), neg = Math.round(p.neg_share * 100);
    document.getElementById("profile").innerHTML = [
      stat("节点词频次", p.node_frequency),
      stat("语料规模", p.total_tokens.toLocaleString() + " 词次"),
      stat("语义韵", p.prosody_label, "pros"),
      stat("积极搭配占比", pos + "%"),
      stat("消极搭配占比", neg + "%")
    ].join("");

    // 条形图：按当前度量排序
    const attr = ATTR[m];
    const rows = p.collocates.slice().sort(function (a, b) { return b[attr] - a[attr]; });
    const max = rows.length ? (Math.max.apply(null, rows.map(function (r) { return r[attr]; })) || 1) : 1;
    document.getElementById("barChart").innerHTML = rows.map(function (r) {
      const val = r[attr];
      const wpx = Math.max(2, (val / max) * 100);
      return '<div class="bar-row"><span>' + r.word + '</span>' +
        '<div class="bar-track"><div class="bar-fill ' + r.polarity +
        '" style="width:' + wpx + '%"></div></div>' +
        '<span class="bar-val">' + (attr === "dice" ? val.toFixed(3) : val.toFixed(1)) +
        "</span></div>";
    }).join("");

    // 语义韵仪表盘
    const score = p.prosody_score;
    const angle = Math.max(-90, Math.min(90, score * 90));
    const cls = score > 0.35 ? "positive" : (score < -0.35 ? "negative" : "neutral");
    document.getElementById("prosodyGauge").innerHTML =
      '<div class="gauge-wrap"><div class="gauge"><div class="gauge-arc"></div>' +
      '<div class="gauge-mask"></div><div class="needle" style="transform:rotate(' +
      angle + 'deg)"></div></div><div class="gauge-label ' + cls + '">' + p.prosody_label +
      '</div><div style="font-size:13px;color:#5c6b7a;margin-top:4px">得分 ' +
      score.toFixed(3) + " <span style='color:#1f8a70'>(积极 " +
      (p.pos_share * 100).toFixed(0) + "%)</span> / <span style='color:#c2412f'>(消极 " +
      (p.neg_share * 100).toFixed(0) + "%)</span></div></div>";
    document.getElementById("prosodyDesc").textContent = p.note;

    // 度量冲突表：同一批词在四种度量下的名次
    const rankings = p.rankings || {};
    const allWords = [];
    MEASURES.forEach(function (mm) {
      (rankings[mm] || []).forEach(function (x) { if (allWords.indexOf(x) === -1) allWords.push(x); });
    });
    let html = "<table><thead><tr><th>搭配词</th>";
    MEASURES.forEach(function (mm) { html += "<th>" + mm + "</th>"; });
    html += "</tr></thead><tbody>";
    allWords.forEach(function (word) {
      html += '<tr><td class="word">' + word + "</td>";
      MEASURES.forEach(function (mm) {
        const idx = (rankings[mm] || []).indexOf(word);
        html += "<td>" + (idx === -1 ? "—" : "#" + (idx + 1)) + "</td>";
      });
      html += "</tr>";
    });
    html += "</tbody></table>";
    document.getElementById("rankCompare").innerHTML = html;
  }

  wordSel.addEventListener("change", render);
  measureSel.addEventListener("change", render);
  render();
})();
