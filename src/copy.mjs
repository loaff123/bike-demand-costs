// Static labels and the longer expandable notes. Numeric comparisons are live.
export const copy = {
  brand: ['Bike demand', '单车需求'],
  how: ['How it works', '方法说明'],
  short: ['Drag across the chart · Capital Bikeshare, Washington, DC', '拖动图表查看华盛顿特区 Capital Bikeshare 租车量'],
  intro: ['Scrub the chart to compare two forecasts for Capital Bikeshare in Washington, DC.', '拖动图表，比较华盛顿特区 Capital Bikeshare 的每小时预测与实际租车量。'],
  week: ['First workweek', '首个工作周'], full: ['Full test period', '完整测试期'],
  reset: ['Reset', '重置'], hourly: ['Hourly rentals', '每小时租车量'],
  play: ['Play hourly observations', '按小时播放'], pause: ['Pause', '暂停'],
  prev: ['Previous hour', '上一小时'], next: ['Next hour', '下一小时'],
  actual: ['Actual', '实际租车量'], typical: ['Typical', '常规预测'],
  higher: ['Allow for higher demand', '预留更高需求'], weekly: ['Last week', '上周同期'],
  plot: ['Inspect an hour', '查看某一小时'],
  hint: ['Drag or hover to inspect. Arrow keys move an hour. Page Up and Page Down move a day. Home and End jump to the bounds.', '拖动或悬停查看。方向键逐小时移动，Page Up 和 Page Down 逐日移动，Home 和 End 跳至首尾。'],
  loss: ['Cumulative loss', '累计损失'], lower: ['Lower is better', '越低越好'],
  triple: ['Missing demand costs 3×', '低估需求的代价为 3 倍'],
  equal: ['Each rental over or under costs 1 point.', '每多估或少估 1 次租车，均计 1 分。'],
  uneven: ['Each rental under costs 3 points. Over still costs 1.', '每少估 1 次计 3 分，多估 1 次仍计 1 分。'],
  caveat: ['Loss points are hypothetical. Recorded rentals can’t tell us unmet demand, station stock needs or revenue.', '损失分数来自假设。全系统租车记录无法确定未满足的需求、车站备车量或实际收入。'],
  compare: ['All hours vs. morning peak', '全部时段与早高峰对比'],
  table: ['Hourly data & predictions', '每小时数据与预测'],
  download: ['Download full CSV', '下载完整 CSV'],
  credit: ['Adapted from', '数据改编自'],
  cache: ['Recorded rentals · Cached forecasts · Simulated costs', '实测租车量 · 已缓存预测 · 模拟损失'],
  rentals: ['rentals','次'], unknown: ['Unknown','未知'], unscored: ['Unscored','未计分'],
  exact: ['exact','准确'], hour: ['Hour', '时间'], model: ['Forecast','预测'],
  under: ['Under','低估'], over: ['Over','高估'], ties: ['Exact','相同'],
  noData: ['No observed hours in this interval', '该时段没有观测记录'],
  breakdownNote: ['MAE is the average absolute error in rentals. The 1× and 3× columns add up loss points. Under, over and exact count hours. Morning peak covers 07:00–09:59 on non-holiday weekdays.', 'MAE 是平均绝对误差，单位为租车次数。1× 和 3× 两列为累计损失分数。低估、高估和相同列表示小时数。早高峰为非节假日工作日的 07:00–09:59。'],
  overall: ['All observed hours', '全部已观测时段'], peak: ['Morning peak', '早高峰'],
  title: ['What if a shortfall costs <em>3×</em> as much?', '如果低估的代价是高估的 <em>3 倍</em>？']
}

