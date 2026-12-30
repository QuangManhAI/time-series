"""Render slides/index.html from slides/template.html, the matplotlib figures and the sales results.

Run, in order:
    .venv/bin/python "labs/Presentation_topic 2/src/sales_forecast.py"   # backtest -> backtest.json
    .venv/bin/jupyter nbconvert --to notebook --execute --inplace "labs/Presentation_topic 2/notebooks/01_sales_forecasting.ipynb"
    .venv/bin/python "labs/Presentation_topic 2/src/explain_models.py"   # formula slides -> explain.json
    .venv/bin/python "labs/Presentation_topic 2/src/build_slides.py"     # deck     -> slides/index.html

Charts are the notebook's own outputs: every code cell whose metadata has
"slide_figs": [name, ...] gives its PNG outputs, in order, as slides/figures/<name>.png.

The output is one self-contained file: figures and fonts are embedded as base64,
so the deck opens offline. Every number on the slides comes from backtest.json, eda.json or explain.json.

Placeholders in the template:
    {{FONTS}}                 @font-face rules for slides/fonts/*.ttf
    {{FIG:name}}              slides/figures/name.png as a data URI
    {{AVG:Method}}            mean MAPE over the 6 test months
    {{M8:Method}}             MAPE in August 2026
    {{MON:YYYY-MM:Method}}    MAPE in that month
    {{MET:MSE|MAE|MAPE|R2:Method}} mean of that metric over the 6 test months
    {{METRICS}}               table of the 4 metrics for the 7 models (best value marked)
    {{ABL:MAPE|MASE|YYYY-MM}} XGBoost without the holiday flag
    {{EDA:[neg:]a.b.c|d}}     a value from eda.json (STL, ACF/PACF, AIC, business facts) with d decimals
    {{EX:[+]a.b|d}}           a value from explain.json (formula slides); + shows the sign
    {{PVAL:a.b}}              a p-value from explain.json ("< 0,001" when tiny)
    {{IDXPCT:key}}            how far an index value in explain.json is from 100, in %
    {{BARS:model}}            weight of each of the last 28 days in the 01/08 forecast
    {{TREEPATH}}              path of 01/08 through the first XGBoost tree
    {{CRISP:n}}               the CRISP-DM phase strip with phase n (1-5) highlighted
    {{CODE:name}}             source of the notebook cell tagged slide_code=name (highlighted)
    {{OUT:name}}              text output (stdout and result) of that cell
    plus the scalars listed in scalars().
"""

from __future__ import annotations

import base64
import html as htmllib
import json
import re
from datetime import date
from pathlib import Path

LAB_DIR = Path(__file__).resolve().parents[1]
SALES = LAB_DIR / "docs" / "exp" / "sales_daily" / "results" / "backtest.json"
TEMPLATE = LAB_DIR / "slides" / "template.html"
OUTPUT = LAB_DIR / "slides" / "index.html"
FIG_DIR = LAB_DIR / "slides" / "figures"
FONT_DIR = LAB_DIR / "slides" / "fonts"
NOTEBOOK = LAB_DIR / "notebooks" / "01_sales_forecasting.ipynb"
WEIGHTS = {"Regular": 400, "Medium": 500, "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Black": 900}


CRISP_PHASES = ["Business Understanding", "Data Understanding", "Data Preparation", "Modeling", "Evaluation"]


def vn(x: float, digits: int = 1) -> str:
    """Vietnamese number format: decimal comma, real minus sign."""
    return f"{x:.{digits}f}".replace(".", ",").replace("-", "−")


def b64(path: Path, mime: str) -> str:
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def fonts_css() -> str:
    rules = []
    for name, weight in WEIGHTS.items():
        path = FONT_DIR / f"BeVietnamPro-{name}.ttf"
        if path.exists():
            rules.append(
                f'@font-face {{ font-family: "Be Vietnam Pro"; font-weight: {weight}; font-style: normal; '
                f'font-display: block; src: url({b64(path, "font/ttf")}) format("truetype"); }}'
            )
    return "\n".join(rules)


