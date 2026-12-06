import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { createRequire } from "node:module";

const root = path.dirname(fileURLToPath(import.meta.url));
const source = process.env.RPG_NODE_PACKAGES;
const resolve = source ? createRequire(path.join(source, "_resolve.cjs")) : createRequire(import.meta.url);
const { Workbook, SpreadsheetFile } = await import(pathToFileURL(resolve.resolve("@oai/artifact-tool")).href);
const results = JSON.parse(await fs.readFile(path.join(root, "summary", "results.json"), "utf8"));
const pct = value => (value * 100).toFixed(1) + "%";
const docs = [
  ["原始数据指标", "原始字段与质量口径", ["数据来源", "字段或指标", "计算或定义", "质量规则／实测"],
    [
      ["ODS 生成器", "玩家数", "ods_players 主键 player_id，按注册日分队列", results.quality.counts.ods_players],
      ["ODS 玩家表", "cohort／platform／channel", "北京时间注册日，Android／iOS，organic／creator／paid", "按玩家唯一"],
      ["ODS 事件表", "ingest_id／event_id", "接收批次行标识与源事件标识，重放共享源 ID", "原始行 " + results.quality.counts.ods_events],
      ["ODS 事件表", "player_id", "事件关联的玩家标识", "无有效玩家进入拒收"],
      ["ODS 事件表", "event_utc／received_utc", "发生与接收 UTC 时间；发生时间 +8h 归业务日", "跨自然日 " + results.quality.cross_day + " 行"],
      ["ODS 事件表", "kind", "会话、教程、剧情、崩溃、购买、退款", "清洗后 " + results.quality.counts.dwd_events + " 行"],
      ["ODS 事件表", "payload", "会话为分钟，购买／退款为人民币分", "会话 1–240 分钟，购买／退款 1–64800 分"],
      ["ODS 事件表", "order_id", "购买与退款共用订单标识", "同玩家、同金额、原单已发生"],
      ["DWD 拒收表", "reason", "每条拒收记录保留一个原因", "拒收 " + results.quality.counts.dwd_rejects + " 行"],
    ]],
  ["特征及计算", "首日行为特征和聚合指标", ["字段或指标", "来源", "计算逻辑", "缺失或截止"],
    [
      ["minutes", "dwd_events／session", "D0 有效会话分钟求和", "无有效会话为 0"],
      ["tutorial", "dwd_events／tutorial", "D0 是否至少一次有效教程完成", "首日结束前未收到事件为 0"],
      ["story", "dwd_events／story", "D0 是否至少一次有效剧情触发", "首日结束前未收到事件为 0"],
      ["crash", "dwd_events／crash", "D0 是否至少一次有效崩溃事件", "首日结束前未收到事件为 0"],
      ["android", "ods_players／platform", "注册平台为 Android 得 1，iOS 得 0", "注册属性"],
      ["DAU", "dws_player_day／active", "当天有有效会话的去重玩家数", "退款事件不贡献活跃"],
      ["净流水", "ads_daily", "当日购买金额 − 当日退款金额", "退款按发生日入账"],
      ["净 ARPU", "ads_daily", "净流水元／活跃人日", "分母为零留空"],
      ["付费人日率", "ads_daily", "购买人日／活跃人日", "分母为零留空"],
      ["D1／D7", "ads_cohort", "第 1／7 自然日有效回访人数／新客人数", "仅显示观察成熟队列"],
    ]],
  ["模型输入输出及参数", "D7 未回访风险模型", ["要素", "范围", "含义或实测", "说明"],
    [
      ["输入", "注册当日截止", "minutes、tutorial、story、crash、android", "五项固定特征"],
      ["标签", "注册后自然第 7 日", "该天未发生有效会话为 1", "仅使用成熟标签"],
      ["输出", "玩家级", "D7 未回访概率与风险排序", "Top20% 为回溯覆盖预算"],
      ["逻辑回归", "标准化后训练", "max_iter=500；C=1（默认）", "用于可解释基线"],
      ["随机森林", "120 棵树；种子 42", JSON.stringify(results.model.best), "按验证 AP 选参"],
      ["Optuna TPE", "16 轮（含 5 轮起步）", "树深 2–9；叶样本 8–100；特征比例 0.4–1", "验证 AP " + results.model.val_ap.toFixed(3)],
      ...Object.entries(results.model.scores).map(([name,m]) => [name, "留出测试", "AP " + m.AP.toFixed(3) + "；ROC AUC " + m["ROC AUC"].toFixed(3), "Brier " + m.Brier.toFixed(3) + "；Top20% 命中 " + pct(m["Top20 hit rate"])]),
    ]],
  ["数据粒度及数据期", "统计粒度、日期与观察窗口", ["对象", "粒度", "数据期", "使用规则"],
    [
      ["ODS 事件／DWD 明细", "到达记录／有效事件", "2026-01-01 ～ 03-25（北京时间）", "ODS 另含注入的期外坏数据"],
      ["DWS 玩家日", "玩家 × 自然日", "84 天", "北京时间零点切日"],
      ["ADS 运营", "自然日；14 天对照", "01-29 ～ 02-11；02-12 ～ 02-25", "周采用完整七天；ARPU 按人日加权"],
      ["ADS 注册队列", "注册日 × 平台", "D1 截止 03-24；D7 截止 03-18", "成熟前不填人数"],
      ["月、季、年", "自然月、季度、年", "本案例 1–2 月完整，3 月不完整", "季度与年度覆盖不足"],
      ...results.model.splits.map((s,i) => [["模型训练","超参验证","独立留出测试"][i],"玩家 × 注册日",s.start+" ～ "+s.end,s.n+" 名，前后集合隔开 7 天"]),
    ]],
  ["业务问题", "版本上线后需要回答的问题", ["问题", "证据", "上线前／后实测", "解读"],
    [
      ["活跃规模是否下滑", "日均 DAU", Object.values(results.periods).map(v=>v.dau.toFixed(1)).join(" → "), "连续两个 14 天窗口"],
      ["净付费是否转弱", "净 ARPU（元）", Object.values(results.periods).map(v=>v.arpu.toFixed(2)).join(" → "), "并行看购买人日率与退款金额率"],
      ...["Android","iOS"].map(platform=>[platform+" 新客回访如何变化","D7 留存",
        ["上线前","上线后"].map(phase=>pct(results.cohorts[platform+" "+phase].d7)).join(" → "),
        "联看 D1、教程完成、崩溃，检查版本与渠道"]),
      ["首日能否识别高风险玩家", "D7 未回访预测", "随机森林 AP "+results.model.scores["随机森林"].AP.toFixed(3), "与常数及逻辑回归比较"],
    ]],
];