export const method = [
  [
    ['What changes when you flip the switch?', '切换开关会改变什么？'],
    ['Only the penalty changes. At the start of each hour, two models estimate the systemwide rental count. Typical targets the median. Allow for higher demand targets the 75th percentile. Both sets of forecasts are saved. The browser adds up their errors again for the dates you select.',
     '开关只改变惩罚倍数。每小时开始时，两个模型分别预测全系统租车量的中位数和第 75 百分位数。两组预测都已保存。浏览器会根据所选日期重新计算累计损失。'],
    ['For actual rentals y, forecast p and multiplier r, loss = r × max(y − p, 0) + max(p − y, 0). Expected loss is minimized at quantile r/(1+r), giving 0.50 or 0.75. With 100 rentals, forecasting 80 costs 20 or 60 points. Forecasting 120 costs 20 either way.',
     '实际租车量为 y，预测值为 p，低估倍数为 r。损失 = r × max(y − p, 0) + max(p − y, 0)。使期望损失最小的分位数是 r/(1+r)，即 0.50 或 0.75。实际为 100 时，预测 80 的损失为 20 或 60 分，预测 120 则两种情况下均为 20 分。']
  ],
  [
    ['Which hours are included?', '使用了哪些时段？'],
    ['We trained on Jan 1, 2011 – Jun 30, 2012 and selected models on Jul 1 – Sep 30, 2012. We froze the choices before testing on Oct 1 – Dec 31, 2012. The first complete workweek was Oct 1–5. Times follow the local hours as recorded by UCI.',
     '训练集为 2011 年 1 月 1 日至 2012 年 6 月 30 日，验证集为 2012 年 7 月 1 日至 9 月 30 日。确定模型后才对 2012 年 10 月 1 日至 12 月 31 日进行测试。首个完整工作周为 10 月 1 日至 5 日。时间按 UCI 记录的当地小时显示。'],
    ['UCI’s hour.csv has 17,379 distinct date-hour pairs and no empty cells. Of 17,544 expected slots, 165 are absent. All forecasts share the same scoring hours. We skip the 40 test gaps and show breaks in the lines. A blank actual means unknown. Last week uses the same hour seven days earlier, with the training median of 124 substituted on 39 scored hours.',
     'UCI 的 hour.csv 中有 17,379 个不重复的日期与小时组合，没有空单元格。应有的 17,544 个时段中缺少 165 个。所有模型按同一组小时计分，跳过测试期的 40 个缺口并断开曲线。实际值空白表示未知。上周同期取 7 天前同一小时的值，缺失时以训练集中位数 124 替代，共替代 39 个计分小时。']
  ],
  [
    ['What was known at prediction time?', '预测时可用的信息'],
    ['The models use month, day of week, hour, holidays and working-day patterns. Counts come from 1, 2, 3, 24, 48, 168 and 336 hours earlier, plus trailing 6, 24 and 168 hour averages. We scale by the previous 14 days’ average. All windows end before the hour being forecast. Earlier completed test hours are available as the clock advances.',
     '模型使用月份、星期、小时、节假日及工作日规律。计数来自 1、2、3、24、48、168 和 336 小时前，以及过去 6、24 和 168 小时的平均值。按之前 14 天的平均值缩放。所有窗口都在当前小时之前结束。滚动预测时可以使用测试期内已结束的小时。'],
    ['We fit two scikit-learn histogram gradient boosting regressors on training data only. Validation compared 15 or 31 leaves and raw or scaled counts. We excluded weather and the casual and registered rider totals. Separate fits can cross. The 75th percentile estimate is lower in 125 of the 2,168 measured test hours.',
     '仅用训练数据拟合两个 scikit-learn 直方图梯度提升回归模型。验证时比较 15 或 31 个叶节点及原始或缩放后的计数。排除天气、临时用户及注册用户的租车量。独立拟合的分位数可能交叉。在 2,168 个有记录的测试小时中，第 75 百分位数预测有 125 次低于中位数预测。']
  ],
  [
    ['When did Typical struggle most?', '常规预测在哪一天表现最差？'],
    ['October 16 had the highest daily 3× loss for Typical, 2,816.71 points over 24 hours. At 08:00, the model predicted 671.36 rentals and recorded demand reached 835, up from 737 the day before and 713 a week earlier. Recent counts may have understated the strength of that commute. The records alone can’t establish the cause.',
     '10 月 16 日的常规预测在 3 倍惩罚下损失最大，24 小时累计 2,816.71 分。08:00 预测为 671.36 次，实际为 835 次，高于前一天同期的 737 次和一周前同期的 713 次。近期记录可能低估了当天的通勤强度，仅凭这些数据无法判定原因。'],
    ['A higher forecast can still lose at 3×. At 08:00 on October 2 there were just 134 rentals. Both estimates were too high, so their losses stayed at 363.60 and 463.78 under either rule.',
     '即使低估代价为 3 倍，较高预测也可能更差。10 月 2 日 08:00 仅有 134 次租车。两种预测都偏高，两套规则下的损失分别保持在 363.60 和 463.78 分。']
  ]
]
