# Bike demand

[Explore the interactive demo](https://loaff123.github.io/bike-demand-costs/) · [Hourly predictions](results/hourly.csv) · [Mobile screenshot](screenshots/mobile.png) · [简体中文](#简体中文)

**What if a shortfall costs three times as much?** For the first workweek of October 2012, the typical forecast wins at equal cost. Flip **Missing demand costs 3×** and the higher forecast cuts loss by 21.1%. Over the whole quarter it cuts 3× loss by **8.9%**.

![Hourly Capital Bikeshare rentals and simulated losses from October 1–5, 2012](screenshots/desktop.png)

The chart compares recorded, systemwide rental counts with two saved one-hour forecasts. The switch changes the hypothetical scoring rule. These records cannot establish unmet demand, station stock requirements or revenue.

## Reproduce the experiment

Use Python 3.12, Node 24 and pnpm 11.25.0 from the repository root. The training command downloads and checks the original UCI file on first use. The static build can also use the committed forecasts directly.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
pnpm install --frozen-lockfile
python -m bike.train
python -m pytest -q
python scripts/audit.py
pnpm test
pnpm build
python -m playwright install chromium
python scripts/browser.py --screenshots
pnpm serve
```

The local demo runs at [127.0.0.1:4173](http://127.0.0.1:4173/). Only the generated `docs/` directory is intended for GitHub Pages.

## Data and reuse

H. Fanaee-T (2013), [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository. The [dataset](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) and adapted data table are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We combined the date and hour, preserved unobserved slots and added forecasts for the held-out quarter. Inter is distributed under the [SIL Open Font License](docs/Inter-LICENSE.txt). Original code and artwork remain under the authors’ copyright with no separate open-source license.

## 简体中文

[打开交互演示](https://loaff123.github.io/bike-demand-costs/)。点击右上角的“中文”切换语言。低估与高估代价相同时，常规预测的损失更低。将低估代价调到三倍后，预留更高需求的预测在首个工作周减少了 21.1% 的损失，在整个测试季度减少了 8.9%。

数据来自 UCI 共享单车数据集。损失分数是模拟值，不能用来推断未满足的需求、站点备车量或实际收入。复现命令与数据许可见上文。