const scenarios = JSON.parse(await fs.readFile(path.join(root, "summary", "scenarios.json"), "utf8"));
const largest = [...scenarios.daily.rows].sort((a,b)=>a[4]-b[4])[0];
const months = scenarios.months;
const progression = scenarios.cohorts.by_story.filter(x=>x.platform==="Android" && x.period==="上线后");
const withStory = progression.find(x=>x.story);
const withoutStory = progression.find(x=>!x.story);
const from = (key, format) => months.map(m=>format(m[key])).join(" → ");
docs[1][3].push(
  ["同星期 DAU 基线","DWS 玩家日 + ODS 注册","上线日前四周相同星期的 DAU 均值","平台×注册阶段差额加总"],
  ["WAU／沉默回流","DWS 有效会话","周内去重；首次活跃距上次至少 15 天计回流","完整周，有至少 14 日观察历史"],
  ["D14 留存","DWS 有效会话","注册后第 14 个自然日回访人数／新客人数","成熟队列；注意跨版本"],
  ["月净 ARPU","DWS 月账表","月付费率 × 毛 ARPPU − 当月退款额／MAU","按自然月去重玩家"],
  ["头部付费贡献","DWS 月账表","付费额前 10% 玩家毛流水／毛流水","人数向上取整；同额按玩家 ID"],
  ["7 天订单退款率","DWD 订单明细","购买后 7×24 小时内退款订单／当月购买订单","按购买月；固定观察窗"],
  ["次月付费复购率","月度付费玩家交集","本月再次付费的上月付费玩家／上月付费玩家","需两个月完整"],
);
docs[3][3].push(
  ["上线日巡检","自然日 × 平台 × 阶段","02-12 vs 此前四个周四","回补后数据；长期趋势仍可干扰"],
  ["活跃与回流","周一至周日，玩家去重","01-19 周至 03-16 周","展示 9 个完整周"],
  ["版本获客及内容","注册队列 × 平台 × 来源","01-22～02-04 vs 02-12～02-25","D7 完整；部分上线前 D14 跨版本"],
  ["月经营分析","自然月 × 唯一玩家／订单","2026-01、2026-02","3 月仅到 25 日，不纳入完整月对比"],
  ["季度与年度规划","版本、成熟注册队列、同比","当前窗口无完整季度或年度","需要更多版本、成本及活动曝光"],
);
docs[4][3].push(
  ["日级｜DAU 缺口主要在哪","平台 × 注册阶段 DAU 贡献",largest[0]+" "+largest[1]+"："+largest[4].toFixed(1)+" 人","与四个同星期基准对比"],
  ["周级｜活跃由谁贡献","WAU 分解与沉默 14 天回流",scenarios.weeks.length+" 个完整周","新客、持续、回流、晚首次活跃"],
  ["版本｜新客质量是否变化","平台 × 获客来源 D7／D14",scenarios.cohorts.by_channel.length+" 个分组","队列留存可算，缺成本无法算 ROI"],
  ["版本｜剧情触达与回流","上线后 Android 有／无触达 D7",pct(withStory.d7)+" / "+pct(withoutStory.d7),"分组关联，后续补章节埋点"],
  ["月级｜收入由什么驱动","月净 ARPU、付费率与毛 ARPPU",from("net_arpu",x=>x.toFixed(2))+" 元","按自然月对净额与去重 MAU"],
  ["月级｜收入是否集中","前 10% 付费者毛流水占比",from("top_10_share",pct),"观察头部集中度与次月复购"],
  ["月级｜退款是否抬升","购买订单七天内退款率",from("refund_7d",pct),"退款发生月现金另列"],
  ["季度／年度｜内容与预算","D30／D90、版本回流、LTV/CAC","当前窗口仅支持口径设计","需要更长历史、成本和版本曝光"],
);
const book = Workbook.create();
for (const [name, title, headers, rows] of docs) {
  const sheet = book.worksheets.add(name);
  sheet.showGridLines = false;
  const range = sheet.getRange("B2:E" + (5 + rows.length));
  range.format.font = { name: "Microsoft YaHei", size: 10, color: "#233B50" };
  range.format.verticalAlignment = "center";
  sheet.getRange("A1").format.columnWidth = 2.5625;
  [210, 210, 420, 330].forEach((width, i) => sheet.getCell(0, i + 1).format.columnWidthPx = width);
  sheet.getRange("B2").values = [[title]];
  sheet.getRange("B2:E2").format.borders = { bottom: { style: "thin", color: "#9EBDCC" } };
  sheet.getRange("B2").format.font = { name: "Microsoft YaHei", bold: true, size: 14, color: "#233B50" };
  sheet.getRange("B3").values = [[name]];
  const head = sheet.getRange("B5:E5");
  head.values = [headers];
  head.format.fill = "#F2F2F2";
  head.format.font = { name: "Microsoft YaHei", bold: true, size: 10, color: "#233B50" };
  head.format.horizontalAlignment = "center";
  const body = sheet.getRangeByIndexes(5, 1, rows.length, 4);
  body.values = rows;
  body.format.wrapText = true;
  body.format.rowHeight = 29;
  for (let i = 1; i < rows.length; i += 2) sheet.getRangeByIndexes(5+i, 1, 1, 4).format.fill = "#ECF3F7";
  sheet.freezePanes.freezeRows(5);
}

book.recalculate();
const output = await SpreadsheetFile.exportXlsx(book);
await output.save(path.join(root, "summary", "指标体系.xlsx"));
const previewDir = process.env.RPG_XLSX_PREVIEW;
if (previewDir) {
  await fs.mkdir(previewDir, { recursive: true });
  for (const [index, [name,, ,rows]] of docs.entries()) {
    const preview = await book.render({ sheetName: name, range: "A1:E"+(5+rows.length), scale: 1, format: "png" });
    await fs.writeFile(path.join(previewDir, index+".png"), new Uint8Array(await preview.arrayBuffer()));
  }
}