def scalars(s: dict) -> dict:
    dow = s["dow_index"]
    models = [m for m in s["summary"] if m != "Store forecast"]
    sm, ref = s["summary"], s["summary"]["Seasonal Naive"]
    beat = sum(1 for m in models if all(sm[m][k] < ref[k] for k in ("MSE", "MAE", "MAPE")) and sm[m]["R2"] > ref["R2"])
    return {
        "N_DAYS": str(s["n_days"]),
        "GROWTH": vn(s["growth_2026_vs_2025_pct"]),
        "DOW_RATIO": vn(dow[6] / dow[0]),
        "BEAT": str(beat),
        "N_MODELS": str(len(models)),
        "BP_DAYS": str(s["store_fc_equals_bp_days"]),
        "FC_DAYS": str(s["store_fc_days"]),
    }


PY_TOKENS = re.compile(
    r"(?P<cm>#[^\n]*)"
    r"|(?P<st>[rfb]?\"(?:[^\"\\\n]|\\.)*\"|[rfb]?'(?:[^'\\\n]|\\.)*')"
    r"|(?P<kw>\b(?:for|in|import|from|as|def|return|if|else|elif|lambda|True|False|None|and|or|not|with)\b)"
    r"|(?P<fn>\b[A-Za-z_]\w*(?=\())"
    r"|(?P<nu>\b\d+(?:\.\d+)?\b)"
)


def highlight(src: str) -> str:
    """Tiny Python highlighter: comments, strings, keywords, calls, numbers."""
    out, pos = [], 0
    for m in PY_TOKENS.finditer(src):
        out.append(htmllib.escape(src[pos:m.start()], quote=False))
        out.append(f'<span class="{m.lastgroup}">{htmllib.escape(m.group(), quote=False)}</span>')
        pos = m.end()
    out.append(htmllib.escape(src[pos:], quote=False))
    return "".join(out)


def highlight_blocks(page: str) -> str:
    """Highlight every <pre class="code"> block (its text is HTML-escaped Python)."""
    return re.sub(r'(<pre class="code">)(.*?)(</pre>)',
                  lambda m: m.group(1) + highlight(htmllib.unescape(m.group(2))) + m.group(3), page, flags=re.S)


def notebook_cells_text() -> dict:
    """Source and text output of the notebook cells tagged with slide_code."""
    nb = json.loads(NOTEBOOK.read_text(encoding="utf-8"))
    cells = {}
    for cell in nb["cells"]:
        name = cell.get("metadata", {}).get("slide_code")
        if not name:
            continue
        text = []
        for o in cell.get("outputs", []):
            if o.get("output_type") == "stream" and o.get("name") == "stdout":
                text.append("".join(o["text"]))
            elif o.get("output_type") == "execute_result":
                text.append("".join(o["data"].get("text/plain", "")))
        if not cell.get("outputs"):
            raise ValueError(f"cell {name} has no output; run the notebook first")
        cells[name] = {"code": "".join(cell["source"]), "out": "\n".join(t.rstrip("\n") for t in text)}
    return cells


def export_notebook_figures() -> None:
    """Copy the PNG outputs of the tagged notebook cells to slides/figures/."""
    nb = json.loads(NOTEBOOK.read_text())
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    for cell in nb["cells"]:
        names = cell.get("metadata", {}).get("slide_figs")
        if not names:
            continue
        pngs = [o["data"]["image/png"] for o in cell.get("outputs", []) if "image/png" in o.get("data", {})]
        if len(pngs) != len(names):
            raise ValueError(f"cell for {names} has {len(pngs)} images; run the notebook first")
        for name, png in zip(names, pngs):
            (FIG_DIR / f"{name}.png").write_bytes(base64.b64decode(png))


