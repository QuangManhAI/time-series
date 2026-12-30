---
version: 1
slug: "labs-presentation-topic-2-slides-index-html"
primary_target: "labs/Presentation_topic 2/slides/index.html"
related_targets: []
---

# Surface brief: Presentation topic 2 slides

- **Scope**: `labs/Presentation_topic 2/slides/index.html`, 1920×1080 HTML deck, ~18 slides, 15-minute talk.
- **Mode**: Read (audience must understand methods and results).
- **Audience**: classmates and instructor; projector in a lit room (light ground).
- **Job**: explain Naive → SARIMA, compare on AirPassengers and on real daily store sales, argue why baselines matter.
- **Proof**: all figures from `src/forecast_compare.py` and `src/sales_forecast.py`; store sales shown only as index (2025 mean = 100).
- **Constraints**: avoid template look, dryness, text walls and decoration that hurts reading.

## Direction contract

- **THESIS**: Every slide is a freshly printed sales receipt: the forecast is the bill, the error is the total. Refuses the white-card corporate deck.
- **OWN-WORLD**: Thermal paper slips (#FBFBF8) laid on a counter ground that changes per section (concrete grey, then a warmer and a cooler counter); black thermal ink, second ink red (#C8201E) reserved for forecasts and totals; torn zigzag edges, dashed rules, dotted leaders, barcode folio. JetBrains Mono for numbers, labels and totals only; Be Vietnam Pro for headings and prose.
- **STORY**: Reader sees a method as a "bill" (what it charges in parameters, what it assumes), sees its forecast printed in red against black actuals, reads the TOTAL MAPE, then sees the same bills applied to real store sales and concludes a zero-parameter baseline is the receipt every model must beat.
- **FIRST VIEWPORT**: Cover is one long receipt slip on the counter: shop header "PHIẾU DỰ BÁO", title in bold sans, line items listing the five methods with dotted leaders, a TỔNG line, barcode; the AirPassengers curve printed across the slip's lower half with the forecast in red.
- **FORM**: assigned candidate 6 of 7 (Hoá đơn bán hàng), seed:4ea30854052808e5. Raises: method rail always shows all five, active in red (from cathode); chart annotations on leader lines (from tensegrity); one counter colour per section (from plakat).
- **FINISH**: "unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance"
