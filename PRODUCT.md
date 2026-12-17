# Product

<!-- impeccable:product-schema 1 -->

> Inferred from the user's brief on 2026-12-15 (no interview round was run). Every fact below is marked *(inferred)* unless the user stated it.

## Platform

web

## Stack

delegated: static HTML/CSS/JS, one self-contained file per presentation deck, opened locally in a browser and projected *(inferred: user asked for "slide .html")*

## Users

- Students of the Time Series course and the instructor, watching a class presentation on a projector *(inferred)*.
- The presenter, who drives the deck with the keyboard and reads speaker notes *(inferred)*.

## Product Purpose

This repository holds coursework for a Time Series Analysis & Forecasting course: four labs plus class presentations. The web surfaces are presentation decks that explain forecasting methods with real computed results from the repo's own code.

## Operating Context

- Presentation topic 2 (stated by user): "Các phương pháp dự báo thống kê: Từ Naive đến ARIMA và SARIMA" — principles of Naive, Seasonal Naive, Exponential Smoothing, ARIMA/SARIMA; how to choose a method; strengths and limits; a forecast comparison on a seasonal series; why simple baselines still matter.
- Language: Vietnamese, with standard English method names.
- Shown in a classroom on a projector; also opened on laptops and printed to PDF *(inferred)*.

## Capabilities and Constraints

- Figures come from code in `labs/Presentation_topic 2/src/`, never invented.
- Must work offline: fonts and figures are embedded in the built deck.

## Evidence on Hand

- Daily sales of one store (`data/tpc-data/`, internal, gitignored), shown only as an index (2025 mean day = 100).
- Backtest results in `labs/Presentation_topic 2/experiments/sales_daily/results/`; charts drawn with matplotlib by `src/make_figures.py`.
- No presenter names, dates or group name given: keep them as bracketed placeholders.

## Product Principles

1. Every number on a slide is reproducible from the repo.
2. One idea per slide; the method's formula and its consequence side by side.
3. Honest comparison: six rolling-origin backtest months, never a single split.

## Accessibility & Inclusion

Projector legibility: large type, high contrast, colour never the only encoding *(inferred)*.
