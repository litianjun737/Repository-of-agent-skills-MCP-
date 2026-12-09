#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 EV-Charger-Weekly-2026-10-19.md 转换为与参考文件格式一致的 Excel 文件
参考格式：欧洲充电桩行业信息_2026-05-05.xlsx
- 5个Sheet：补贴政策 / 进口关税 / 展会信息 / 品牌动态 / 市场数据
- 6列：信息类别 / 标题 / 摘要 / 国家/地区 / 发布日期 / 来源链接
- 深蓝色表头(#1F4E79) + 隔行浅蓝(#EBF3FB) / 白色
"""

import openpyxl
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ─────────────────────────────────────────────
# 数据定义（5大维度）— W42（2026-10-12 至 2026-10-18）
# ─────────────────────────────────────────────

data = {
    "补贴政策": [
        {
            "信息类别": "补贴政策",
            "标题": "英国：五大OZEV充电桩补贴计划持续至2027年3月31日，2026年4月起强化申报证据要求",
            "摘要": "英国五个现行OZEV chargepoint grant计划（租房者/公寓业主、跨人行道充电、工作场所WCS、住宅房东、学校教育机构）均运行至2027年3月31日：租房者与公寓业主、跨人行道方案、WCS及房东计划统一为最高£500/插座（覆盖75%成本，房东年度上限200个插座），学校计划最高£2,000/插座。自2026年4月起OZEV对每笔申领增加照片证据要求（充电桩、序列号、停车位及建筑全景），私宅有车道业主不在补贴范围。安装须由OZEV授权安装商完成。",
            "国家/地区": "英国",
            "发布日期": "2026-10-15",
            "来源链接": "https://evtariff.co.uk/blog/how-to-install-home-ev-charger-uk",
        },
        {
            "信息类别": "补贴政策",
            "标题": "英国：LEVI基金持续推进英格兰10万个公共充电桩目标",
            "摘要": "英国OZEV主导的Local Electric Vehicle Infrastructure（LEVI）基金继续向英格兰地方当局提供资金与能力建设支持，目标新增10万个公共充电桩。LEVI支持机构（Energy Saving Trust、Cenex、PA Consulting）提供申请指导，受助地方当局须每半年报告能力资金使用情况；Cenex的NEVIS（National EV Insight & Strategy）数据工具免费向英格兰地方当局开放至2029年3月31日。",
            "国家/地区": "英国",
            "发布日期": "2026-10-14",
            "来源链接": "https://energysavingtrust.org.uk/100000-new-public-ev-chargepoints-for-england",
        },
        {
            "信息类别": "补贴政策",
            "标题": "德国：MiSpeL储能与充电点市场整合框架进入实施（背景）",
            "摘要": "德国联邦网络局（BNetzA）10月7日发布的《储能与充电点市场整合框架》（MiSpeL）本周进入实施初期，覆盖户用储能、大型共址储能和双向充电点（V2H/V2G），2027年9月30日前为过渡期。该框架为'充电+储能'与V2G商业模式提供监管基础，本周无新增细则。",
            "国家/地区": "德国",
            "发布日期": "2026-10-07",
            "来源链接": "https://elektrokern.com/berlin-germany-october-7-2026",
        },
        {
            "信息类别": "补贴政策",
            "标题": "英国：£1.9亿MSA战略充电计划SAU报告11月4日发布（背景）",
            "摘要": "OZEV £1.9亿战略充电基础设施计划（聚焦英格兰高速公路服务区电网容量升级）的第三方意见提交已于10月12日截止，CMA补贴咨询单元（SAU）报告仍定于11月4日发布，届时将明确'second comer charge'成本回收机制的最终设计。本周无新增进展。",
            "国家/地区": "英国",
            "发布日期": "2026-10-08",
            "来源链接": "https://www.taxxa.ai/news/2026/10/08/ozev-charging-scheme-submissions-deadline-moves-to-12-october",
        },
    ],
    "进口关税": [
        {
            "信息类别": "进口关税",
            "标题": "中欧混动车贸易谅解落地：中国产混动车对欧出口限35万辆/年，为期四年",
            "摘要": "中欧于10月8-9日北京磋商后于10月9日公布的谅解安排确认：中国产混合动力车（含HEV和PHEV）对欧盟出口首年配额35万辆，此后每年增长6%，为期四年，预计12月初由27国海关统一监测系统执行；配额不适用于在欧盟本地组装的车辆。该配额低于欧盟此前预计的2026年80万辆水平，但高于2025年全年实际出口量（约29万辆PHEV）。作为交换，中方同意不采取反制，并降低冰淇淋、橄榄油、鞋类及汽车零部件等约€40亿欧洲商品的MFN关税（欧方估算减税至少€2.25亿）。此为欧盟数十年来首次对中国制造商品实施硬性数量限制；欧盟10月15日峰会对安排表示欢迎。",
            "国家/地区": "欧盟/中国",
            "发布日期": "2026-10-09",
            "来源链接": "https://theeuropeanpost.eu/brussels-today/china-hybrid-car-quota-gives-brussels-a-fragile-truce",
        },
        {
            "信息类别": "进口关税",
            "标题": "中欧贸易磋商机制二次例会形成16项共识，EV反补贴案价格承诺程序继续推进",
            "摘要": "10月8-9日中欧贸易投资磋商机制第二次例会发表联合声明，形成16项具体成果，其中涉汽车两项：一是双方以符合世贸组织规则的方式就混动汽车贸易达成谅解（否决了此前欧盟试图要求中国'自愿'限制插混份额至15%以下的方案）；二是双方将继续电动汽车反补贴案企业价格承诺和复审相关程序（延续2026年1月'软着陆'共识，欧盟将确定替代反补贴关税的最低进口价格等机制）。中国汽车工业协会（CAAM）10月14日表示共识有助于稳定双方产业预期。价格承诺机制下，原加税差额留存中方出口企业。",
            "国家/地区": "欧盟/中国",
            "发布日期": "2026-10-14",
            "来源链接": "http://english.ce.cn/main/latest/202610/t20261015_3258854.shtml",
        },
        {
            "信息类别": "进口关税",
            "标题": "英国明确不跟随欧盟对华电动车加税与配额限制",
            "摘要": "英国商务大臣乔纳森·雷诺兹近日表态：英国不会跟随欧盟对中国电动车、混动车实施关税加码与配额限制，对华贸易政策将完全基于自身经济利益独立决策，但同时强调英国不会成为中国电动车'进入欧盟单一市场的后门'。奇瑞正研究借用日产桑德兰闲置产能，MG、比亚迪等品牌英国份额上升。英国与欧盟形成对华经贸'进取型开放'与'防御型保守'的分化，为中国新能源产业链进入英国市场提供窗口。",
            "国家/地区": "英国",
            "发布日期": "2026-10-16",
            "来源链接": "https://www.toutiao.com/article/7697067114117382683/",
        },
        {
            "信息类别": "进口关税",
            "标题": "中国拟自2027年4月1日起将NEV出口VAT退税率从13%下调至9%",
            "摘要": "据Benchmark Mineral Intelligence等机构分析，中国正准备自2027年4月1日起将新能源汽车出口增值税退税率从13%降至9%，将推高出口成本、压缩车企海外利润空间，与中欧配额安排叠加，进一步推动中国车企从整车出口转向海外本地化生产。另据乘联会数据，1-8月中国对欧盟PHEV出口49万辆（超过2025年全年的29万辆）。",
            "国家/地区": "中国/全球",
            "发布日期": "2026-10-15",
            "来源链接": "https://electriccarsreport.com/2026/10/global-ev-sales-september-2026/",
        },
        {
            "信息类别": "进口关税",
            "标题": "背景延续：EU对华BEV关税10/30永久生效；美国充电器税率~35-40%；CBAM缴费阶段运行中",
            "摘要": "三项背景持续有效：（1）欧盟对华BEV反补贴税10月30日转为永久（BYD 17%、Geely 18.8%、SAIC 35.3%等，有效期至2029年10月），价格承诺可作为替代，CUPRA Tavascan已获首批接受；（2）美国HS 8504.40中国产品综合税率维持约35-40%（0% MFN + 25%老301 + 10-12.5%强迫劳动301）；（3）欧盟CBAM自2026年1月进入缴费阶段，充电桩用钢/铝已纳入，2028年或扩大至汽车零部件。本周三项均无新增变化。",
            "国家/地区": "欧盟/美国/中国",
            "发布日期": "2026-10",
            "来源链接": "https://www.cnenergynews.cn/article/4Tan5A9D6Ux",
        },
    ],
    "展会信息": [
        {
            "信息类别": "展会信息",
            "标题": "eMove360° Europe 2026于10月13-14日慕尼黑举行，聚焦'AI驱动出行'",
            "摘要": "第十届eMove360° Europe于10月13-14日在慕尼黑Holiday Inn Munich-Westpark举行，主题'AI is driving the mobility'，议题涵盖自动驾驶法规与网络安全、电池技术与欧盟电池护照、EV无线充电、Charging & AI及车队电动化等。eMove360° Award充电与能源类别入围方案为enercity AG/Ambibox/AtlanticVentures的商用车队双向V2G充电系统，获奖者于10月13日晚颁奖礼公布。壳牌在会期发布2026电动出行车队研究。",
            "国家/地区": "德国",
            "发布日期": "2026-10-13",
            "来源链接": "https://www.frenus.com/event/emove360deg-europe-2026",
        },
        {
            "信息类别": "展会信息",
            "标题": "巴黎车展2026：16家中国车企25品牌参展，从整车出口转向欧洲本地化运营",
            "摘要": "2026巴黎车展上，包括零跑、比亚迪、小鹏、长安、赛力斯在内的16家中国车企、25个品牌参展（较2024年明显增加），且战略从整车出口转向本地化运营：长安宣布已在欧洲投资€11.8亿、设立8家子公司、本地化率超80%，计划2028年实现18万辆欧洲年产能、2030年35万辆；赛力斯AITO品牌宣布2027年秋进入欧洲，正推进欧盟整车型式认证。车展主办方称中国品牌在欧洲的认知度和市场存在持续提升。",
            "国家/地区": "法国",
            "发布日期": "2026-10-14",
            "来源链接": "https://www.ichongqing.info/2026/10/14/chinas-ev-strategy-in-europe-enters-a-new-phase-from-exports-to-integration",
        },
        {
            "信息类别": "展会信息",
            "标题": "Flotauto Lyon 2026车展设ChargeAuto充电专区，AC桩与中小功率DC方案集中亮相",
            "摘要": "第五届法国里昂Flotauto Rencontres设立ChargeAuto充电基础设施专区（IRVE），24家展商中10家展出充电桩：法国Watt In（ZE-Box 3.7-22 kW AC、ZE-Park双T2插座）、意大利Daze（Dazebox Pro/Duo/Urban系列AC桩，Urban款带户外支付终端）、德国Mennekes（Amedio Professional立柱、Amtron Professional Twincharge壁挂）、西班牙V2C（Denka 20-80 kW模块化DC桩）、奥地利NRGkick（32A智能充电线缆，OCPP管理）。中国品牌阳光电源Sungrow CDC 1000方案（最高800 kW，面向电动重卡车队）由法国CPO 50five New Energy展出。",
            "国家/地区": "法国",
            "发布日期": "2026-10-16",
            "来源链接": "https://www.flotauto.com/en/flotauto-lyon-2026-recharge-meeting",
        },
    ],
    "品牌动态": [
        {
            "信息类别": "品牌动态",
            "标题": "Wallbox：蒙特利尔机场YHU航站楼120台Pulsar Pro投运，规划总计168台",
            "摘要": "Wallbox 10月15日宣布与加拿大魁北克edp électrique合作，在蒙特利尔大都会机场（MET）YHU航站楼部署120台Pulsar Pro交流充电桩（11.5 kW），服务员工、访客及机场运营，在建新楼完工后再增48台至168台。项目采用Wallbox Power Sharing动态功率共享技术在场地电容内分组分配功率，Foresta平台负责集中网络管理与支付。Wallbox称交通枢纽是EV充电'下一阶段'的重要场景，强调规模化、可靠性与智能能源管理。",
            "国家/地区": "加拿大（欧洲企业，模式可复制至欧洲机场/枢纽）",
            "发布日期": "2026-10-15",
            "来源链接": "https://financialpost.com/globe-newswire/wallbox-and-edp-electrique-deploy-ev-charging-infrastructure-at-montreal-metropolitan-airport",
        },
        {
            "信息类别": "品牌动态",
            "标题": "Q-Park将GreenFlux充电管理平台扩展至德国与爱尔兰，转向自营CPO模式",
            "摘要": "欧洲大型停车运营商Q-Park宣布扩大与荷兰CPMS供应商GreenFlux（DKV Mobility旗下）合作：在2024年荷兰1,700个充电点成功迁移基础上，将爱尔兰约120个、德国700多个充电点迁移至GreenFlux平台，从'CPO-as-a-Service'外包模式转向自营CPO策略，自主掌控定价、电价结构与能源管理政策。GreenFlux已管理超35,000个充电点，系统可用率99.8%，宣称连接超120万充电点。大型物业/停车运营商正将充电运营视为核心能力。",
            "国家/地区": "荷兰/德国/爱尔兰",
            "发布日期": "2026-10-15",
            "来源链接": "https://www.parking.net/parking-news/q-park-expands-collaboration-with-cpms-provider-greenflux",
        },
        {
            "信息类别": "品牌动态",
            "标题": "德国CUBOS收购SCAPO，充电桩行业整合加速（运营超16,000个充电点）",
            "摘要": "德国能源服务商CUBOS宣布收购充电基础设施企业SCAPO（总部美因茨，聚焦黑森州和莱茵兰-普法尔茨州，提供充电设施、硬件、软件与负载管理），这是CUBOS自2025年12月以来的第四次收购（此前收购TotalEnergies的B2B充电业务），CUBOS在德运营充电点超16,000个，跻身德国头部CPO。CUBOS同时拥有自研硬件/软件及光伏、储能与智慧能源管理业务，强调'充电+储能+能源'一体化。德国CPO市场整合加速。",
            "国家/地区": "德国",
            "发布日期": "2026-10-15",
            "来源链接": "http://evcandi.com/news/cubos-strengthens-german-charging-business-acquisition-scapo",
        },
        {
            "信息类别": "品牌动态",
            "标题": "Tesla：美国Q3新增1,287个超充端口领跑行业，美国公共快充端口突破8万个",
            "摘要": "据充电数据平台Paren Q3报告（10月中旬发布），美国公共快充端口总数达80,964个（14,614个站点），Q3新增4,106个端口/664站。Tesla以新增1,287个端口（另有企业超充项目124个）居首，新建站平均13.1个端口（非Tesla站平均5个）；IONNA新增378个、沃尔玛344个。新增端口中250 kW及以上占比73%（去年同期60%），Tesla网络外400 kW以上占比35%（去年同期10%）。Q3快充会话5,040万次（+26% YoY），全国利用率15.9%。Tesla超充价格有所上涨。",
            "国家/地区": "美国",
            "发布日期": "2026-10-17",
            "来源链接": "https://www.163.com/dy/article/L9DDV66O05118UGF.html",
        },
        {
            "信息类别": "品牌动态",
            "标题": "壳牌发布2026车队电动出行研究：充电可靠性成为车队首选标准",
            "摘要": "壳牌在eMove360°会期发布的2026电动出行研究（基于美中新加坡和欧洲7,400次访谈）显示：EV驾驶者中33%为车队驾驶者（燃油车仅21%），24%电动车队用户年行驶超20,000公里；65%电动车队用户每周至少一次在工作场所充电；32%受访者将充电点可靠性列为首要选择标准，73%愿意绕路前往更可靠的充电站；43%考虑充电费率。壳牌指出，可靠充电基础设施正变得比单纯增加充电点数量更重要——车队正成为电动出行最强驱动力。",
            "国家/地区": "德国/欧洲",
            "发布日期": "2026-10-14",
            "来源链接": "https://www.ceiexpo.com/news/212771.html",
        },
    ],
    "市场数据": [
        {
            "信息类别": "市场数据",
            "标题": "欧洲9月EV销量创单月历史纪录：近60万辆（+39% YoY），BEV增长50%",
            "摘要": "Benchmark Mineral Intelligence数据显示，2026年9月欧洲EV销量约60万辆，同比+39%、环比+62%，超过6月前纪录约10%，创单月历史新高；其中BEV同比+50%，PHEV +16%。英国、法国、西班牙、葡萄牙、芬兰均创月度销量新高：法国近8万辆（+78%）、德国11.7万辆（+61%）、英国销量为8月的3.5倍以上（9月新车牌照季节性因素），英国EV份额维持约40%。1-9月欧洲累计EV销量390万辆（+30% YoY）。",
            "国家/地区": "欧洲",
            "发布日期": "2026-10-15",
            "来源链接": "https://electriccarsreport.com/2026/10/global-ev-sales-september-2026/",
        },
        {
            "信息类别": "市场数据",
            "标题": "欧洲1-9月BEV新车份额达23.2%（去年同期17.7%），欧美电动化差距拉大",
            "摘要": "据Reuters汇总数据，2026年1-9月欧洲BEV占新车销售份额23.2%，远高于去年同期的17.7%；同期美国BEV份额从8.5%降至6%（联邦$7,500税收抵免2025年9月到期后，前9个月美国EV销量-30.7%）。欧洲上半年在售电动车型超150款（2024年约100款），多款低于€25,000，可负担性改善是核心驱动。Transport & Environment指出中国厂商竞争加速了车型供给。",
            "国家/地区": "欧洲",
            "发布日期": "2026-10-16",
            "来源链接": "https://finance.yahoo.com/energy/articles/europe-buying-evs-never-while-170036368.html",
        },
        {
            "信息类别": "市场数据",
            "标题": "中国9月NEV出口55.8万辆创单月纪录，出口市场依赖度上升",
            "摘要": "据Benchmark Mineral Intelligence，中国9月国内EV销量111万辆（同比-18%，环比+7%），1-9月累计810万辆（-13% YoY）；同期乘用车NEV出口达创纪录的55.8万辆，显示国内需求走弱背景下车企对海外市场依赖加深。叠加中欧混动配额、欧盟BEV关税（10/30永久化）及2027年4月起出口VAT退税下调，中国车企出口模式正从整车出口向欧洲本地化组装转型。",
            "国家/地区": "中国/全球",
            "发布日期": "2026-10-15",
            "来源链接": "https://electriccarsreport.com/2026/10/global-ev-sales-september-2026/",
        },
        {
            "信息类别": "市场数据",
            "标题": "背景延续：英国公共桩124,738个、德国9月BEV份额34.5%（上周数据）",
            "摘要": "两项上周（10月7日前后）发布的市场数据作为背景延续：英国公共充电桩达124,738个（Zapmap Q3，超快充+39.1% YoY）；德国9月BEV份额34.5%创历史新高并首次超过汽柴油总和。本周无更新版本。",
            "国家/地区": "英国/德国",
            "发布日期": "2026-10-07",
            "来源链接": "https://www.fleetnews.co.uk/news/ultra-rapid-charge-point-growth-revealed-by-zapmap",
        },
    ],
}

# ─────────────────────────────────────────────
# 样式定义
# ─────────────────────────────────────────────

HEADER_FILL   = PatternFill("solid", fgColor="1F4E79")
BLUE_FILL     = PatternFill("solid", fgColor="EBF3FB")
WHITE_FILL    = PatternFill("solid", fgColor="FFFFFF")

HEADER_FONT   = Font(name="Microsoft YaHei", size=10, bold=True, color="FFFFFF")
DATA_FONT     = Font(name="Microsoft YaHei", size=10)

HEADER_ALIGN  = Alignment(horizontal="center", vertical="center", wrap_text=True)
DATA_ALIGN    = Alignment(horizontal="left", vertical="top", wrap_text=True)

thin = Side(border_style="thin", color="000000")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)

COL_WIDTHS = {
    "A": 14,   # 信息类别
    "B": 38,   # 标题
    "C": 60,   # 摘要
    "D": 16,   # 国家/地区
    "E": 14,   # 发布日期
    "F": 50,   # 来源链接
}

HEADERS = ["信息类别", "标题", "摘要", "国家/地区", "发布日期", "来源链接"]
KEYS    = ["信息类别", "标题", "摘要", "国家/地区", "发布日期", "来源链接"]

# ─────────────────────────────────────────────
# 写入 Excel
# ─────────────────────────────────────────────

wb = openpyxl.Workbook()
wb.remove(wb.active)  # 删除默认空 Sheet

for sheet_name, rows in data.items():
    ws = wb.create_sheet(title=sheet_name)

    # ---- 表头 ----
    ws.append(HEADERS)
    for col_idx, _ in enumerate(HEADERS, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill   = HEADER_FILL
        cell.font   = HEADER_FONT
        cell.alignment = HEADER_ALIGN
        cell.border = BORDER
    ws.row_dimensions[1].height = 30

    # ---- 数据行 ----
    for row_idx, record in enumerate(rows, start=2):
        ws.append([record[k] for k in KEYS])
        fill = BLUE_FILL if row_idx % 2 == 0 else WHITE_FILL
        for col_idx in range(1, len(KEYS) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.fill      = fill
            cell.font      = DATA_FONT
            cell.alignment = DATA_ALIGN
            cell.border    = BORDER
        ws.row_dimensions[row_idx].height = 72

    # ---- 列宽 ----
    for col_letter, width in COL_WIDTHS.items():
        ws.column_dimensions[col_letter].width = width

    # ---- 冻结首行 ----
    ws.freeze_panes = "A2"

# ─────────────────────────────────────────────
# 保存
# ─────────────────────────────────────────────

output_path = r"E:\Workbuddy数据\充电桩每周行业数据\weekly-report\EV-Charger-Weekly-2026-10-19.xlsx"
wb.save(output_path)
print(f"✅ Excel已生成：{output_path}")
