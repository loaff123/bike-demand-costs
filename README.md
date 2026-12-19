# Bike demand

[**Open the interactive demo**](https://loaff123.github.io/bike-demand-costs/) · [Mobile view](screenshots/mobile.png) · [Hourly CSV](results/hourly.csv) · [简体中文](#简体中文)

**What if a shortfall costs three times as much?** The winning forecast changes. Across 2,168 measured hours, the typical forecast has the smallest average absolute error. When each rental missed below the actual count costs three points, the higher forecast cuts cumulative loss by **9,145.99 points (8.9%)**.

![Bike demand, October 1–5, 2012. The chart opens at the first morning peak, with equal penalties.](screenshots/desktop.png)

## Try the first commute

Start at **08:00 on Monday, October 1**. The black dots show recorded systemwide rentals. The solid purple line targets the median and the dashed orange line targets the 75th percentile. Drag over the chart or focus it and use the arrow keys. Page Up and Page Down move a day. Home and End jump to the first and last hour. Play advances one hour at a time. Pause or Escape stops it.

Turn on **Missing demand costs 3×**. Both predictions stay fixed. The browser rescores their errors on the same hours, using the same bar scale before and after the switch. Choose **Full test period** to see whether the advantage lasts through December. The language switch keeps the current hour, dates and penalty. Reset restores the English opening view.

| Dates in 2012 | Penalty below actual | Typical | Allow for higher demand | Lower loss |
|---|---:|---:|---:|---|
| Oct 1–5 | 1× | **3,836.41** | 4,327.55 | Typical by 491.14 |
| Oct 1–5 | 3× | 7,173.03 | **5,656.45** | Higher by 1,516.58 |
| Oct 1–Dec 31 | 1× | **57,452.85** | 76,271.42 | Typical by 18,818.57 |
| Oct 1–Dec 31 | 3× | 103,182.99 | **94,037.00** | Higher by 9,145.99 |

Percentages divide the point difference by the larger loss. **Loss points are hypothetical.** Recorded rentals reflect completed transactions across the system. They cannot establish unmet demand, station inventory requirements or actual revenue.

## Check an hour by hand

For observed rentals `y`, prediction `p` and relative cost `r`, the score is

```text
loss = r × max(y − p, 0) + max(p − y, 0)
```

The expected-loss minimum occurs at a conditional quantile of `r / (1 + r)`. Equal penalties target 0.50. A threefold penalty targets 0.75. At 100 observed rentals, predicting 80 costs 20 or 60 points. Predicting 120 costs 20 in both cases.

| Local time, 2012 | UCI row ID | Actual | Typical | Higher | Last week | Typical 3× | Higher 3× |
|---|---:|---:|---:|---:|---:|---:|---:|
| Oct 1, 07:00 | 15219 | 483 | 468.00 | 502.73 | 530 | 45.00 | 19.73 |
| Oct 1, 08:00 | 15220 | 784 | 729.98 | 775.81 | 750 | 162.06 | 24.57 |
| Oct 1, 09:00 | 15221 | 340 | 343.21 | 385.50 | 328 | 3.21 | 45.50 |
| Oct 2, 08:00 | 15244 | 134 | 497.60 | 597.78 | 805 | 363.60 | 463.78 |

In UCI’s `hour.csv`, `instant=15220` has `cnt=784`. [The released row](results/hourly.csv#L10) gives 729.98 for Typical, so the shortfall is 54.02 and the 3× loss is **162.06**. The other model missed by 8.19 and lost 24.57 points.

**Counterexample.** On Tuesday at 08:00 both models overshot 134. The 3× setting leaves both costs unchanged and Typical still wins. The models also fit their quantiles independently. On 125 of the 2,168 measured test hours, the estimate targeting the 75th percentile falls below the estimated median.

## Holdout results

Morning peak means 07:00 through 09:59, Monday to Friday excluding UCI holidays. Each row uses the same observed hours as its peers. MAE is the mean absolute error in rentals. Both losses are sums in points. Under, over and exact count hours.

| Oct–Dec 2012 | Forecast | MAE | Loss 1× | Loss 3× | Under | Over | Exact |
|---|---|---:|---:|---:|---:|---:|---:|
| All 2,168 | Typical | 26.50 | 57,452.85 | 103,182.99 | 939 | 1,227 | 2 |
| | Higher | 35.18 | 76,271.42 | 94,037.00 | 430 | 1,736 | 2 |
| | Last week | 72.09 | 156,285.00 | 277,117.00 | 935 | 1,187 | 46 |
| Peak 180 | Typical | 45.98 | 8,275.92 | 15,727.06 | 85 | 95 | 0 |
| | Higher | 52.97 | 9,534.02 | 12,554.44 | 47 | 133 | 0 |
| | Last week | 124.69 | 22,444.00 | 43,846.00 | 80 | 100 | 0 |

**Worst day for Typical at 3×.** October 16 lost 2,816.71 points in 24 hours. At 08:00 there were 835 rentals, compared with 737 the previous day and 713 the previous Tuesday. Typical predicted 671.36. That one hour accounted for 490.92 points. A stronger commute than recent history suggested could explain part of the miss. The data do not establish its cause.

<details>
<summary><strong>Data preparation, feature availability and model selection</strong></summary>

| Stage | Inclusive local dates | Observations | Use |
|---|---|---:|---|
| Training | Jan 1, 2011 – Jun 30, 2012 | 13,003 | Fit models and baseline fallback |
| Validation | Jul 1 – Sep 30, 2012 | 2,208 | Select one specification per quantile |
| Test | Oct 1 – Dec 31, 2012 | 2,168 | Score frozen predictions |

- **Clock and gaps.** Combine `dteday` and `hr` using UCI’s local wall-clock labels. The downloaded file has 17,379 rows, zero duplicate keys and zero null cells. A complete grid has 17,544 slots. All 165 absent slots stay unknown, including 40 of the 2,208 test slots. The chart breaks at gaps. Blank actuals in the CSV are unscored, even when a forecast exists.
- **Information at the hour boundary.** Calendar features include month, weekday, hour, holiday, workday and hour by day type. Exact timestamp lags use 1, 2, 3, 24, 48, 168 and 336 hours. Rolling means cover the previous 6, 24 and 168 hours using available observations. Every window ends before the target hour. The models exclude same-hour counts, rider-type totals and weather. Completed test observations become visible to later forecasts without refitting.
- **Baseline.** Use the count exactly 168 clock hours earlier. If absent, substitute the training median of 124. The CSV flags 39 substitutions in the test set, six at the morning peak and none in the first workweek. Gradient boosting handles missing lag inputs natively.
- **Selection.** Fit scikit-learn histogram gradient boosting on training rows only. For each quantile compare 15 vs. 31 leaves and raw vs. scaled counts. Scaling divides counts and the target by the mean of the previous 336 slots, with a floor of one and a fixed value of 100 until 24 observations are available. Validation selects scaled counts and 31 leaves for both. The seed is 73, the learning rate is 0.06 and training runs for 180 iterations. The [frozen design](results/design.json) records all candidates before test scoring. Forecasts are clipped at zero and rounded to hundredths before scoring.
- **Causality.** The pipeline changes counts from Nov 15, 2012 at 08:00 onward, including unknowns. Every input, scale and prediction through that hour must stay identical. Unit tests also demonstrate why shifting by 24 rows fails across a missing hour.
- **Changes to the source.** This project constructs the complete hourly calendar, derives strictly lagged features, fits the two models and adds a timestamp baseline. Only the test-period extract with predictions and fallback flags is distributed. The site packages this extract locally and calculates losses in integer hundredths in the browser.

See [the training code](bike/train.py), [scores and audit counts](results/summary.json) and [scikit-learn’s lagged forecasting example](https://scikit-learn.org/stable/auto_examples/applications/plot_time_series_lagged_features.html).

</details>

## Reproduce and verify

Use a POSIX shell with Python 3.12, Node 24, pnpm 11.25.0 and GNU Make. The first run needs internet access for packages and the UCI download. The browser test uses system Chromium if present or installs Playwright Chromium during setup.

```sh
git clone https://github.com/loaff123/bike-demand-costs.git
cd bike-demand-costs
make reproduce
make serve
```

Open [the local demo](http://127.0.0.1:4173/). Stop the server with Ctrl+C. For the static site alone, run `pnpm install --frozen-lockfile && pnpm build` with the committed CSV. The browser needs no API or model server.

<details>
<summary><strong>Individual commands, checks and deployment</strong></summary>

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
pnpm install --frozen-lockfile
command -v chromium || python -m playwright install chromium
python -m bike.train
python -m pytest -q
python scripts/audit.py
pnpm test
pnpm build
python scripts/browser.py --screenshots
python scripts/browser.py --live
git diff --exit-code -- results docs
```

The model tests cover missing lags, consecutive holidays, duplicate keys, leakage, asymmetric errors and empty intervals. The independent [standard-library audit](scripts/audit.py) reconstructs every timestamp, baseline and observation from the raw file. It prices errors with decimal arithmetic and checks the headline numbers, both windows, the peaks and the worst day. The browser test compares the downloaded CSV byte for byte and checks bar lengths against independently computed totals.

The [static build](scripts/build.mjs) writes only site files under `docs/`. GitHub Pages serves an identical copy at the root of the dedicated `gh-pages` branch. All asset paths are relative. Rebuild from source before publishing a new snapshot. Run `make live` to exercise the public subpath and both links in fresh browser contexts. See [verification notes](VERIFICATION.md) for observed results, failures and limits.

</details>

## Attribution and reuse

H. Fanaee-T (2013), [Bike Sharing](https://doi.org/10.24432/C5W894), UCI Machine Learning Repository. Capital Bikeshare, Washington, DC, 2011–2012. The [UCI record](https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset) licenses the dataset under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The adapted hourly data table uses the same terms. Credit the creator, link the license and identify changes when reusing the data.

The loader extracts `hour.csv` from [the official archive](https://archive.ics.uci.edu/static/public/275/bike+sharing+dataset.zip) and verifies SHA-256 `e03de4ee4ef4dc376ac6e04bf829673c6269e8eba5c60fa121640fa2f829504f`. Related paper by H. Fanaee-T and J. Gama, [Event labeling combining ensemble detectors and background knowledge](https://doi.org/10.1007/s13748-013-0040-3).

Inter is bundled under the [SIL Open Font License 1.1](docs/Inter-LICENSE.txt). The original software and illustrations remain under the authors’ copyright. No separate open-source license is granted.

## 简体中文

[打开交互演示](https://loaff123.github.io/bike-demand-costs/) · [手机截图](screenshots/mobile.png) · [逐小时数据](results/hourly.csv)

**如果低估的代价是高估的三倍，哪种预测更好？** 在 2012 年 10 月 1 日至 5 日的首个工作周中，等权计分时，常规预测少损失 491.14 分。将低估代价调到三倍后，预留更高需求的预测少损失 1,516.58 分，降幅为 21.1%。整个第四季度的降幅为 **8.9%**，累计少损失 9,145.99 分。

在右上角选择“中文”，拖动图表或用方向键逐小时查看。黑点是实际租车量，紫色实线是中位数预测，橙色虚线是第 75 百分位数预测。切换惩罚倍数只会重新计算损失，两组预测保持不变。切换语言保留当前日期范围、小时与惩罚倍数。按 Esc 可暂停播放。

### 如何核对

实际租车量为 y，预测为 p，低估倍数为 r。损失为 `r × max(y − p, 0) + max(p − y, 0)`。使期望损失最小的分位数是 `r/(1+r)`。10 月 1 日 08:00 的 UCI 记录 15220 显示实际租车量为 784 次。常规预测为 729.98 次，少估 54.02 次，三倍损失为 162.06 分。次日 08:00 实际仅为 134 次，两种预测都偏高，因此切换倍数不会改变该小时的损失。

### 数据与方法

- 训练集为 2011 年 1 月 1 日至 2012 年 6 月 30 日，验证集为 2012 年 7 至 9 月，测试集为同年 10 至 12 月。每小时开始时只使用日历信息、已结束小时的记录和严格滞后的统计量。排除当小时天气、临时用户及注册用户计数。
- 按日期和小时建立时间轴，缺失保持未知。2,208 个测试时段中有 40 个缺失，三个模型统一按 2,168 个有记录的小时计分。早高峰为非节假日周一至周五的 07:00–09:59，共 180 个有效小时。上周同期缺失时用训练集中位数 124 替代，共 39 次。
- 常规预测在三倍惩罚下损失最大的一天为 10 月 16 日，累计 2,816.71 分。当天 08:00 租车量高于前一天及一周前同期，近期记录可能低估了当天的通勤强度。数据无法确认原因。
- 损失分数是假设情景下的模拟结果。全系统租车记录无法确定未满足的需求、各站点应备车辆数或实际收入。

### 复现与许可

按上文准备 Python 3.12、Node 24、pnpm 11.25.0 和 GNU Make。在项目根目录执行 `make reproduce` 完成训练、独立核对、构建和本地浏览器测试。`make serve` 启动本地演示，`make live` 检查线上页面。完整命令和实测记录见[验证说明](VERIFICATION.md)。

源数据为 H. Fanaee-T 于 2013 年发布的 [UCI Bike Sharing](https://doi.org/10.24432/C5W894)。本项目补齐时间轴并添加测试期预测及替代标记。原数据和改编数据表按 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 使用，须署名、链接许可并说明修改。Inter 字体采用 SIL OFL 1.1。原创程序与插画保留版权。