def tex_svg(expr: str, size: int, inline: bool = False) -> str:
    """Render a LaTeX expression (matplotlib mathtext, Computer Modern) to inline SVG paths."""
    import io

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    with plt.rc_context({"mathtext.fontset": "cm", "svg.fonttype": "path", "font.size": size}):
        fig = plt.figure()
        fig.text(0, 0, f"${expr}$", color="#14161A")
        buf = io.StringIO()
        fig.savefig(buf, format="svg", bbox_inches="tight", pad_inches=0.02, transparent=True)
        plt.close(fig)
    svg = buf.getvalue()
    svg = svg[svg.index("<svg"):]
    svg = re.sub(r'<metadata>.*?</metadata>', "", svg, flags=re.S)
    svg = re.sub(r'<g id="patch_\d+">.*?</g>', "", svg, flags=re.S)  # drop the figure background
    w = float(re.search(r'width="([\d.]+)pt"', svg).group(1))
    h = float(re.search(r'height="([\d.]+)pt"', svg).group(1))
    size_attr = f'width="{w * 4 / 3:.0f}" height="{h * 4 / 3:.0f}" role="img" aria-label="{htmllib.escape(expr)}"'
    svg = re.sub(r'width="[\d.]+pt" height="[\d.]+pt"', lambda _: size_attr, svg, count=1)
    svg = re.sub(r"#14161a", "currentColor", svg, flags=re.I)  # follow the surrounding text colour
    return f'<span class="tex{" i" if inline else ""}">{svg}</span>'


def render_tex(page: str) -> str:
    """Replace <tex size="N">latex</tex> (block) and <tex size="N" inline>latex</tex> with SVG."""
    return re.sub(r'<tex size="(\d+)"( inline)?>(.*?)</tex>',
                  lambda m: tex_svg(htmllib.unescape(m.group(3)), int(m.group(1)), bool(m.group(2))),
                  page, flags=re.S)


METRIC_DIGITS = {"MSE": 0, "MAE": 1, "MAPE": 1, "R2": 2}
FAMILY = {"Naive": "y", "Seasonal Naive": "y", "SES": "g", "Holt-Winters": "g", "ARIMA(1,1,1)": "b", "SARIMA": "b", "XGBoost": "r"}


def metrics_table(s: dict) -> str:
    """7 models x 4 metrics (mean of the 6 test months), worst MSE first."""
    sm = {m: s["summary"][m] for m in FAMILY}
    best = {k: (max if k == "R2" else min)(v[k] for v in sm.values()) for k in METRIC_DIGITS}
    rows = []
    for m in sorted(sm, key=lambda m: -sm[m]["MSE"]):
        cells = "".join(
            f'<td class="num{" best" if sm[m][k] == best[k] else ""}{" neg" if k == "R2" and sm[m][k] < 0 else ""}">'
            f'{vn(sm[m][k], d)}{"%" if k == "MAPE" else ""}</td>' for k, d in METRIC_DIGITS.items())
        ref = m == "Seasonal Naive"
        rows.append(f'<tr class="{"ref" if ref else ""}"><td><span class="dot {FAMILY[m]}"></span>{m}{" (mốc)" if ref else ""}</td>{cells}</tr>')
    return "".join(rows)


DOW = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def weight_bars(ex: dict, model: str, height: int = 165) -> str:
    """One bar per past day: its weight (%) in the forecast for Saturday 01/08."""
    w = [100 * v for v in ex["weights"][model]]
    top = max(w)
    cols = []
    for day, v in zip(ex["days"], w):
        d = date.fromisoformat(day)
        px = round(abs(v) / top * height)
        text = vn(v, 0 if v == 100 else 1)
        up = f'<span class="val">{text}</span><i style="height:{px}px"></i>' if v >= 0.05 else ""
        dn = f'<i style="height:{px}px"></i>' if v <= -0.05 else ""
        same = " same" if d.weekday() == 5 else ""
        cols.append(f'<div class="c{same}"><div class="up" style="height:{height + 28}px">{up}</div>'
                    f'<div class="dn">{dn}</div><div class="d">{DOW[d.weekday()]}</div>'
                    f'<div class="dt">{d.day:02d}/{d.month:02d}</div></div>')
    cols.append(f'<div class="tg same"><div class="up" style="height:{height + 28}px"><i style="height:{height}px">?</i></div>'
                '<div class="dn"></div><div class="d">T7</div><div class="dt">01/08</div></div>')
    return f'<div class="bars" role="img" aria-label="Trọng số của 28 ngày trước trong dự báo 01/08">{"".join(cols)}</div>'


