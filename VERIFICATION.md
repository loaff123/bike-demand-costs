# Verification record

[Public demo](https://loaff123.github.io/bike-demand-costs/) · [Pages deployment](https://github.com/loaff123/bike-demand-costs/actions/runs/50469899157) · [Desktop](screenshots/desktop.png) · [Mobile](screenshots/mobile.png)

## Evidence

- `make reproduce` ran the UCI experiment, 11 Python tests, the independent CSV audit, four JavaScript tests, the static build and the two local browser checks. Repeated runs on Linux with Python 3.12.14, Node 24.22.3 and pnpm 11.25.0 regenerated identical files in `results/` and `docs/`.
- The downloaded UCI file supplied all 17,379 observations. The audit independently reconstructed the 2,208 test timestamps and checked all 2,168 actual counts, every missing slot, every weekly lag and all fallback flags. It matched all three forecasts’ metrics for the first week, the full quarter and both morning peaks. The CSV SHA-256 was `52fac135392c8bb40f8e1903fc6670b5bd5855e8382e325b4fa64164b50a151f`.
- The fitted models passed a future-count mutation check. The unit tests also use synthetic edge cases, including a missing intermediate hour where a 24-row shift selects 05:00 instead of the correct 06:00. These fixtures contribute no values to the published results.
- GitHub deployed the nine static files from [the Pages commit](https://github.com/loaff123/bike-demand-costs/commit/80051d5f731d149b89855998eed04b7625b83116). The tree matches [the original build](https://github.com/loaff123/bike-demand-costs/tree/41ecf5ba44ac133a69f17946333be545a3e8d4e0/docs). The public project URL returned HTTP 200 with the same index file.
- Fresh signed-out Chromium sessions used a 1440×900 desktop and a 390×844 mobile viewport with touch emulation. Tests exercised both cost rules and date ranges, the Oct 29 gap, playback and pause, keyboard controls, Chinese language state, reset, the expandable sections and the CSV download. Both sessions followed the site link to GitHub and the README link back to the demo. No failed site requests, JavaScript exceptions or console errors appeared on the passing runs.
- The browser checks compare SVG point and line coordinates against the CSV, including breaks, and recalculate the two bar totals using decimal arithmetic. At 08:00 on Oct 1, UCI row 15220 and the chart both showed 784 rentals. The CSV downloaded through the site matched the repository copy byte for byte.

## Issues encountered and resolved

- The first layout clipped part of the result below the mobile viewport. Shorter mobile copy and tighter spacing brought the complete opening result into view. The bars now keep a fixed common scale across both penalties for a given period.
- The GitHub integration rejected direct creation of the repository and Pages site with HTTP 403. Once the empty repository was available, ownership and push access were confirmed. Publishing the static tree to a new `gh-pages` branch enabled Pages. The build and deployment completed successfully.
- A direct API request from the first browser test failed to connect to the hosted CSV. The test now clicks the actual download control and checks the file the browser received. Both live viewport runs passed.
- The shared desktop browser could not initialize. Scripted Chromium provided the interactive and screenshot checks. Managed Chromium blocked direct `file://` navigation, so validation covered the served site and the optional inline build loaded as HTML. Opening a local file by double-click remains unverified.

## Limits

The mobile check emulates a touch device in Chromium. Safari, Firefox and physical phones were not tested. Frozen quarter results describe these recorded hours only. True unmet demand, station-level decisions, weather effects and monetary costs remain unknown.

## 验证摘要

在 Linux 上重复训练和构建，预测文件与网站文件逐字节一致。11 项 Python 测试和 4 项 JavaScript 测试通过。独立程序核对了测试期内每个小时、上周同期基线、替代标记和各项指标。已在未登录的 Chromium 桌面和移动视口中测试公开链接、切换惩罚倍数、日期、语言、播放、暂停、重置、缺失时段和 CSV 下载。

调整了手机首屏布局。GitHub 接口拒绝直接启用 Pages，随后通过仅含静态文件的专用分支成功发布。浏览器测试改为通过网页实际下载文件核验。移动端使用触屏模拟，未测试实体手机、Safari 或 Firefox。