def tree_path(ex: dict) -> str:
    """The questions the first tree asks about 01/08, with the answers."""
    names = {"holiday": "Là ngày lễ", "dow": "Thứ trong tuần", "day": "Ngày trong tháng", "month": "Tháng",
             "mean_7": "Trung bình 7 ngày", "mean_28": "Trung bình 28 ngày", "lag_1": "Doanh số hôm qua"}
    parts = []
    for n in ex["xgb"]["path"]:
        name = names.get(n["feature"]) or f'Doanh số {n["feature"][4:]} ngày trước'
        parts.append(f'<div><p>{name} từ {vn(n["split"])} trở lên?</p>'
                     f'<div class="v num">{vn(n["value"])} → {"Không" if n["less"] else "Có"}</div></div>')
    pct = ex["xgb"]["tree1_pct"]
    parts.append(f'<div class="leaf"><p>Rơi vào lá: chỉnh dự báo</p><div class="v num">{"+" if pct > 0 else ""}{vn(pct, 2)}%</div></div>')
    return '<div class="tpath">' + '<div class="ar">→</div>'.join(parts) + "</div>"


def main() -> None:
    export_notebook_figures()
    s = json.loads(SALES.read_text())
    by_month = {(r["month"], r["method"]): r for r in s["backtest"]}
    eda = json.loads((SALES.parent / "eda.json").read_text())
    ex = json.loads((SALES.parent / "explain.json").read_text())
    html = TEMPLATE.read_text()

    nb_cells = notebook_cells_text()

    def fill(m: re.Match) -> str:
        key = m.group(1)
        if key == "FONTS":
            return fonts_css()
        kind, _, rest = key.partition(":")
        if kind == "FIG":
            return b64(FIG_DIR / f"{rest}.png", "image/png")
        if kind == "AVG":
            return vn(s["summary"][rest]["MAPE"])
        if kind == "MET":
            metric, _, method = rest.partition(":")
            return vn(s["summary"][method][metric], METRIC_DIGITS[metric])
        if kind == "METRICS":
            return metrics_table(s)
        if kind == "ABL":  # XGBoost without the holiday flag: MAPE, MASE or a month
            abl = s["xgb_no_holiday"]
            return vn(abl[rest] if rest in ("MAPE", "MASE") else abl["by_month"][rest], 2 if rest == "MASE" else 1)
        if kind == "CODE":
            return htmllib.escape(nb_cells[rest]["code"], quote=False)
        if kind == "OUT":
            return htmllib.escape(nb_cells[rest]["out"], quote=False)
        if kind == "CRISP":
            on = int(rest)
            chips = "".join(f'<span class="on">{name}</span>' if k == on else f"<span>{name}</span>"
                            for k, name in enumerate(CRISP_PHASES, 1))
            return f'<div class="crisp" aria-label="CRISP-DM, bước {on}: {CRISP_PHASES[on - 1]}">{chips}</div>'
        if kind == "EDA":  # identification facts: "[neg:]key[.sub]|decimals"
            path, _, digits = rest.partition("|")
            sign = 1
            if path.startswith("neg:"):
                sign, path = -1, path[4:]
            val = eda
            for part in path.split("."):
                val = val[int(part)] if isinstance(val, list) else val[part]
            return vn(sign * val, int(digits or 1))
        if kind == "EX":
            path, _, digits = rest.partition("|")
            val = ex
            for part in path.lstrip("+").split("."):
                val = val[part]
            text = vn(val, int(digits or 1))
            return "+" + text if path.startswith("+") and val > 0 else text
        if kind == "PVAL":  # p-value from explain.json
            val = ex
            for part in rest.split("."):
                val = val[part]
            return "&lt; 0,001" if val < 0.001 else vn(val, 3)
        if kind == "IDXPCT":  # distance of an index value from 100, in %
            return vn(abs(round(ex[rest]) - 100), 0)
        if kind == "BARS":
            return weight_bars(ex, rest)
        if kind == "TREEPATH":
            return tree_path(ex)
        if kind == "M8":
            return vn(by_month[("2026-08", rest)]["MAPE"])
        if kind == "MON":
            month, _, method = rest.partition(":")
            return vn(by_month[(month, method)]["MAPE"])
        return scalars(s)[key]

    html = render_tex(html)
    html = re.sub(r"\{\{([^}]+)\}\}", fill, html)
    html = highlight_blocks(html)
    if "{{" in html:
        raise ValueError("unfilled placeholder left in the deck")
    OUTPUT.write_text(html)
    print(f"Wrote {OUTPUT} ({OUTPUT.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
