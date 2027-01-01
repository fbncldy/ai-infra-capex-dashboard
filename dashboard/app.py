"""
AI Infrastructure Capex Dashboard.

An overview of the AI compute value chain, then one tab per step from silicon
through the AI labs. Alphabet capex is extracted from 10-K filings; other figures
are sourced from company filings and industry data, with each source flagged.
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"

st.set_page_config(
    page_title="The AI Value Chain",
    page_icon="🛰️",
    layout="wide",
)

# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #
def load_capex() -> pd.DataFrame:
    df = pd.read_csv(DATA / "hyperscaler_capex.csv")
    df["capex_usd_b"] = df["capex_usd_m"] / 1000.0
    return df


def load_guidance() -> pd.DataFrame:
    return pd.read_csv(DATA / "capex_guidance_2026.csv")


def load_neoclouds() -> pd.DataFrame:
    return pd.read_csv(DATA / "neoclouds.csv")


def load_cowos() -> pd.DataFrame:
    return pd.read_csv(DATA / "cowos_capacity.csv")


def load_hbm() -> pd.DataFrame:
    return pd.read_csv(DATA / "hbm_market.csv")


def load_gw_projects() -> pd.DataFrame:
    return pd.read_csv(DATA / "gigawatt_projects.csv")


def load_csv(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA / name)


capex = load_capex()
guidance = load_guidance()
neo = load_neoclouds()
cowos = load_cowos()
hbm = load_hbm()
gw = load_gw_projects()
foundry = load_csv("foundry_players.csv")
systems = load_csv("systems_vendors.csv")
networking = load_csv("networking_vendors.csv")
dc_con = load_csv("dc_construction.csv")
labrev = load_csv("ai_lab_revenue.csv")
bench = load_csv("llm_benchmark.csv")
silicon_rev = load_csv("silicon_revenue.csv")
chatgpt = load_csv("chatgpt_users.csv")
bench_lab = load_csv("llm_benchmark_by_lab.csv")
telco_capex = load_csv("telecom_capex.csv")
capex_q = load_csv("hyperscaler_capex_quarterly.csv")
accel_rev = load_csv("accelerator_dc_revenue.csv")
telco_us = load_csv("telecom_us_series.csv")
ocf = load_csv("hyperscaler_ocf.csv")
fcf_transfer = load_csv("fcf_transfer.csv")
capex_layer = load_csv("capex_by_layer.csv")
si = load_csv("system_integrators.csv")
genai_bookings = load_csv("accenture_genai_bookings.csv")
semis = load_csv("semis_billings.csv")
net_full = load_csv("network_players_full.csv")
mobile_net = load_csv("mobile_networks.csv")
mobile_traffic = load_csv("mobile_traffic.csv")
fixed_traffic = load_csv("fixed_traffic.csv")
server_margins = load_csv("server_margins.csv")
hyp_returns = load_csv("hyperscaler_returns.csv")
inference_prices = load_csv("inference_prices.csv")
roce_layer = load_csv("roce_by_layer.csv")
semis_segments = load_csv("semis_segments.csv")
telco_tsr = load_csv("telco_tsr.csv")
telco_roce = load_csv("telco_roce.csv")
usage_depth = load_csv("ai_usage_depth.csv")
ent_spend = load_csv("enterprise_ai_spend.csv")
yc_share = load_csv("yc_ai_share.csv")
equip = load_csv("equipment_vendors.csv")
power_sup = load_csv("power_suppliers.csv")
semis_m = load_csv("semis_monthly.csv")
adoption = load_csv("cloud_ai_adoption.csv")
lab_hist = load_csv("lab_revenue_history.csv")
ant_ue = load_csv("anthropic_unit_economics.csv")
cves = load_csv("cve_counts.csv")
dc_power = load_csv("dc_power_by_region.csv")
apps = load_csv("app_supply_demand.csv")

DATA_UPDATED = "January 2027"

YEARS = sorted(capex["fiscal_year"].unique())
# Latest fiscal year in which every company has reported. Microsoft (Jun)
# and Oracle (May) close their years earlier, so the newest year in the
# file can cover only part of the group; totals must not mix the two.
_per_year = capex.groupby("fiscal_year")["company"].nunique()
YR = int(_per_year[_per_year == capex["company"].nunique()].index.max())

# Capex outlook, single source for every chart and sentence that describes the
# trajectory. Same fiscal-year basis as the reported history: a company whose
# fiscal 2026 has closed (Microsoft Jun, Oracle May) uses its actual, the rest
# their guidance midpoint.
FC_YEAR = int(guidance["year"].iloc[0])
_closed = capex[capex["fiscal_year"] == FC_YEAR].set_index("company")["capex_usd_b"]
CAPEX_FC = float(sum(_closed.get(co, mid) for co, mid
                     in zip(guidance["company"], guidance["capex_mid_b"])))
# 2027 aggregate consensus (Goldman citing the Street, Sep-2026: ~$1.1T, range
# $0.9-1.3T) covers the original five; no company split is published and
# SpaceX (xAI) has no 2027 consensus
CAPEX_CONSENSUS_B = 1100.0
# SpaceX, which owns xAI, joined the group in 2026 (model/add_spacex.py)
SPX_FC = float(guidance.loc[guidance["company"] == "SpaceX", "capex_mid_b"].iloc[0])
CAPEX_FC5 = CAPEX_FC - SPX_FC                       # the original five
_spx = capex[capex["company"] == "SpaceX"].set_index("fiscal_year")["capex_usd_b"]
_spx_ocf = ocf[ocf["company"] == "SpaceX"].set_index("fiscal_year")["ocf_usd_m"] / 1000
SPX_CAPEX_OCF_25 = _spx[2025] / _spx_ocf[2025] * 100
SPX_9M_FCF = 13.10 - 48.07      # 10-Q, nine months to Sep-2026: OCF less capex
# Free cash flow by basket and year (built by model/build_fcf_transfer.py)
_fcf = fcf_transfer.pivot(index="year", columns="group", values="fcf_b")
HYP_FCF, SEMI_FCF = _fcf["Hyperscalers"], _fcf["Semiconductors"]
FCF_CO = load_csv("fcf_2026e_by_company.csv")
FCF_NEG = [c for c, v in zip(FCF_CO["company"], FCF_CO["fcf_2026e_b"]) if v < -5]


LAB_RR = labrev.set_index("company")["revenue_b"]
_bl = bench_lab[bench_lab["lab"].isin(["OpenAI", "Anthropic", "Google"])]
GPQA_TOP = _bl.sort_values("date").groupby("lab")["score"].last()

# Semiconductor cycle (WSTS): annual totals, forecast, monthly growth
SEMI = semis.set_index("year")["sales_b"]
SEMI_REP_YR = int(semis.loc[semis["source_type"] == "reported", "year"].max())
SEMI_FC = semis[semis["source_type"] == "forecast"].set_index("year")["sales_b"]
SEMI_SEG = semis_segments.set_index(["year", "segment"])["sales_b"]
_sm = semis_m.dropna(subset=["yoy_pct"])
SEMI_LAST = _sm.iloc[-1]                              # latest month
SEMI_LAST_LABEL = pd.Timestamp(SEMI_LAST["month"]).strftime("%B %Y")
SEMI_YTD = semis_m[semis_m["month"].str[:4] == SEMI_LAST["month"][:4]]
SEMI_TROUGH = _sm.loc[_sm["yoy_pct"].idxmin()]        # deepest downturn
SEMI_PREV_PEAK = _sm[_sm["month"] < "2024-01"]["yoy_pct"].max()

# Anthropic prospectus: costs by function as a share of revenue
UE = ant_ue.set_index("period")
UE_COST = UE[["inference_m", "training_research_m", "distribution_m",
              "other_m"]].sum(axis=1)
UE_PCT = UE[["inference_m", "training_research_m"]].div(UE["revenue_m"],
                                                         axis=0) * 100
UE_OPM = (UE["revenue_m"] - UE_COST) / UE["revenue_m"] * 100   # operating margin
UE_LAST = UE.index[-1]                               # latest period (9M 2026)

# Adoption (Eurostat, EU firms with 10+ employees)
ADOPT = adoption.pivot(index="year", columns="series", values="share_pct")
CLOUD, CLOUD_SOPH, AI_USE = (ADOPT["Cloud: any paid service"],
                             ADOPT["Cloud: sophisticated services"],
                             ADOPT["AI: any AI technology"].dropna())
CHATGPT_LAST = chatgpt.iloc[-1]                      # latest weekly-user point
TEL_CAPEX = telco_capex.set_index("year")["telecom_capex_b"]
TEL_REP_YR = int(telco_capex.loc[telco_capex["source_type"] == "reported",
                                 "year"].max())
# Shareholder return since the first trading day of 2015, to the latest close
_tsr = telco_tsr.sort_values("year").groupby("company")
TSR_TOT = _tsr["adj"].last() / _tsr["adj"].first() * 100 - 100
TSR_YRS = float(_tsr["year"].last().iloc[0] - 2015)
TSR_CAGR = ((1 + TSR_TOT / 100) ** (1 / TSR_YRS) - 1) * 100
TSR_ASOF = pd.Timestamp(telco_tsr["note"].iloc[-1].split()[-1])
CVE = cves.set_index("year")["cves"]
CVE_LAST = int(cves["year"].max())
CVE_FULL = int(cves.loc[cves["source_type"] == "reported", "year"].max())


def money(v: float) -> str:
    """$B for markdown, with the minus sign outside the dollar sign."""
    return f"{'-' if v < 0 else ''}\\${abs(v):,.0f}B"


def fcf_level(v: float) -> str:
    return f"roughly break-even ({money(v)})" if abs(v) < 20 else f"about {money(v)}"


def listing(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]

BLUE, GREEN, YELLOW, RED, GREY = "#4285F4", "#34A853", "#FBBC04", "#EA4335", "#9aa0a6"
PURPLE = "#9334E6"

# One color per company, used consistently across all tabs.
COMPANY_COLORS = {
    "Alphabet": BLUE,
    "Amazon": YELLOW,
    "Meta": GREEN,
    "Microsoft": RED,
    "Oracle": PURPLE,
    "SpaceX": "#00838F",
}


st.title("The AI Value Chain")
st.caption(
    "Who builds, who pays and who earns across the AI buildout: company "
    "financials, capacity constraints and demand signals from chipmaking "
    "tools, materials and silicon through power, hyperscalers and the AI labs "
    "to the networks and customers that use the output. Figures from filings "
    "and primary sources."
)

(tab_overview, tab_equip, tab_silicon, tab_foundry, tab_systems, tab_network,
 tab_dc, tab_hyper, tab_neo, tab_labs, tab_si, tab_telco,
 tab_customer) = st.tabs([
    "📊 Overview",
    "🔬 1·Equipment & Materials",
    "⚙️ 2·Silicon & IP",
    "🏭 3·Foundry & Packaging",
    "🖥️ 4·Servers",
    "🔌 5·Networking",
    "⚡ 6·Data Centers",
    "☁️ 7·Hyperscalers",
    "🌩️ 8·NeoClouds",
    "🧠 9·AI Labs",
    "🧩 10·System Integrators",
    "📡 11·Telecoms",
    "👥 12·Customer",
])

# Capex view (all companies, all years), total capex
view = capex[capex["fiscal_year"] <= YR].copy()
latest = view[view["fiscal_year"] == YR]
prev = view[view["fiscal_year"] == (YR - 1)]

# --------------------------------------------------------------------------- #
# Overview — whole value chain
# --------------------------------------------------------------------------- #
with tab_overview:
    st.markdown("### 0 · Overview")

    total_now = latest["capex_usd_b"].sum()
    total_prev = prev["capex_usd_b"].sum()
    first_yr = min(YEARS)
    # like-for-like growth: only companies reported in the first year
    _lfl = view[view["fiscal_year"] == first_yr]["company"].unique()
    total_first = view[view["fiscal_year"] == first_yr]["capex_usd_b"].sum()
    _now_lfl = latest[latest["company"].isin(_lfl)]["capex_usd_b"].sum()
    cagr = (_now_lfl / total_first) ** (1 / (YR - first_yr)) - 1
    yoy = (total_now / total_prev - 1) * 100 if total_prev else 0
    cowos25 = float(cowos.loc[cowos.year == 2025, "cowos_kwpm"].iloc[0])
    cowos26_lo = float(cowos.loc[cowos.year == 2026, "cowos_kwpm_low"].iloc[0])
    cowos26_hi = float(cowos.loc[cowos.year == 2026, "cowos_kwpm_high"].iloc[0])
    tsmc25 = float(foundry.loc[(foundry.company == "TSMC") &
                               (foundry.year == 2025), "revenue_b"].iloc[0])

    st.markdown("#### Executive summary")
    st.markdown(
        f"- **The layers that sell compute, models and software are losing "
        f"pricing power**, because AI is making all three cheap. The money is "
        f"shifting to what "
        f"AI cannot easily copy, such as control of the customer, unique data, "
        f"regulatory licenses and products that are hard to switch away from.\n"
        f"- **The six biggest spenders will put about \\${CAPEX_FC:,.0f}B into "
        f"capital spending (capex) in fiscal 2026**, up from "
        f"\\${total_now:,.0f}B in fiscal 2025. They are Microsoft, Alphabet, "
        f"Amazon, Meta, Oracle and SpaceX, which owns xAI. "
        f"That is more than the world spends on upstream oil and gas (about "
        f"\\$570B), and the original five are expected to reach about "
        f"\\${CAPEX_CONSENSUS_B/1000:.1f}T in 2027. Because spending is growing "
        f"faster than the cash their businesses bring in, their free cash flow "
        f"falls from {money(HYP_FCF[2024])} in 2024 to "
        f"{fcf_level(HYP_FCF[2026])} in fiscal 2026 and about "
        f"{money(HYP_FCF[2027])} in 2027, and **the big spenders are borrowing more to pay for it**. They "
        f"issued \\$121B of bonds in 2025, four times their five-year average, "
        f"and SpaceX spent {money(-SPX_9M_FCF)} more cash than it made in the "
        f"first nine months of 2026.\n"
        f"- **Suppliers of scarce parts are earning record profits** because buyers "
        f"have nowhere else to go. WSTS expects the chip market to more than "
        f"double to \\${SEMI_FC.iloc[0] / 1000:.1f}T in {SEMI_FC.index[0]}, with "
        f"memory alone above \\$1T, and Micron earned an 87% gross margin on "
        f"\\$63.6B of revenue in its December quarter. Those costs flow down the "
        f"chain. Microsoft puts about \\$25B of its 2026 capex down to higher "
        f"memory and component prices, and server makers are raising prices on "
        f"signed orders by 20 to 45%. Power is the next bottleneck, since about "
        f"{gw['capacity_gw'].sum():.0f} GW of announced projects wait for grid "
        f"connections that take 3 to 5 years, and GE Vernova's order backlog "
        f"has reached \\$197B.\n"
        f"- **The hyperscalers now outspend the whole telecom industry**. Global "
        f"telecom capex was about \\${TEL_CAPEX[TEL_REP_YR]:.0f}B in "
        f"{TEL_REP_YR}, about what the Big-6 spend in "
        f"{TEL_CAPEX[TEL_REP_YR] / total_now * 12:.0f} months, because carriers "
        f"have no new network generation to build. Equipment vendors follow the "
        f"money, which is why Arista's revenue has quadrupled while Ericsson's "
        f"has shrunk.\n"
        f"- **AI infrastructure margins are likely to come under pressure** as "
        f"the work shifts from training models to running them (inference). "
        f"Inference is a more open market, where AMD, the hyperscalers' own "
        f"chips and startups can all compete with NVIDIA. Capacity also has to "
        f"grow with usage, because more queries need more chips, so costs rise "
        f"with revenue, unlike a fiber network where most costs are fixed.\n"
        f"- **Much of the debt in the buildout depends on the AI labs paying their "
        f"bills**. Their compute contracts back the NeoClouds' order books, which "
        f"in turn secure over \\$20B of loans against GPUs, so trouble at the "
        f"labs would spread to lenders. There are early signs of strain. Nscale "
        f"paused a campus for Anthropic in December 2026 while it looks for "
        f"about \\$30B of financing, two-thirds of the data centers asking for "
        f"Texas grid power have no customer yet, and Oracle's contract backlog "
        f"fell \\$26B to \\$638B in a quarter when it burned \\$24B of cash.\n"
        f"- **The AI labs risk a price squeeze** because their products are getting "
        f"hard to tell apart. About {CHATGPT_LAST['wau_m'] / 1000:.1f}B people "
        f"reportedly use ChatGPT each week but only about 5% paid at the last "
        f"count, the leading models score within a few points of each other, "
        f"and Chinese open models such as DeepSeek, Qwen and Kimi come close at "
        f"a fraction of the price. Labs that want to keep healthy margins will "
        f"need their own route to customers, unique data or their own "
        f"applications.\n"
        f"- **Cheap AI coding weakens software companies** whose main advantage was "
        f"the effort it took to build their product. Firms with deep workflow "
        f"integration, proprietary data or regulatory approval are safer, "
        f"because a rival cannot copy those by writing code. General business "
        f"software for mid-sized firms is most exposed, while industry software "
        f"with its own data is better placed.\n"
        f"- **AI shrinks the labor-heavy work IT service firms bill by the "
        f"hour**, even though it also brings them new deployment work. "
        f"Investors started pricing "
        f"this in during mid-2026, when Accenture, IBM and the large Indian IT "
        f"firms fell after AI-related guidance and TCS revenue declined for the "
        f"year. The AI labs have also started competing for the work, for "
        f"example through the services firm Anthropic launched in May 2026.\n"
        f"- **Companies take a long time to adopt new technology**, because it means "
        f"changing systems and ways of working. Cloud took "
        f"{int(CLOUD.index.max() - CLOUD.index.min())} years to go from "
        f"{CLOUD.iloc[0]:.0f}% to {CLOUD.iloc[-1]:.0f}% of EU firms, and AI is "
        f"at {AI_USE.iloc[-1]:.0f}%. The firms that do adopt spend heavily, with "
        f"enterprise AI spend at \\${ent_spend['spend_b'].sum():.0f}B in the "
        f"year to September 2026, 69% of it with three labs. New apps are being "
        f"released faster than people download them, and published software "
        f"vulnerabilities rose {CVE[CVE_LAST] / CVE[CVE_LAST - 1]:.1f} times in "
        f"{CVE_LAST}, partly because AI tools find flaws faster. In December "
        f"2026 the NSA urged an immediate move to post-quantum encryption after "
        f"AI companies reported findings that affect some encryption in use.\n"
        f"- **Today's AI leaders will be hard to displace**, because they make the AI "
        f"models themselves and already own much of the chain, from chips to "
        f"customers. Telecom carriers were in a weaker spot, since they owned "
        f"only the network and lost the value to the services built on top."
    )
    st.caption(f"Data last updated {DATA_UPDATED}.")
    st.markdown("---")

    st.markdown("##### Spend & demand (downstream)")
    d1, d2, d3, d4 = st.columns(4)
    d1.metric(f"Big-6 total capex FY{YR}", f"${total_now:,.0f}B", f"{yoy:+.0f}% YoY")
    d2.metric("Big-6 capex FY2026E", f"${CAPEX_FC:,.0f}B",
              f"+{(CAPEX_FC/total_now-1)*100:.0f}% vs FY25")
    d3.metric(f"Capex CAGR FY{first_yr}-{YR}", f"{cagr*100:.0f}%/yr",
              "AI-era acceleration")
    cw_backlog = float(neo.loc[neo["company"] == "CoreWeave", "backlog_b"].iloc[0])
    d4.metric("NeoCloud backlog (CoreWeave)", f"${cw_backlog:,.1f}B", "Q3 2026")

    st.markdown("##### Supply & constraint (upstream)")
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("CoWoS capacity 2025", f"{cowos25:.0f}k wpm", "~2× vs 2024")
    s2.metric("CoWoS 2026E", f"{cowos26_lo:.0f}-{cowos26_hi:.0f}k wpm",
              f"~{cowos26_lo/cowos25:.1f} to {cowos26_hi/cowos25:.1f}× vs 2025")
    s3.metric("TSMC revenue 2025", f"${tsmc25:.0f}B", "~70% foundry share")
    s4.metric("Named GW-scale pipeline", f"{gw['capacity_gw'].sum():.0f} GW",
              f"{len(gw)} flagship projects")

    st.markdown("#### Where value is captured: return on capital by layer")
    st.caption(
        "Aggregate ROCE of the representative players in each layer against a "
        "typical cost-of-capital band, with annual revenue growth for the same "
        "baskets shown above each bar. Returns show who captures value today "
        "and growth shows which layers are still early.")
    rl = roce_layer.sort_values("order")

    def _band(v):
        if v < 0:
            return "Below zero"
        return "Above cost of capital" if v >= 12 else "At or below cost of capital"
    rl = rl.assign(band=rl["roce_pct"].apply(_band))
    figrl = px.bar(
        rl, x="layer", y="roce_pct", color="band", text="roce_pct",
        category_orders={"layer": list(rl["layer"])},     # value-chain order
        color_discrete_map={"Above cost of capital": GREEN,
                            "At or below cost of capital": GREY,
                            "Below zero": RED},
        labels={"layer": "", "roce_pct": "Average ROCE (%)", "band": ""})
    figrl.update_traces(texttemplate="%{text:.0f}%", textposition="outside",
                        cliponaxis=False)
    figrl.add_hrect(y0=8, y1=11, fillcolor="rgba(154,160,166,0.20)",
                    line_width=0, annotation_text="typical cost of capital "
                    "(8 to 11%)", annotation_position="top right")
    figrl.add_annotation(xref="paper", x=0, y=1.13, yref="paper",
                         text="<b>Revenue growth p.a.</b>", showarrow=False,
                         xanchor="left", font=dict(size=11, color="#5f6368"))
    for _, gr in rl.iterrows():
        figrl.add_annotation(x=gr["layer"], y=1.04, yref="paper",
                             text=f"+{gr['growth_pct']:.0f}%", showarrow=False,
                             font=dict(size=11, color=BLUE))
    figrl.update_layout(height=460, legend_title="", yaxis_range=[-40, 80],
                        xaxis_tickangle=-30, margin=dict(t=80))
    st.plotly_chart(figrl, width="stretch")
    st.caption(
        "**Sources:** company filings (EDGAR XBRL); lab run-rates from Anthropic's "
        "S-1, Reuters/FT and Epoch AI.  \n**Notes:** aggregate ROCE for the latest fiscal year "
        "(combined operating income over combined capital employed), so larger "
        "players carry more weight; the Telecoms and Hyperscalers tabs show the "
        "same measure over time. The 8-11% band "
        "is a common cost-of-capital reference. Returns concentrate in the "
        "asset-light layers and thin where capital sits without pricing power; "
        "foundry is the exception, carried by TSMC's scarcity pricing, and "
        "the chip-equipment oligopoly earns returns level with the chip "
        "designers. The "
        "growth row (revenue growth, above each bar) separates young sub-band "
        "layers (NeoClouds, labs, compounding in triple digits) from mature "
        "ones (telecoms +1%, integrators +5%); growth only builds value where "
        "the return clears the band. Growth basis: 3-yr revenue CAGR 2022-2025, "
        "except NeoClouds (2-yr, CoreWeave) and the labs (Anthropic and OpenAI "
        "combined run-rate \\$30B in Dec-25 to \\$131B in Oct-26, annualized, "
        "per Epoch AI), "
        "both off a small base. Chip equipment uses fiscal years (ASML "
        "converted from euros). Labs estimated; Tokyo Electron, Digital Realty, "
        "TCS, Deutsche Telekom and Nebius excluded for lack of comparable "
        f"filings. Data as of {DATA_UPDATED}.")

    # --- Capital spending by layer -------------------------------------- #
    st.markdown("#### Capital spending across the AI value chain (\\$B)")
    layers = [("Hyperscalers", BLUE), ("Chipmakers", GREEN), ("NeoClouds", YELLOW)]
    figcl = go.Figure()
    for layer, col in layers:
        d = capex_layer[capex_layer["layer"] == layer].sort_values("year")
        figcl.add_trace(go.Bar(
            x=d["year"], y=d["capex_b"], name=layer, marker_color=col,
            marker_pattern_shape=["/" if s == "forecast" else ""
                                  for s in d["source_type"]]))
    cl_tot = capex_layer.groupby("year")["capex_b"].sum()
    figcl.add_trace(go.Scatter(
        x=cl_tot.index, y=cl_tot.values, mode="text",
        text=[f"${v:,.0f}B" for v in cl_tot.values], textposition="top center",
        showlegend=False, hoverinfo="skip"))
    figcl.update_xaxes(tickmode="array", tickvals=list(cl_tot.index),
                       ticktext=[f"{y}E" if y >= FC_YEAR else str(y)
                                 for y in cl_tot.index])
    figcl.update_layout(barmode="stack", height=400, hovermode="x unified",
                        legend_title="", legend_traceorder="reversed",
                        yaxis_title="Capex ($B)",
                        yaxis_range=[0, cl_tot.max() * 1.15])
    st.plotly_chart(figcl, width="stretch")
    _cl = capex_layer.pivot(index="year", columns="layer", values="capex_b")
    hyp_share = _cl["Hyperscalers"] / _cl.sum(axis=1) * 100
    st.caption(
        "**Sources:** 10-K and 20-F filings (EDGAR XBRL) and company cash-flow "
        "statements via stockanalysis.com; 2026 company guidance.  \n"
        "**Notes:** hatched bars are 2026E: actuals where the fiscal year has "
        "closed (Microsoft, Oracle, Micron), guidance midpoints otherwise (TSMC "
        "\\$60-64B, CoreWeave \\$37-39B, Nebius about \\$27B). Hyperscalers carry "
        f"about {hyp_share[2025]:.0f}% of the spend, and NeoClouds are the "
        f"fastest-growing layer, from {money(_cl['NeoClouds'][2024])} in 2024 to "
        f"about {money(_cl['NeoClouds'][FC_YEAR])} in 2026. Chipmakers are "
        "TSMC and Micron; SK Hynix and Samsung report in won (Samsung's capex "
        "also mixes in phones and displays), and labs' own builds and telecoms "
        "are excluded.")


# --------------------------------------------------------------------------- #
# 1 · Equipment & Materials  (toolmakers, materials, raw-material chokepoints)
# --------------------------------------------------------------------------- #
with tab_equip:
    st.markdown("### 1 · Equipment & Materials")
    _eq = equip.pivot(index="year", columns="company", values="revenue_b")
    _eq_full = _eq.dropna()                      # years with all four makers
    _eq_last = int(_eq_full.index.max())
    _eq_rl = roce_layer.set_index("layer").loc["Chip equipment"]
    _fy26 = {c: (_eq.loc[2026, c] / _eq.loc[2025, c] - 1) * 100
             for c in ("Applied Materials", "Lam Research", "KLA")}
    st.markdown(
        "- **Every chip factory relies on a handful of toolmakers**. ASML, Applied "
        "Materials, Lam Research, KLA and Japan's Tokyo Electron make the "
        "machines that print, deposit, etch and inspect chip layers, and ASML "
        "is the only company that makes the EUV (extreme ultraviolet) machines "
        "needed for the most advanced chips.\n"
        "- **Spending passes up the chain from one layer to the next**. Hyperscaler "
        "capex becomes NVIDIA revenue, NVIDIA's orders push chipmakers to build "
        "more factories, and that spending becomes revenue for the toolmakers, "
        f"who sold \\${_eq_full.loc[_eq_last].sum():.0f}B in their {_eq_last} "
        "fiscal years.\n"
        "- **The toolmakers earn some of the highest returns in the chain**, with a "
        f"combined return on capital of {_eq_rl['roce_pct']:.0f}%, because each process step "
        "is dominated by one or two suppliers that chipmakers cannot easily "
        "replace.\n"
        "- **The AI boom reached the toolmakers late**. Their revenue grew only "
        f"about {_eq_rl['growth_pct']:.0f}% a year from 2022 to 2025 because "
        "memory makers cut spending in the 2023 downturn, then fiscal 2026 brought "
        f"growth of {_fy26['Applied Materials']:.0f}% at Applied Materials (a "
        f"record \\${_eq.loc[2026, 'Applied Materials']:.1f}B), "
        f"{_fy26['Lam Research']:.0f}% at Lam and {_fy26['KLA']:.0f}% at KLA as "
        "new factories got under way.\n"
        "- **Some chip materials are bottlenecks too**. Ajinomoto makes about 95% of the "
        "ABF film used in AI chip packages, so when demand jumped it could "
        "raise prices about 30% from the second half of 2026, and it expects "
        "the shortage to last through 2027.\n"
        "- **Raw materials matter mainly as a supply risk**. China produces up to "
        "98% of the world's gallium and refines 84% of the rare earths used in "
        "magnets, and it has restricted exports since late 2024. The dashboard "
        "tracks them as a risk only, because AI's share of their demand cannot "
        "be measured.")

    st.markdown("---")
    st.markdown("#### Revenue by toolmaker (\\$B)")
    figeq = px.bar(
        equip, x="year", y="revenue_b", color="company", barmode="group",
        color_discrete_map={"ASML": BLUE, "Applied Materials": GREEN,
                            "Lam Research": YELLOW, "KLA": PURPLE},
        labels={"year": "Fiscal year", "revenue_b": "Revenue ($B)",
                "company": ""})
    figeq.update_layout(height=380, hovermode="x unified", legend_title="")
    st.plotly_chart(figeq, width="stretch")
    st.caption(
        "**Sources:** 10-K and 20-F filings (EDGAR XBRL); Applied Materials "
        "FY2026 from its Nov-2026 results release.  \n**Notes:** fiscal years "
        "end in October (Applied Materials), June (Lam, KLA) and December "
        "(ASML, converted from euros at ECB annual average rates, so its "
        "dollar growth includes currency moves). ASML has not yet reported "
        "2026. Tokyo Electron is excluded because it does not file with the "
        "SEC.")

    st.markdown("#### Chipmaker capex vs toolmaker revenue (\\$B)")
    _cm = capex_layer[capex_layer["layer"] == "Chipmakers"].set_index("year")
    figcas = go.Figure()
    figcas.add_trace(go.Bar(
        x=_eq_full.index, y=_eq_full.sum(axis=1), name="Toolmaker revenue "
        "(ASML, Applied, Lam, KLA)", marker_color=GREEN))
    figcas.add_trace(go.Scatter(
        x=_cm.index, y=_cm["capex_b"], name="TSMC + Micron capex",
        mode="lines+markers", line=dict(color=BLUE, width=3)))
    figcas.update_layout(height=340, hovermode="x unified", legend_title="",
                         yaxis_title="$B", xaxis_title="")
    st.plotly_chart(figcas, width="stretch")
    st.caption(
        "**Sources:** as above; chipmaker capex from the Overview capex chart "
        "(2026 guidance).  \n**Notes:** the toolmakers also sell to Samsung, "
        "SK Hynix, Intel and Chinese fabs, so their revenue exceeds the two "
        "chipmakers' capex shown here; the line shows the direction of the "
        "orders that reach them.")

    st.markdown("#### Materials with AI bottlenecks")
    st.dataframe(pd.DataFrame([
        {"Material": "ABF build-up film", "Role": "Insulating layers in the "
         "substrate under every AI chip package", "Key suppliers":
         "Ajinomoto (about 95%), Sekisui; substrates: Ibiden, Unimicron, "
         "Kinsus, Nan Ya PCB", "AI pressure point": "Film prices up about "
         "30% from H2 2026; shortage expected through 2027; next Ajinomoto "
         "plant due 2032"},
        {"Material": "Silicon wafers", "Role": "Base disc every chip is "
         "built on", "Key suppliers": "Shin-Etsu, SUMCO, GlobalWafers, "
         "Siltronic, SK Siltron", "AI pressure point": "Five suppliers; "
         "volumes track fab utilization"},
        {"Material": "Photoresists", "Role": "Light-sensitive coatings that "
         "carry the circuit pattern", "Key suppliers": "JSR, Tokyo Ohka "
         "Kogyo, Shin-Etsu, Sumitomo Chemical", "AI pressure point":
         "Leading-edge (EUV) resists come mainly from Japan"},
        {"Material": "Glass core substrates", "Role": "Stiffer, flatter "
         "replacement for organic substrates in large packages",
         "Key suppliers": "Corning, SKC (Absolics), Intel",
         "AI pressure point": "Pilot stage; relevant as AI packages outgrow "
         "organic substrates"},
    ]), width="stretch", hide_index=True)
    st.caption(
        "**Sources:** company disclosures; TrendForce, Tom's Hardware and "
        "trade press (ABF share and pricing).  \n**Notes:** supplier lists "
        "are the main names, not complete; shares are trade-press estimates.")

    st.markdown("#### Raw-material chokepoints: China's share (%)")
    _ck = pd.DataFrame([
        ("Gallium production", 98, "GaN power chips in AI server power "
         "supplies; RF chips"),
        ("Rare-earth refining (magnet elements)", 84, "Magnets in cooling "
         "fans, drives and generators"),
        ("Refining, average of 19 strategic minerals", 70, "Copper, lithium, "
         "graphite and others used across power and electronics")],
        columns=["item", "share", "use"]).iloc[::-1]
    figck = go.Figure(go.Bar(
        x=_ck["share"], y=_ck["item"], orientation="h", marker_color=RED,
        text=_ck["share"], texttemplate="%{text:.0f}%", textposition="outside",
        customdata=_ck["use"],
        hovertemplate="%{y}: %{x}%<br>%{customdata}<extra></extra>"))
    figck.update_layout(height=260, xaxis_range=[0, 110],
                        xaxis_title="China's share (%)")
    st.plotly_chart(figck, width="stretch")
    st.caption(
        "**Sources:** USGS (gallium, 2026); IEA Global Critical Minerals "
        "Outlook 2025 (refining average, China leads 19 of 20 minerals) and "
        "2026 (rare-earth magnet refining).  \n**Notes:** China restricted "
        "gallium, germanium and antimony exports to the US in December 2024 "
        "and seven heavy rare earths in April 2025; gallium and heavy "
        "rare-earth prices outside China run about five times domestic "
        "levels. Germanium (used in fiber-optic cable) is also exposed, but "
        "no comparable share was available.")

# --------------------------------------------------------------------------- #
# 2 · Silicon & IP  (accelerator design + HBM memory)
# --------------------------------------------------------------------------- #
with tab_silicon:
    st.markdown("### 2 · Silicon & IP")
    _m25 = SEMI_SEG[(SEMI_REP_YR, "Memory (storage)")]
    _m26 = SEMI_SEG[(SEMI_REP_YR + 1, "Memory (storage)")]
    st.markdown(
        "- **Chip sales are rising faster than at any time on record**, because AI "
        "needs far more compute and memory. Sales reached "
        f"\\${SEMI[SEMI_REP_YR]:,.0f}B in {SEMI_REP_YR} "
        f"(+{(SEMI[SEMI_REP_YR] / SEMI[SEMI_REP_YR - 1] - 1) * 100:.0f}%), WSTS "
        f"forecasts \\${SEMI_FC.iloc[0] / 1000:.2f}T for {SEMI_FC.index[0]} and "
        f"\\${SEMI_FC.iloc[1] / 1000:.2f}T for {SEMI_FC.index[1]}, and billings "
        f"through {SEMI_LAST_LABEL} already total "
        f"\\${SEMI_YTD['billings_b'].sum() / 1000:.2f}T.\n"
        "- **The chip industry has always moved in cycles**, with booms followed by "
        "busts within two to three years, because buyers over-order during "
        "shortages and then cut back. Monthly billings have swung from "
        f"{SEMI_TROUGH['yoy_pct']:.0f}% year on year in "
        f"{pd.Timestamp(SEMI_TROUGH['month']):%Y} to "
        f"+{SEMI_LAST['yoy_pct']:.0f}% in {SEMI_LAST_LABEL}, far above any "
        f"earlier peak (+{SEMI_PREV_PEAK:.0f}%).\n"
        "- **Most of the growth comes from compute and memory**, which are also the "
        "most cyclical parts of the market. Logic chips include the "
        "accelerators (the specialized chips, mostly NVIDIA GPUs, that train "
        "and run AI models), and memory includes the high-bandwidth memory "
        f"(HBM) that sits next to them. On WSTS's forecast memory alone rises "
        f"from \\${_m25:,.0f}B to \\${_m26:,.0f}B in {SEMI_REP_YR + 1}, while "
        "analog and other basic chips grow with the wider economy.\n"
        "- **NVIDIA dominates accelerators** because its chips and software are the "
        "standard tools for AI work. Its data-center revenue was \\$194B in "
        "fiscal 2026 and \\$107.6B in the October 2026 quarter alone (+110%), "
        "and it guides \\$130B of total revenue for the January quarter. AMD is "
        "a distant second.\n"
        "- **The hyperscalers' own chips are becoming real competition for NVIDIA**, "
        "because they cost the big buyers less. Broadcom, which builds Google's "
        "TPU and other custom chips, reported \\$22.3B of AI chip revenue in "
        "its October 2026 quarter (+245%) and raised its fiscal 2027 AI revenue "
        "outlook to \\$125B from \\$115B.\n"
        "- **Memory makers now earn the highest margins in the chain** because HBM "
        "is sold out. Micron's revenue went from \\$37B to \\$133B in its year "
        "to September 2026, and it earned an 87% gross margin on \\$63.6B in "
        "the December quarter, with 2027 HBM volumes and prices already fixed. "
        "Memory is also the most cyclical segment, so these margins may not "
        "last once new supply arrives, although management expects supply to "
        "stay tight through 2028.")

    st.markdown("---")
    st.markdown("#### Global semiconductor sales since 1990 (\\$B)")
    figsem = go.Figure()
    hist = semis[semis["source_type"] == "reported"]
    fc = semis[semis["source_type"] == "forecast"]
    figsem.add_trace(go.Bar(x=hist["year"], y=hist["sales_b"],
                            marker_color=BLUE, name="Reported"))
    figsem.add_trace(go.Bar(x=fc["year"], y=fc["sales_b"], marker_color=BLUE,
                            marker_pattern_shape="/", name="WSTS forecast"))
    figsem.update_layout(height=380, yaxis_title="Annual sales ($B)",
                         xaxis_title="Year", legend_title="",
                         hovermode="x unified")
    st.plotly_chart(figsem, width="stretch")
    st.caption(
        "**Sources:** WSTS Historical Billings Report; WSTS Autumn 2026 "
        "forecast (Dec-2026).  \n**Notes:** the industry cycles (2001 down "
        f"{(1 - SEMI[2001] / SEMI[2000]) * 100:.0f}%, 2009, 2019, 2023) but each "
        "peak is higher. In December WSTS raised its 2026 forecast from "
        f"\\$1.51T to \\${SEMI_FC.iloc[0] / 1000:.1f}T (billings through "
        f"{SEMI_LAST_LABEL}: \\${SEMI_YTD['billings_b'].sum():,.0f}B) and put "
        f"2027 at \\${SEMI_FC.iloc[1] / 1000:.1f}T. The forecast bars are "
        "derived from the growth rates and segment shares WSTS published.")

    st.markdown("#### Monthly billings: the cycle in one chart")
    sm = semis_m.dropna(subset=["yoy_pct"]).copy()
    sm["month"] = pd.to_datetime(sm["month"])
    figcyc = make_subplots(rows=2, cols=1, shared_xaxes=True,
                           vertical_spacing=0.06, row_heights=[0.5, 0.5])
    figcyc.add_trace(go.Scatter(
        x=sm["month"], y=sm["billings_3mma_b"], name="Monthly billings ($B)",
        mode="lines", line=dict(color=BLUE, width=2)), row=1, col=1)
    figcyc.add_trace(go.Bar(
        x=sm["month"], y=sm["yoy_pct"], name="Year-on-year growth (%)",
        marker_color=[GREEN if v >= 0 else RED for v in sm["yoy_pct"]],
        marker_line_width=0), row=2, col=1)
    figcyc.update_yaxes(title_text="$B per month (log)", type="log",
                        row=1, col=1)
    figcyc.update_yaxes(title_text="YoY %", row=2, col=1)
    figcyc.update_layout(height=480, showlegend=False, bargap=0,
                         hovermode="x unified")
    st.plotly_chart(figcyc, width="stretch")
    st.caption(
        "**Sources:** WSTS Historical Billings Report (monthly, 1986 to "
        f"{SEMI_LAST_LABEL}).  \n**Notes:** worldwide billings as a 3-month "
        "moving average, the basis WSTS and the SIA report; the top panel uses "
        "a log scale so earlier cycles stay visible. Red bars mark "
        "contraction; the 1996-98, 2001, 2009, 2019 and 2023 downturns each "
        f"followed a boom. Latest month: \\${SEMI_LAST['billings_3mma_b']:.0f}B, "
        f"+{SEMI_LAST['yoy_pct']:.0f}% year on year.")

    st.markdown("#### Market by segment: compute, memory and the base (\\$B)")
    figseg = go.Figure()
    for seg, color in (("Logic (compute)", BLUE), ("Memory (storage)", GREEN),
                       ("Other (analog/micro/discrete)", GREY)):
        s = semis_segments[semis_segments["segment"] == seg]
        figseg.add_trace(go.Bar(
            x=s["year"], y=s["sales_b"], name=seg, marker_color=color,
            marker_pattern_shape=["/" if t == "forecast" else ""
                                  for t in s["source_type"]]))
    figseg.update_layout(barmode="stack", height=380, legend_title="",
                         hovermode="x unified", yaxis_title="Sales ($B)",
                         xaxis_title="Year")
    st.plotly_chart(figseg, width="stretch")
    _mem = semis_segments[semis_segments["segment"] == "Memory (storage)"]
    _mem_tr = _mem[_mem["year"] <= SEMI_REP_YR].nsmallest(1, "sales_b").iloc[0]
    st.caption(
        "**Sources:** WSTS (2020-24 splits approximate; 2025 actual; 2026-27 "
        "from the Autumn 2026 forecast, derived from its stated logic figures "
        "and memory shares, hatched).  \n**Notes:** memory is "
        f"the most cyclical segment, from a \\${_mem_tr['sales_b']:.0f}B trough "
        f"({_mem_tr['year']}) to a forecast \\${_m26:,.0f}B "
        f"({SEMI_REP_YR + 1}) on HBM and memory prices, overtaking logic. The AI "
        "surge concentrates in logic and memory, which set the chain's supply "
        f"constraints. Data as of {DATA_UPDATED}.")

    st.markdown("#### Revenue by key player (\\$B)")
    figsi = px.bar(
        silicon_rev, x="fy", y="revenue_b", color="company", barmode="group",
        labels={"fy": "Fiscal year", "revenue_b": "Revenue ($B)", "company": ""},
        color_discrete_map={"NVIDIA": GREEN, "AMD": RED, "Broadcom": BLUE,
                            "Micron": YELLOW, "SK Hynix": PURPLE})
    figsi.update_layout(height=400, hovermode="x unified", legend_title="")
    st.plotly_chart(figsi, width="stretch")
    st.caption(
        "**Sources:** company filings (SK Hynix and Micron currency-converted, "
        "approximate).  \n**Notes:** total-company revenue. NVIDIA, Broadcom and "
        "Micron fiscal years are offset from calendar and plotted against the "
        "calendar year they mostly cover (NVIDIA FY2026, \\$215.9B, appears as "
        "2025). NVIDIA's data-center segment was about \\$194B; SK Hynix is the "
        "HBM leader (about 57% share).")

# --------------------------------------------------------------------------- #
# 3 · Foundry & Packaging  (TSMC CoWoS + the supply ceiling)
# --------------------------------------------------------------------------- #
with tab_foundry:
    st.markdown("### 3 · Foundry & Packaging")
    st.markdown(
        "- **TSMC is effectively the only foundry that can make leading-edge AI "
        "chips**, with about 70% of foundry revenue, because rivals have not "
        "matched its manufacturing quality at scale.\n"
        "- **Samsung and Intel have won little share despite spending tens of "
        "billions a year on factories**, because customers stay with TSMC's "
        "proven process. "
        "Both cut capex in 2025 while TSMC raised it.\n"
        "- **Advanced packaging (CoWoS) is the tightest step in making AI chips**. "
        "It places the processor and its memory side by side on one base so "
        "they can exchange data at full speed. Capacity rose about 5.5 times "
        "from 2023 to 2025 and reaches about 9 times by the end of 2026, yet it "
        "is still fully booked, and extra work goes to outside assembly firms "
        "such as ASE and Amkor.\n"
        "- **TSMC's packaging allocation decides which AI chips ship**, because "
        "packaging is so short. That gives a business worth only 7 to 9% of "
        "TSMC's revenue far more weight than its size suggests.")

    st.markdown("---")
    st.markdown("#### Revenue & capex by key player (\\$B)")
    st.caption(
        "**Sources:** TSMC, Samsung, Intel results (Samsung USD-converted KRW).  \n"
        "**Notes:** TSMC only manufactures chips others design; Samsung and "
        "Intel both design and make their own, so they are shown at "
        "total-company scale (Samsung incl. memory, phones and displays; Intel "
        "incl. products) and overstate the foundry business while showing "
        "relative investment scale.")
    fc1, fc2 = st.columns(2)
    fcolors = {"TSMC": BLUE, "Samsung Electronics": GREEN, "Intel": GREY}
    with fc1:
        figfr = px.bar(foundry, x="year", y="revenue_b", color="company",
                       barmode="group", color_discrete_map=fcolors,
                       labels={"year": "Year", "revenue_b": "Revenue ($B)",
                               "company": ""})
        figfr.update_layout(height=340, hovermode="x unified", legend_title="",
                            title="Revenue")
        st.plotly_chart(figfr, width="stretch")
    with fc2:
        figfc = px.bar(foundry, x="year", y="capex_b", color="company",
                       barmode="group", color_discrete_map=fcolors,
                       labels={"year": "Year", "capex_b": "Capex ($B)",
                               "company": ""})
        figfc.update_layout(height=340, hovermode="x unified", legend_title="",
                            title="Capex")
        st.plotly_chart(figfc, width="stretch")
    st.caption(
        "**Sources:** TSMC, Samsung, Intel results.  \n**Notes:** TSMC 2026E capex "
        "guidance \\$60-64B (reiterated in October); CoWoS is about 7-9% of TSMC "
        "revenue, with packaging "
        "overflow going to ASE and Amkor.")

    cowos25 = float(cowos.loc[cowos.year == 2025, "cowos_kwpm"].iloc[0])
    cowos26 = float(cowos.loc[cowos.year == 2026, "cowos_kwpm"].iloc[0])
    cowos26_lo = float(cowos.loc[cowos.year == 2026, "cowos_kwpm_low"].iloc[0])
    cowos26_hi = float(cowos.loc[cowos.year == 2026, "cowos_kwpm_high"].iloc[0])

    st.markdown("---")
    k1, k2, k3 = st.columns(3)
    k1.metric("CoWoS capacity 2025", f"{cowos25:.0f}k wpm", "~2× vs 2024")
    k2.metric("CoWoS 2026E", f"{cowos26_lo:.0f}-{cowos26_hi:.0f}k wpm", "fully booked")
    cowos23 = float(cowos.loc[cowos.year == 2023, "cowos_kwpm"].iloc[0])
    k3.metric("Growth 2023→2026E", f"~{cowos26/cowos23:.0f}×", "still supply-short")

    st.markdown("#### TSMC CoWoS capacity (k wafers/month)")
    cf = cowos.copy()
    figc = go.Figure(go.Bar(
        x=cf["year"], y=cf["cowos_kwpm"], marker_color=BLUE,
        error_y=dict(type="data", symmetric=False,
                     array=cf["cowos_kwpm_high"] - cf["cowos_kwpm"],
                     arrayminus=cf["cowos_kwpm"] - cf["cowos_kwpm_low"])))
    figc.update_layout(height=320, yaxis_title="k wafers/month", xaxis_title="Year")
    st.plotly_chart(figc, width="stretch")

    st.caption(
        "**Sources:** TrendForce.  \n**Notes:** CoWoS capacity rose about 5.5x "
        "from 2023 to 2025 and reaches about 9x on the 2026 midpoint (the bar "
        "range spans 6x to 11x); it remains sold out and is about 7-9% of TSMC "
        "revenue.")

# --------------------------------------------------------------------------- #
# 4 · Systems
# --------------------------------------------------------------------------- #
with tab_systems:
    st.markdown("### 4 · Servers")
    st.markdown(
        "- **Server makers were among the first to profit from AI**, because every "
        "GPU has to be built into a server rack before anyone can use it. Their "
        "revenue started to climb in 2023.\n"
        "- **Most AI servers are built by Taiwanese contract manufacturers** such as "
        "Foxconn, Quanta and Wistron, which make unbranded machines to the "
        "hyperscalers' own designs. That work pays less and is less visible "
        "than the branded servers sold by Dell, Supermicro and HPE.\n"
        "- **Server makers' growth depends on getting NVIDIA chips**. Supermicro, an early winner, "
        "grew from \\$3B of revenue to \\$39B in six years (year to June 2026), "
        "made \\$20B in its September quarter alone and guides \\$65-72B for "
        "fiscal 2027. Dell's server and storage revenue tripled to \\$42B in "
        "the October 2026 quarter, with \\$22B of AI servers and a record "
        "\\$132.3B AI backlog, and HPE's server revenue rose 40% to \\$25.2B "
        "in its year to October 2026.\n"
        "- **Server margins stay thin** because NVIDIA sets the price of the most valuable "
        "part. Server makers earn single-digit to low-teens margins, while "
        "NVIDIA earns about 60% on the same box.\n"
        "- **Server makers are now passing higher component costs on to buyers**, "
        "even on signed contracts, because memory prices have risen more than "
        "400% since early 2024. Dell, HPE, Lenovo and Supermicro are raising "
        "prices at delivery by 20 to 45%, and Dell asked XTX Markets for "
        "\\$62-70M more on a \\$549M fixed-price order, which XTX is contesting "
        "in court.\n"
        "- **Server buyers without hyperscaler bargaining power end up paying**. Trading "
        "firms such as Jane Street, Optiver and Hudson River Trading, among the "
        "largest buyers after the hyperscalers, have accepted the increases, so "
        "the server makers keep their margins and the extra profit goes to the "
        "memory makers.")

    st.markdown("---")
    st.markdown("#### Server revenue by vendor (\\$B)")
    figsy = px.bar(
        systems, x="year", y="revenue_b", color="company", barmode="group",
        color_discrete_map={"Dell ISG": BLUE, "Supermicro": GREEN,
                            "HPE Server": YELLOW,
                            "Foxconn (Cloud & Networking)": RED,
                            "Quanta (servers)": PURPLE,
                            "Wistron (servers)": "#00838F"},
        labels={"year": "Fiscal year", "revenue_b": "Revenue ($B)",
                "company": ""})
    figsy.update_layout(height=400, hovermode="x unified", legend_title="")
    st.plotly_chart(figsy, width="stretch")
    st.caption(
        "**Sources:** company filings (contract-manufacturer figures are "
        "server/cloud-segment estimates, currency-converted).  \n**Notes:** the "
        "branded vendors (Dell ISG, Supermicro, HPE) plus the Taiwanese "
        "contract manufacturers that carry most AI-server "
        "volume; Foxconn's Cloud & Networking segment alone (about \\$90B in "
        "2025) tops any branded OEM. Dell fiscal years are plotted on the "
        "calendar year they mostly cover; Supermicro's fiscal year ends in "
        "June. The 2026 HPE and 2027 Supermicro bars are guidance.")

    st.markdown("#### Operating margin: assembly vs the chip it ships (%)")
    sm = server_margins.sort_values("op_margin_pct")
    figsm = px.bar(
        sm, x="op_margin_pct", y="company", orientation="h",
        color=sm["company"].eq("NVIDIA").map({True: "chip", False: "assembler"}),
        color_discrete_map={"chip": GREEN, "assembler": GREY},
        text="op_margin_pct",
        labels={"op_margin_pct": "Operating margin (%)", "company": ""})
    figsm.update_traces(texttemplate="%{text:.0f}%", textposition="outside")
    figsm.update_layout(height=300, showlegend=False,
                        xaxis_range=[0, 70])
    st.plotly_chart(figsm, width="stretch")
    st.caption(
        "**Sources:** company filings (HPE and Foxconn estimated; others reported).  \n"
        "**Notes:** latest-year segment or group operating margin. Assemblers earn "
        "single digits to low teens because NVIDIA prices the scarce input and "
        "itself runs about 60% on the same box; the contract manufacturers "
        "(Foxconn about 3-4%) sit "
        f"lowest. Data as of {DATA_UPDATED}.")

    st.markdown("#### Memory inflation flows through to server prices "
                "(reported increase, %)")
    spi = load_csv("server_price_inflation.csv").iloc[::-1]
    figspi = go.Figure(go.Bar(
        x=spi["low_pct"], y=spi["item"], orientation="h",
        marker_color=[GREEN if i.startswith("Memory") else GREY
                      for i in spi["item"]],
        error_x=dict(type="data", symmetric=False,
                     array=(spi["high_pct"] - spi["low_pct"]).fillna(0),
                     arrayminus=[0] * len(spi), color="#5f6368"),
        text=spi["label"], textposition="outside",
        hovertemplate="%{y}: %{text}<extra></extra>"))
    figspi.update_layout(height=280, xaxis_title="Price increase (%)",
                         xaxis_range=[0, spi["low_pct"].max() * 1.25])
    st.plotly_chart(figspi, width="stretch")
    st.caption(
        "**Sources:** Financial Times (Nov-2026), citing JPMorgan research, "
        "people familiar with the deals and XTX's court filings against Dell.  \n"
        "**Notes:** the increase scales with memory's share of the bill of "
        "materials. CPU nodes, where memory is a large part of the cost, have "
        "tripled; GPU servers, dominated by the GPU, rose 20 to 30%, with some "
        "re-quotes on signed deals up to 45%. Bars show the lower bound, and "
        "whiskers the reported range. Most figures come from unnamed sources, "
        "and the XTX case is ongoing.")

# --------------------------------------------------------------------------- #
# 5 · Networking
# --------------------------------------------------------------------------- #
with tab_network:
    st.markdown("### 5 · Networking")
    _oc = networking[networking["company"] == "Corning Optical"].set_index(
        "year")["revenue_b"]
    st.markdown(
        "- **As AI clusters pass 100,000 GPUs, the network decides how fast a "
        "model trains**, because chips spend time waiting for data from each "
        "other. That moves spending to the links inside data centers and to "
        "optics. NVIDIA sells its own networking (NVLink, InfiniBand), "
        "Broadcom supplies the switch chips, and Arista's revenue has roughly "
        "quadrupled since 2020.\n"
        "- **Older network vendors are buying their way into data-center optics**. Nokia's "
        "\\$2.3B purchase of Infinera, completed in February 2025, gave a "
        "mobile-era company a foothold in optical links for AI data centers.\n"
        "- **Fiber inside data centers is a second source of growth**, because AI "
        "clusters link far more chips together. Corning's optical sales rose "
        f"{(_oc[2025] / _oc[2024] - 1) * 100:.0f}% to \\${_oc[2025]:.1f}B in "
        "2025 and 44% to \\$2.38B in the September 2026 quarter, with "
        "data-center sales up 84%, and Meta signed a deal worth up to \\$6B.\n"
        "- **Vendors that sell mobile and carrier equipment face a flat market**, "
        "because 5G networks are largely built and US carriers plan only about "
        "\\$50B of capex in 2026 with no 6G build ahead. Meanwhile the "
        "hyperscalers' budget grew about 2.5 times in two years, which "
        "is why Arista is growing while Ericsson, Nokia Mobile Networks and "
        "Huawei are flat or shrinking.\n"
        "- **Optics and switch chips are the bottlenecks in networking**, because "
        "training now spreads across several sites and each rack moves more "
        "data and uses more power.")

    st.markdown("---")
    st.markdown("#### Key players: total revenue and capex (\\$B)")
    npcolors = {"Arista": GREEN, "Ciena": BLUE, "Nokia": YELLOW,
                "Ericsson": "#0082F0"}
    np1, np2 = st.columns(2)
    with np1:
        fignr = px.bar(net_full, x="year", y="revenue_b", color="company",
                       barmode="group", color_discrete_map=npcolors,
                       labels={"year": "Year", "revenue_b": "Revenue ($B)",
                               "company": ""})
        fignr.update_layout(height=340, hovermode="x unified",
                            legend_title="", title="Revenue")
        st.plotly_chart(fignr, width="stretch")
    with np2:
        fignc = px.bar(net_full, x="year", y="capex_b", color="company",
                       barmode="group", color_discrete_map=npcolors,
                       labels={"year": "Year", "capex_b": "Capex ($B)",
                               "company": ""})
        fignc.update_layout(height=340, hovermode="x unified",
                            legend_title="", title="Capex")
        st.plotly_chart(fignc, width="stretch")
    st.caption(
        "**Sources:** company filings (Nokia and Ericsson USD-converted, capex "
        "approximate).  \n**Notes:** total-company figures. All four are asset-light, "
        "capex about 1-3% of revenue; the divergence is the story, Arista has "
        "roughly quadrupled since 2020 while Nokia and Ericsson have shrunk.")

    st.markdown("#### Network infrastructure and data-center networking (\\$B)")
    fign4 = px.bar(
        networking, x="year", y="revenue_b", color="company", barmode="group",
        color_discrete_map={"Arista": GREEN, "Ciena": BLUE, "Nokia NI": YELLOW,
                            "Corning Optical": PURPLE},
        labels={"year": "Year", "revenue_b": "Revenue ($B)", "company": ""})
    fign4.update_layout(height=340, hovermode="x unified", legend_title="")
    st.plotly_chart(fign4, width="stretch")
    st.caption(
        "**Sources:** company filings (Corning from its 10-K segment tables).  \n"
        "**Notes:** the AI-exposed side. Arista and Ciena are pure-plays (total "
        "revenue); Nokia is Network Infrastructure only (fixed, IP and optical, "
        "excludes mobile; +9% in 2025, now includes Infinera); Corning is its "
        "Optical Communications segment (fiber, cable and connectivity), whose "
        "net income rose 71% to about \\$1.0B in 2025. Cisco's Networking "
        "segment (about \\$28-30B) sits in a diversified firm and is left out.")

    st.markdown("#### Mobile networks (\\$B)")
    figmn = px.bar(
        mobile_net, x="year", y="revenue_b", color="vendor", barmode="group",
        color_discrete_map={"Ericsson Networks": "#0082F0",
                            "Nokia Mobile Networks": YELLOW,
                            "Huawei ICT infrastructure": RED},
        labels={"year": "Year", "revenue_b": "Revenue ($B)", "vendor": ""})
    figmn.update_layout(height=340, hovermode="x unified", legend_title="")
    st.plotly_chart(figmn, width="stretch")
    st.caption(
        "**Sources:** company filings (segment figures currency-converted, "
        "approximate).  \n**Notes:** the mobile side, flat to declining since the 5G "
        "peak. Nokia Mobile Networks fell after losing the AT&T contract in "
        "2024; Huawei is the ICT infrastructure division (definitions changed "
        f"over time). Samsung and ZTE not charted. Data as of {DATA_UPDATED}.")

# --------------------------------------------------------------------------- #
# 5 · Power & Data Centers
# --------------------------------------------------------------------------- #
with tab_dc:
    st.markdown("### 6 · Data Centers")
    _con = dc_con[dc_con["source_type"] == "reported"].set_index("year")
    _rr = dc_con[dc_con["source_type"] == "run-rate"].iloc[0]
    _cy = int(_con.index.max())
    _rr_label = _rr["note"].split(", ")[-1]
    _pw = dc_power.set_index("region")
    _pw["y2030"] = _pw["installed_2025_gw"] + _pw["added_to_2030_gw"]
    _vt = power_sup[power_sup["company"] == "Vertiv"].set_index("year")[
        "revenue_b"]
    st.markdown(
        "- **US spending on data-center construction now exceeds spending on "
        "offices, warehouses or retail**, because AI demand took off while those "
        f"markets slowed. In {_cy} data centers drew "
        f"\\${_con.loc[_cy, 'datacenter_b']:.0f}B, level with offices "
        f"(\\${_con.loc[_cy, 'office_b']:.0f}B) and retail "
        f"(\\${_con.loc[_cy, 'retail_b']:.0f}B), and by {_rr_label} they were "
        f"running at \\${_rr['datacenter_b']:.0f}B a year, about twice "
        f"warehouses (\\${_rr['warehouse_b']:.0f}B).\n"
        "- **The US is set to build far more data-center capacity than anyone "
        "else**, because "
        "most AI demand and capital are there. Morgan Stanley expects the US to "
        f"add about {_pw.loc['United States', 'added_to_2030_gw']:.0f} GW by "
        "2030, roughly tripling its capacity, against "
        f"{_pw.loc['China', 'added_to_2030_gw']:.0f} GW in China and "
        f"{_pw.loc['Europe', 'added_to_2030_gw']:.0f} GW in Europe.\n"
        f"- **About {gw['capacity_gw'].sum():.0f} GW of very large data-center "
        "projects have been announced**. They come from hyperscalers building their own sites, "
        "from colocation firms such as Equinix and Digital Realty (which own "
        "the building and power and rent space to tenants) and from dedicated "
        "AI campuses such as Stargate, Hyperion and Colossus.\n"
        "- **Electricity is now the main limit on data-center growth**, because new "
        "high-voltage substations take 3 to 5 years to build. Seven of 13 US "
        "grid regions are projected to fall below safe reserve margins by "
        "2030, and Goldman estimates about \\$720B of grid investment is "
        "needed this decade.\n"
        "- **Makers of power equipment are gaining most from the power shortage**. GE "
        "Vernova's backlog reached \\$197B in the September 2026 quarter, with "
        "64 GW of gas turbines on order and 58 GW more reserved, and Vertiv, "
        "which sells data-center power and cooling, guides 2026 revenue up "
        f"{(_vt[2026] / _vt[2025] - 1) * 100:.0f}% to \\${_vt[2026]:.1f}B.\n"
        "- **Access to grid power decides where data centers get built**, "
        "because power is scarce, which makes on-site generation and nuclear "
        "deals valuable.\n"
        "- **Much of the announced data-center pipeline is speculative**, because developers "
        "lock up land and power before they have a tenant. In Texas, for "
        "example, about two-thirds of the data centers seeking grid power have "
        "no customer under contract (ERCOT, December 2026).\n"
        "- **Money is getting harder to raise for builders without a tenant with "
        "strong credit**. Nscale paused a campus for Anthropic in December 2026 "
        "while it looks for about \\$30B of financing, and lenders are cooling "
        "on projects that lack investment-grade contracts. If others stall, "
        "the capacity the hyperscalers fund from their own cash becomes more "
        "valuable.\n"
        "- **Skilled workers, especially electricians, are another physical "
        "limit**. Some 42% of US "
        "contractors report projects delayed by worker shortages, and "
        "electrical work is the largest skills gap that data-center operators "
        "report (38%). Supply responds slowly because new electricians need a "
        "multi-year apprenticeship.")

    st.markdown("---")
    st.markdown("#### Data centers vs offices, warehouses and retail "
                "(US construction, \\$B/year)")
    figdc = go.Figure()
    _rr_x = _cy + 1
    for col, name, color, dash in (
            ("datacenter_b", "Data centers", BLUE, "solid"),
            ("warehouse_b", "Warehouses", YELLOW, "solid"),
            ("retail_b", "Retail", GREEN, "solid"),
            ("office_b", "Offices", GREY, "dot")):
        figdc.add_trace(go.Scatter(
            x=_con.index, y=_con[col], name=name, legendgroup=name,
            mode="lines+markers", line=dict(color=color, width=3, dash=dash)))
        figdc.add_trace(go.Scatter(
            x=[_cy, _rr_x], y=[_con.loc[_cy, col], _rr[col]], name=name,
            legendgroup=name, showlegend=False, mode="lines+markers",
            line=dict(color=color, width=2, dash="dash"),
            marker=dict(symbol=["circle", "diamond-open"], size=[6, 11])))
    figdc.update_layout(height=360, legend_title="", yaxis_title="$B / year",
                        xaxis_title="", hovermode="x unified")
    figdc.update_xaxes(
        tickvals=list(_con.index) + [_rr_x],
        ticktext=[str(y) for y in _con.index] + [f"{_rr_label}<br>run-rate"],
        tickangle=-45)
    st.plotly_chart(figdc, width="stretch")
    _wh_pk = _con["warehouse_b"].idxmax()
    st.caption(
        "**Sources:** US Census Bureau, Value of Construction Put in Place "
        f"(private, {_con.index.min()}-{_cy} calendar-year totals; "
        f"{_rr_label} seasonally adjusted annual rate).  \n**Notes:** offices "
        "are general offices, which excludes data centers (Census files them "
        "under office); retail is commercial building excluding warehouses and "
        f"farms. Data centers grew from \\${_con['datacenter_b'].iloc[0]:.0f}B "
        f"({_con.index.min()}) to \\${_con.loc[_cy, 'datacenter_b']:.0f}B "
        f"({_cy}). Warehouses peaked at \\${_con['warehouse_b'].max():.0f}B in "
        f"{_wh_pk} after the e-commerce boom and have since fallen "
        f"{(1 - _rr['warehouse_b'] / _con['warehouse_b'].max()) * 100:.0f}%.")

    st.markdown("#### Data center capacity by region, 2025 vs 2030E (GW)")
    _pwp = _pw.reset_index()
    figpw = go.Figure()
    figpw.add_trace(go.Bar(
        x=_pwp["region"], y=_pwp["installed_2025_gw"], name="2025 installed",
        marker_color=BLUE, text=_pwp["installed_2025_gw"],
        texttemplate="%{text:.0f} GW", textposition="outside"))
    figpw.add_trace(go.Bar(
        x=_pwp["region"], y=_pwp["y2030"], name="2030E",
        marker_color=BLUE, marker_pattern_shape="/",
        text=[f"{v:.0f} GW (+{a:.0f})" for v, a in
              zip(_pwp["y2030"], _pwp["added_to_2030_gw"])],
        texttemplate="%{text}", textposition="outside"))
    figpw.update_layout(height=360, barmode="group", legend_title="",
                        yaxis_title="IT capacity (GW)",
                        yaxis_range=[0, _pwp["y2030"].max() * 1.18])
    st.plotly_chart(figpw, width="stretch")
    st.caption(
        "**Sources:** 2025 installed base: DC Market Insights (Nov-2026); "
        "additions to 2030: Morgan Stanley (Nov-2026), via press coverage.  \n"
        "**Notes:** IT load, the power available to servers (facility power "
        "with cooling is about a third higher). 2030E adds Morgan Stanley's "
        "projected additions to the 2025 base; the two sources differ in method, "
        "so read the levels as indicative. The implied US figure "
        f"({_pw.loc['United States', 'y2030']:.0f} GW) is close to Goldman "
        "Sachs's 152 GW. Europe is the region as each source defines it.")

    st.markdown("#### Power and cooling suppliers: revenue (\\$B)")
    figps = go.Figure()
    for co, color in (("GE Vernova", BLUE), ("Eaton", YELLOW),
                      ("Vertiv", GREEN)):
        s = power_sup[power_sup["company"] == co]
        figps.add_trace(go.Bar(
            x=s["year"], y=s["revenue_b"], name=co, marker_color=color,
            marker_pattern_shape=["/" if t == "guidance" else ""
                                  for t in s["source_type"]]))
    figps.update_layout(barmode="group", height=340, hovermode="x unified",
                        legend_title="", yaxis_title="Revenue ($B)")
    st.plotly_chart(figps, width="stretch")
    st.caption(
        "**Sources:** 10-K filings (EDGAR XBRL); GE Vernova and Vertiv Q3 2026 "
        "results (Oct-2026).  \n**Notes:** total-company revenue. GE Vernova "
        "spans gas power, wind and grid equipment (spun off from GE in 2024, "
        "so it starts in 2022); Eaton is a diversified electrical group; "
        "Vertiv sells data-center power and cooling, and its hatched 2026 bar "
        "is guidance (it stopped disclosing backlog after 2025). Siemens "
        "Energy and Schneider Electric report in euros and are not charted.")

    st.caption(
        "**Pipeline, financing and labor sources:** ERCOT Data Center State "
        "and Community Impact Report (Dec 2026); FT on Nscale (Dec 2026); AGC "
        "and NCCER 2026 Workforce Survey (1,830 responses; 42% report "
        "shortage-driven delays); Uptime Institute Global Data Center Survey "
        "2026 (electrical skills gap 38%); BLS (818,700 US electricians in "
        "2024, projected +9% by 2034).")

    st.markdown("---")
    st.markdown("#### Gigawatt-scale buildout")
    gw_named = gw["capacity_gw"].sum()
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Named GW-scale pipeline", f"{gw_named:.0f} GW",
              f"{len(gw)} flagship projects")
    p2.metric("Global DC capacity 2030E", "202 to 316 GW",
              "from ~107 GW in 2025")
    p3.metric("DC power demand", "+165%", "by 2030 (Goldman, vs '23)")
    p4.metric("HV substation lead time", "3-5 yrs")

    st.markdown("#### Flagship gigawatt-scale projects (announced capacity, GW)")
    gwp = gw.sort_values("capacity_gw")
    figg4 = px.bar(
        gwp, x="capacity_gw", y="project", orientation="h", color="operator",
        text="capacity_gw",
        labels={"capacity_gw": "Capacity (GW)", "project": "", "operator": ""},
        hover_data={"location": True, "status_2026": True, "capacity_gw": ":.1f"})
    figg4.update_traces(texttemplate="%{text:.1f} GW", textposition="outside")
    figg4.update_layout(height=360, legend_title="",
                        xaxis_range=[0, gw["capacity_gw"].max() * 1.18])
    st.plotly_chart(figg4, width="stretch")

    st.markdown("**Project detail**")
    st.dataframe(
        gw[["project", "operator", "location", "capacity_gw", "status_2026",
            "note"]].rename(columns={
            "project": "Project", "operator": "Operator", "location": "Location",
            "capacity_gw": "GW", "status_2026": "Status", "note": "Note"}),
        width="stretch", hide_index=True)
    st.caption(
        "**Sources:** company and project announcements.  \n**Notes:** announced or "
        "planned site totals at varying horizons (Hyperion's 5 GW scales to "
        "2030); most is still under construction, so read it as the build "
        "pipeline.")

    st.caption(
        "**Sources:** Goldman Sachs, IEA, DC Market Insights and Morgan Stanley "
        "(global capacity, 202 GW and 316 GW by 2030), NextBigFuture, Introl, "
        "Sherwood, Data Center Knowledge.  \n**Notes:** high-voltage substations take 3-5 years, 7 of "
        "13 US grid regions are projected below safety margins by 2030, and "
        "about \\$720B of grid spend is needed through 2030. Power, not capital, "
        "is the likely gate on the 2027+ buildout.")

# --------------------------------------------------------------------------- #
# 6 · Hyperscalers — capex deep-dive
# --------------------------------------------------------------------------- #
with tab_hyper:
    st.markdown("### 7 · Hyperscalers")
    st.markdown(
        "- **The six largest spenders will roughly double capex in 2026**, from "
        f"\\${total_now:,.0f}B in fiscal 2025 to \\${CAPEX_FC:,.0f}B, because "
        "they expect AI demand to keep outrunning their capacity. SpaceX, which "
        f"absorbed xAI, adds about \\${SPX_FC:.0f}B, more than Oracle, and the "
        f"original five are expected to reach about "
        f"\\${CAPEX_CONSENSUS_B/1000:.1f}T in 2027. These orders set how many "
        "chips, packages and gigawatts the rest of the chain has to supply.\n"
        "- **The hyperscalers increasingly pay for capex with borrowed money**, "
        "because capex now "
        "exceeds the cash their businesses generate. Capex was "
        f"{SPX_CAPEX_OCF_25:.0f}% of operating cash flow at SpaceX in 2025, 174% "
        "at Oracle in its year to May 2026 and 94% at Amazon in 2025. The "
        "original five issued \\$121B of bonds in 2025, four times their "
        "five-year average, and Alphabet raised about \\$85B of equity.\n"
        "- **At the original five, capex has doubled as a share of revenue since "
        "2023**, from 9-20% to 18-37% in fiscal 2025, and Oracle reached 83% in "
        "its year to May 2026. These businesses needed little capital a decade "
        "ago and are now some of the most capital-heavy companies in the "
        "world.\n"
        "- **Hyperscaler returns are starting to fall**. Return on capital is still about three times the "
        "telecom level, but it dropped in 2025 because capital employed grew "
        "faster than profit, and it will come under more pressure as the "
        "2025-26 spending starts to depreciate.")
    st.markdown("---")

    st.caption("**Notes:** actuals are total reported capex with no AI share "
               "applied; hatched bars are forecasts.")
    g = view.sort_values(["company", "fiscal_year"]).copy()
    g["yoy_%"] = g.groupby("company")["capex_usd_b"].pct_change() * 100
    # One stacking order for both capex charts: largest spender in the latest
    # complete year at the bottom; the legend is reversed so it reads like the
    # stack, top to bottom.
    stack_order = (view[view["fiscal_year"] == YR]
                   .groupby("company")["capex_usd_b"].sum()
                   .sort_values(ascending=False).index.tolist())

    colA, colB = st.columns(2)
    with colA:
        st.markdown("**Annual capex with 2026-27 outlook (\\$B)**")
        fc_year = FC_YEAR                                # 2026
        cons_year = fc_year + 1                          # 2027, aggregate only
        hist = capex[capex["fiscal_year"] <= fc_year]
        fig2 = go.Figure()
        totals = {}
        for co in stack_order:
            col = COMPANY_COLORS.get(co, GREY)
            act = hist[hist["company"] == co].sort_values("fiscal_year")
            fig2.add_trace(go.Bar(
                x=act["fiscal_year"], y=act["capex_usd_b"], name=co,
                marker_color=col, legendgroup=co))
            for y_, v in zip(act["fiscal_year"], act["capex_usd_b"]):
                totals[y_] = totals.get(y_, 0) + v
            # Guidance midpoint only where the fiscal year has not closed yet
            if fc_year not in set(act["fiscal_year"]):
                mid = float(guidance.loc[guidance["company"] == co,
                                         "capex_mid_b"].iloc[0])
                fig2.add_trace(go.Bar(
                    x=[fc_year], y=[mid], name=f"{co} (guidance midpoint)",
                    marker_color=col, marker_pattern_shape="/",
                    legendgroup=co, showlegend=False))
                totals[fc_year] = totals.get(fc_year, 0) + mid
        fig2.add_trace(go.Bar(
            x=[cons_year], y=[CAPEX_CONSENSUS_B],
            name="Original five (consensus, excl. SpaceX)",
            marker_color=GREY, marker_pattern_shape="/", showlegend=False))
        totals[cons_year] = CAPEX_CONSENSUS_B
        tx = sorted(totals)
        fig2.add_trace(go.Scatter(
            x=tx, y=[totals[x] for x in tx], mode="text",
            text=[f"~${totals[x]/1000:.1f}T" if x == cons_year
                  else f"${totals[x]:,.0f}B" for x in tx],
            textposition="top center", showlegend=False, hoverinfo="skip"))
        fig2.update_xaxes(
            tickmode="array", tickvals=tx,
            ticktext=[f"{x}E<br>(ex SpaceX)" if x == cons_year
                      else f"{x}E" if x >= fc_year else str(x) for x in tx])
        fig2.update_layout(barmode="stack", height=360, hovermode="x unified",
                           legend_title="", legend_traceorder="reversed",
                           yaxis_title="Capex ($B)", xaxis_title="Fiscal year",
                           yaxis_range=[0, max(totals.values()) * 1.15])
        st.plotly_chart(fig2, width="stretch")
        st.caption(
            "**Sources:** 10-K filings (EDGAR XBRL); SpaceX S-1/A and 10-Qs; "
            "2026 company guidance; 2027 consensus (Moody's, Goldman, BofA).  \n"
            "**Notes:** hatched bars are forecasts. Microsoft and Oracle have "
            "already closed fiscal 2026, so their 2026 bars are actuals; "
            "Alphabet, Amazon and Meta show guidance midpoints, and SpaceX its "
            "nine-month actual plus Q4 guidance of \\$35-40B. SpaceX starts in "
            "2023, the first year in its filings. 2027 is the consensus for the "
            "original five with no company split; SpaceX has no 2027 "
            "consensus, so it is left out of that bar.")
    with colB:
        st.markdown("**YoY capex growth (%)**")
        fig3 = px.bar(
            g[g["fiscal_year"] >= 2021], x="fiscal_year", y="yoy_%",
            color="company", barmode="group",
            color_discrete_map=COMPANY_COLORS,
            category_orders={"company": stack_order},
            labels={"fiscal_year": "Fiscal year", "yoy_%": "YoY growth (%)"})
        fig3.update_layout(height=360, hovermode="x unified", legend_title="",
                           legend_traceorder="reversed")
        st.plotly_chart(fig3, width="stretch")

    st.markdown("**Quarterly capex (\\$B)**")
    qv = capex_q.copy()
    qv["period_end"] = pd.to_datetime(qv["period_end"])
    qv["capex_b"] = qv["capex_usd_m"] / 1000.0
    qv = qv[qv["period_end"] >= "2023-01-01"]
    qv["quarter"] = (qv["period_end"].dt.year.astype(str) + " Q" +
                     qv["period_end"].dt.quarter.astype(str))
    # Oracle's quarters close a month early, so a new quarter can briefly hold
    # only Oracle; show a quarter only once every company has reported it.
    qv = qv[qv.groupby("quarter")["company"].transform("nunique")
            == capex_q["company"].nunique()]
    qv = qv.sort_values("period_end")
    figq = px.bar(
        qv, x="quarter", y="capex_b",
        color="company", barmode="stack", color_discrete_map=COMPANY_COLORS,
        category_orders={"company": stack_order},
        labels={"quarter": "Calendar quarter of period end",
                "capex_b": "Capex ($B)"})
    q_tot = qv.groupby("quarter", sort=False)["capex_b"].sum()
    figq.add_trace(go.Scatter(
        x=q_tot.index, y=q_tot.values, mode="text",
        text=[f"${v:,.0f}B" for v in q_tot.values],
        textposition="top center", showlegend=False, hoverinfo="skip"))
    figq.update_layout(height=380, hovermode="x unified", legend_title="",
                       legend_traceorder="reversed",
                       yaxis_range=[0, q_tot.max() * 1.15])
    st.plotly_chart(figq, width="stretch")
    cal25 = qv.loc[qv["period_end"].dt.year == 2025, "capex_b"].sum()
    st.caption(
        "**Sources:** 10-Q and 10-K filings (SEC EDGAR XBRL).  \n**Notes:** "
        "quarterly cash purchases of PP&E, derived from year-to-date 10-Q "
        "figures; each company's quarters sum exactly to its fiscal-year total. "
        "Bars group quarters by the calendar quarter they end in, so calendar "
        f"2025 sums to \\${cal25:,.0f}B against \\${total_now:,.0f}B for fiscal "
        "2025 in the annual chart: Microsoft's and Oracle's fiscal years end "
        f"mid-year. Data as of {DATA_UPDATED}.")

    st.markdown("---")
    st.markdown("#### How the capex is funded: capex vs operating cash flow")
    st.caption(
        "**Notes:** capex as a share of operating cash flow, both from 10-K "
        "filings; above 100% a company funds the gap externally.")
    fund = capex.merge(
        ocf, on=["company", "fiscal_year"], suffixes=("", "_ocf"))
    fund = fund[fund["fiscal_year"] >= 2020].copy()
    fund["capex_pct_ocf"] = fund["capex_usd_m"] / fund["ocf_usd_m"] * 100
    figf = px.line(
        fund.sort_values("fiscal_year"), x="fiscal_year", y="capex_pct_ocf",
        color="company", markers=True, color_discrete_map=COMPANY_COLORS,
        labels={"fiscal_year": "Fiscal year",
                "capex_pct_ocf": "Capex / operating cash flow (%)"})
    figf.add_hline(y=100, line_dash="dash", line_color=GREY,
                   annotation_text="capex = operating cash flow")
    figf.update_layout(height=380, hovermode="x unified", legend_title="")
    st.plotly_chart(figf, width="stretch")
    fy25 = fund[fund["fiscal_year"] == 2025].sort_values(
        "capex_pct_ocf", ascending=False)
    ratio_line = ", ".join(
        f"{r.company} {r.capex_pct_ocf:.0f}%" for r in fy25.itertuples())
    fy26 = fund[fund["fiscal_year"] == FC_YEAR]
    ratio26 = " and ".join(f"{r.company} {r.capex_pct_ocf:.0f}%"
                           for r in fy26.itertuples())
    st.caption(
        "**Sources:** 10-K filings (EDGAR XBRL), Janus Henderson, Wolf Street.  \n"
        f"**Notes:** FY2025: {ratio_line}. Fiscal 2026, closed so far: "
        f"{ratio26}. The original five issued \\$121B of bonds in 2025 (4x the "
        "\\$28B five-year average) incl. Meta's \\$30B and an Alphabet 100-year "
        f"bond, at sub-5% rates. Data as of {DATA_UPDATED}.")

    st.caption(
        "**Notes:** Microsoft's fiscal year ends June 30 and Oracle's May 31 (not "
        "calendar-aligned); Amazon capex includes fulfilment and logistics, not "
        "only AWS.")

    st.markdown("---")
    st.markdown("#### The free-cash-flow transfer: hyperscalers to chipmakers")
    ftr = fcf_transfer.copy()
    ftcolors = {"Hyperscalers": "#4FC3F7", "Semiconductors": BLUE}
    figft = go.Figure()
    for grp, col in ftcolors.items():
        g = ftr[ftr["group"] == grp].sort_values("year")
        rep = g[g["source_type"] == "reported"]
        figft.add_trace(go.Scatter(
            x=rep["year"], y=rep["fcf_b"], name=grp, mode="lines+markers",
            line=dict(color=col, width=3)))
        # dotted forecast segment, anchored to the last reported point
        fc = g[(g["source_type"] == "forecast") |
               (g["year"] == rep["year"].max())].sort_values("year")
        figft.add_trace(go.Scatter(
            x=fc["year"], y=fc["fcf_b"], name=f"{grp} (2026E)",
            mode="lines+markers", line=dict(color=col, width=3, dash="dot"),
            showlegend=False))
    figft.add_hline(y=0, line_dash="dash", line_color=GREY)
    figft.update_layout(height=380, hovermode="x unified", legend_title="",
                        yaxis_title="Free cash flow ($B)", xaxis_title="Fiscal year")
    st.plotly_chart(figft, width="stretch")
    st.caption(
        "**Sources:** company 10-K and 10-Q filings (EDGAR XBRL); 2026 capex as "
        "in the annual chart, with 2026 cash flow grown at its nine-month pace; "
        "2027 capex from consensus (Goldman citing the Street); NVIDIA FY2028 "
        "from its 75% growth guidance; Broadcom 2027 from its own line of "
        "sight; framing after BofA Global Research.  \n"
        "**Notes:** free cash flow is operating cash flow minus capex; solid is "
        "reported, dotted is 2026-27E. Hyperscaler FCF falls from "
        f"{money(HYP_FCF[2024])} (2024) to {fcf_level(HYP_FCF[2026])} in fiscal "
        f"2026, with {listing(FCF_NEG)} negative, and to about "
        f"{money(HYP_FCF[2027])} in 2027 as capex reaches about "
        f"\\${CAPEX_CONSENSUS_B/1000:.1f}T. Chipmaker FCF rises from "
        f"{money(SEMI_FCF[2025])} (2025) to about {money(SEMI_FCF[2026])} in 2026 "
        f"and {money(SEMI_FCF[2027])} in 2027, led by NVIDIA and Micron. "
        "Hyperscalers use fiscal years; chipmakers "
        "use the calendar year each fiscal year mostly covers, as in the "
        "Silicon tab. The hyperscaler line covers the original five: SpaceX "
        "has no 2027 consensus, and on its own it spent "
        f"{money(-SPX_9M_FCF)} more than it generated in the first nine months "
        f"of 2026. Data as of {DATA_UPDATED}.")

    st.markdown("---")
    st.markdown("#### Does the capex still earn its keep? ROCE over time")
    st.caption(
        "**Notes:** return on capital employed (operating income over total assets "
        "minus current liabilities); the shaded band is an estimated 8-10% cost "
        "of capital (Damodaran, software and internet sectors).")
    fighr = px.line(
        hyp_returns, x="year", y="roce_pct", color="company", markers=True,
        color_discrete_map=COMPANY_COLORS,
        labels={"year": "Year", "roce_pct": "ROCE (%)", "company": ""})
    fighr.add_hrect(y0=8, y1=10, fillcolor="rgba(154,160,166,0.20)",
                    line_width=0, annotation_text="hyperscaler WACC ~8-10%",
                    annotation_position="bottom right")
    fighr.update_layout(height=380, hovermode="x unified", legend_title="",
                        yaxis_range=[0, 35])
    st.plotly_chart(fighr, width="stretch")
    st.caption(
        "**Sources:** 10-K filings (EDGAR XBRL).  \n**Notes:** returns are still above the "
        "roughly 8-10% cost of capital and 3-4x telecom levels. The 2025 dip is "
        "the signal: Alphabet fell 31% to 26% as capital employed jumped "
        "(\\$361B to \\$493B) faster than income; most 2025-26 capex has not "
        "started depreciating, so the drag builds. Watch the depreciation "
        "assumptions: Microsoft extended data-center useful life from 15 to 25 "
        "years from FY2027, which lowers annual depreciation and lifts reported "
        "returns, though roughly two-thirds of recent capex is short-lived GPUs "
        "on a much faster replacement cycle. Amazon and Oracle sit lower "
        f"on retail and broader software mix. Data as of {DATA_UPDATED}.")

    st.markdown("---")
    st.markdown("#### 2026 outlook by company")
    st.caption(
        "**Notes:** same basis as the annual chart: the reported actual where a "
        "company's fiscal 2026 has closed (Microsoft, Oracle), otherwise the "
        "guidance midpoint, with the guided range shown as an error bar.")
    actual25 = view[view["fiscal_year"] == 2025].set_index("company")["capex_usd_b"]
    closed26 = capex[capex["fiscal_year"] == FC_YEAR].set_index("company")["capex_usd_b"]
    gtbl = guidance.copy()
    is_act = gtbl["company"].isin(closed26.index)
    for col in ("capex_low_b", "capex_mid_b", "capex_high_b"):
        gtbl[col] = gtbl[col].where(~is_act, gtbl["company"].map(closed26))
    gtbl["fy2025_actual_b"] = gtbl["company"].map(actual25)
    gtbl["growth_%"] = (gtbl["capex_mid_b"] / gtbl["fy2025_actual_b"] - 1) * 100
    gtbl["basis"] = is_act.map({True: "FY2026 actual", False: "Guidance midpoint"})
    msft_cy = float(guidance.loc[guidance["company"] == "Microsoft",
                                 "capex_mid_b"].iloc[0])
    act_note = {
        "Microsoft": f"Year to June 2026; separately guides ${msft_cy:.0f}B for "
                     "calendar 2026, incl. finance leases",
        "Oracle": "Year to May 2026; guides $90-95B for FY2027"}
    gtbl["note"] = [act_note.get(c, d) for c, d
                    in zip(gtbl["company"], gtbl["definition"])]
    gtbl["source"] = gtbl["source"].where(~is_act, "10-K (EDGAR XBRL)")
    gtbl = gtbl.set_index("company").loc[stack_order].reset_index()

    figg = go.Figure()
    figg.add_trace(go.Bar(x=gtbl["company"], y=gtbl["fy2025_actual_b"],
                          name="FY2025 actual", marker_color=GREY))
    figg.add_trace(go.Bar(
        x=gtbl["company"], y=gtbl["capex_mid_b"],
        name="FY2026 (hatched = guidance midpoint)", marker_color=BLUE,
        marker_pattern_shape=["" if b == "FY2026 actual" else "/"
                              for b in gtbl["basis"]],
        error_y=dict(type="data", symmetric=False,
                     array=gtbl["capex_high_b"] - gtbl["capex_mid_b"],
                     arrayminus=gtbl["capex_mid_b"] - gtbl["capex_low_b"])))
    figg.update_layout(barmode="group", height=360, legend_title="",
                       yaxis_title="Capex ($B)", hovermode="x unified")
    st.plotly_chart(figg, width="stretch")
    st.metric("Big-6 capex FY2026E", f"${gtbl['capex_mid_b'].sum():,.0f}B",
              f"+{(gtbl['capex_mid_b'].sum()/actual25.sum()-1)*100:.0f}% vs FY25")
    st.dataframe(
        gtbl[["company", "fy2025_actual_b", "capex_low_b", "capex_mid_b",
              "capex_high_b", "growth_%", "basis", "note", "source"]].rename(
            columns={"company": "Company", "fy2025_actual_b": "FY25 $B",
                     "capex_low_b": "FY26 low", "capex_mid_b": "FY26 mid",
                     "capex_high_b": "FY26 high", "growth_%": "Growth %",
                     "basis": "Basis", "note": "Note",
                     "source": "Source"}).style.format({
            "FY25 $B": "{:.1f}", "FY26 low": "{:.0f}", "FY26 mid": "{:.0f}",
            "FY26 high": "{:.0f}", "Growth %": "{:+.0f}"}),
        width="stretch", hide_index=True)
    amzn_q = capex_q[(capex_q["company"] == "Amazon")
                     & (pd.to_datetime(capex_q["period_end"]).dt.year == FC_YEAR)]
    amzn_ytd = amzn_q["capex_usd_m"].sum() / 1000
    amzn_mid = float(guidance.loc[guidance["company"] == "Amazon",
                                  "capex_mid_b"].iloc[0])
    st.caption(
        "**Notes:** memory inflation absorbs part of the increase (Microsoft "
        "flagged about \\$25B, Amazon added \\$20B on memory alone), so higher "
        f"capex is not one-to-one more compute. Amazon spent \\${amzn_ytd:,.0f}B "
        f"in the first {len(amzn_q)} quarters, so its reaffirmed "
        f"\\${amzn_mid:,.0f}B implies a much smaller final quarter. Meta's "
        "guidance includes finance-lease payments, a slightly broader basis than "
        "the cash actuals. Microsoft's calendar-2026 guide fell from \\$190B to "
        "\\$175B on an accounting change (longer data-center lives move leases "
        f"outside reported capex) and to \\${msft_cy:.0f}B in October on delayed "
        "third-party capacity deliveries.")

    st.markdown("---")
    st.markdown("#### Hyperscaler capex vs accelerator vendor revenue (\\$B)")
    st.caption(
        "**Notes:** combined Big-6 capex against NVIDIA and AMD data-center segment "
        "revenue, both reported; shows how much of the capex lands at the chip "
        "vendors.")
    cap_by_year = (view.groupby("fiscal_year")["capex_usd_b"].sum()
                   .loc[lambda s: s.index >= 2020])
    av = accel_rev.groupby("calendar_year")["dc_revenue_b"].sum()
    figr = go.Figure()
    figr.add_trace(go.Bar(
        x=cap_by_year.index, y=cap_by_year.values,
        name="Big-6 hyperscaler capex", marker_color=GREY))
    figr.add_trace(go.Bar(
        x=av.index, y=av.values,
        name="NVIDIA + AMD data-center revenue", marker_color=GREEN))
    figr.update_layout(barmode="group", height=360, legend_title="",
                       yaxis_title="$B", xaxis_title="Year",
                       hovermode="x unified")
    st.plotly_chart(figr, width="stretch")
    st.caption(
        "**Sources:** company filings.  \n**Notes:** NVIDIA's fiscal year ends in late "
        "January, so FY2026 (\\$194B data-center revenue) maps to calendar "
        "2025; AMD's data-center segment starts in 2022. Capex also funds land, "
        "buildings, power and networking, and the vendors sell beyond these "
        f"six buyers, so the series are not a closed loop. Data as of {DATA_UPDATED}.")

# --------------------------------------------------------------------------- #
# 7 · NeoClouds
# --------------------------------------------------------------------------- #
with tab_neo:
    st.markdown("### 8 · NeoClouds")
    st.markdown(
        "- **NeoClouds rent out scarce GPUs and borrow against the same GPUs to pay "
        "for them**. They buy accelerators (the specialized chips, mostly NVIDIA "
        "GPUs, that train and run AI models), install them in leased data "
        "centers and rent the capacity by the hour or on multi-year contracts. "
        "Their customers are AI labs such as OpenAI, Anthropic and Meta, "
        "companies training their own models, and the hyperscalers when their "
        "own buildout falls behind. Microsoft, for example, has been "
        "CoreWeave's largest customer and signed \\$17-19B with Nebius.\n"
        "- **The largest NeoClouds built over \\$100B of contracted orders in two "
        "years**, because labs needed capacity faster than the hyperscalers could "
        f"supply it. CoreWeave holds \\${cw_backlog:,.1f}B, Nscale about "
        "\\$105B and Nebius \\$45B. Nscale postponed its New York listing to "
        "2027 after investors reportedly offered \\$16-19B against the \\$35B "
        "it wanted.\n"
        "- **The NeoCloud business loses money today**, because the chips are paid for up "
        "front while the rent comes in over years. Nscale lost \\$1.02B on "
        "\\$140.6M of revenue in the first half of 2026, and Oracle, which runs "
        "the same model at much larger scale, spent \\$31B on capex in the "
        "quarter to November 2026 and burned \\$24B of cash.\n"
        "- **A few large tenants carry most NeoCloud contracts, so the risk is "
        "concentrated**. OpenAI added \\$11.2B to CoreWeave's order book and Meta "
        "committed \\$27B to Nebius. These contracts let NeoClouds borrow "
        "cheaply against their GPUs, but if one tenant slows down, much of the "
        "backlog and the debt behind it is exposed at once.\n"
        "- **Some NeoCloud contracts can be cancelled quickly**. The Anthropic and xAI deal "
        "signed in May 2026, priced near \\$38B per gigawatt a year, lets "
        "either side exit on 90 days' notice, according to SpaceX's listing "
        "prospectus.\n"
        "- **Nscale is the first NeoCloud to run short of money**. In December 2026 "
        "it paused its West Virginia campus for Anthropic, a six-year contract "
        "worth about \\$44.6B, because it needs roughly \\$30B of project "
        "financing, more than eight times its cash in September. Talks on an "
        "NVIDIA credit guarantee have not worked, it cancelled a \\$1.65B "
        "acquisition, and Anthropic can exit if financing or delivery slips. "
        "CoreWeave shares are down about two-thirds from their May peak. "
        "NeoClouds are under 10% of planned data-center spending for 2027-30, "
        "so a failure would hurt their shareholders more than the wider "
        "buildout.\n"
        "- **Many GPU rental contracts last longer than the chips that serve "
        "them**. Over \\$20B "
        "of sector debt is secured against GPUs that wear out in 4 to 6 years, "
        "while rental contracts can run past ten, so operators will have to "
        "buy new chips at prices nobody can predict. The industry assumes later "
        "tenants will accept older chips at lower prices, which has not been "
        "tested.\n"
        "- **NVIDIA helps finance its own customers**, acting as supplier, investor "
        "and sometimes guarantor, and it committed \\$1B to Nscale's pre-IPO "
        "round. Similar vendor financing came before the telecom overbuild of "
        "2000, because the company lending the money also profited from "
        "selling more equipment.\n"
        "- **Overall, NeoClouds are a leveraged bet that compute stays scarce**, "
        "because their debt only works while rental prices stay high.")
    st.markdown("---")

    c1, c2, c3 = st.columns(3)
    c1.metric("CoreWeave backlog (Q3 2026)", f"${cw_backlog:,.1f}B", "from $104.2B in Q2")
    c2.metric("Nebius 2026E capex", "~$27B", "raised from $20-25B (Nov-2026)",
              delta_color="off")
    c3.metric("Sector GPU-backed debt", ">$20B")

    st.markdown("**Contracted backlog vs 2025 revenue (\\$B)**")
    fign = go.Figure()
    fign.add_trace(go.Bar(x=neo["company"], y=neo["revenue_2025_b"],
                          name="2025 revenue", marker_color=GREEN))
    fign.add_trace(go.Bar(x=neo["company"], y=neo["backlog_b"],
                          name="Contracted backlog", marker_color=BLUE))
    fign.update_layout(barmode="group", height=320, legend_title="",
                       yaxis_title="$B", hovermode="x unified")
    st.plotly_chart(fign, width="stretch")
    st.caption(
        "**Sources:** company filings and press; FT on Nscale (Dec-2026, "
        "citing Bloomberg Intelligence for the NeoCloud share of spend); "
        "Bloomberg on the Anthropic contract (Nebius bar "
        "estimated from disclosed Microsoft \\$17-19B and Meta \\$27B "
        "contracts).  \n**Notes:** "
        f"CoreWeave's backlog (\\${cw_backlog:,.1f}B at Q3 2026, up from "
        "\\$104.2B in Q2) dwarfs revenue and is concentrated (OpenAI added "
        "\\$11.2B); Crusoe and Lambda are private (revenue only) and Nscale "
        "shows about \\$105B of contracted revenue (November 2026, per the FT; "
        "\\$103B in its IPO filing). "
        "Backlog measures contracted intent: terms vary and some carry 90-day "
        "termination rights. GPUs depreciate over 4-6 years while "
        "rental pricing can move faster, and over \\$20B of sector debt is "
        f"secured against them. Data as of {DATA_UPDATED}.")

# --------------------------------------------------------------------------- #
# 9 · AI Labs (demand)
# --------------------------------------------------------------------------- #
with tab_labs:
    st.markdown("### 9 · AI Labs")
    st.markdown(
        "- **AI lab revenue is concentrating in two labs**, because businesses are putting "
        f"most of their AI spending with them. Anthropic (\\${LAB_RR['Anthropic']:.0f}B) "
        f"and OpenAI (\\${LAB_RR['OpenAI']:.0f}B) run at about "
        f"\\${LAB_RR['Anthropic'] + LAB_RR['OpenAI']:.0f}B combined, and their "
        "compute contracts support the NeoClouds' order books and the "
        "hyperscalers' buildouts. Anthropic listed on Nasdaq in November 2026, "
        "and its prospectus puts Q3 2026 revenue at \\$17.0B.\n"
        "- **Running models for customers is now profitable, but training and "
        "research use up the margin**. Anthropic's prospectus shows cost of "
        "revenue (mostly inference compute) falling from "
        f"{UE_PCT.loc['FY2024', 'inference_m']:.0f}% of revenue in 2024 to "
        f"{UE_PCT.loc[UE_LAST, 'inference_m']:.0f}% in the first nine months of "
        "2026, as revenue grew much faster than serving costs. Research and "
        "development, mostly compute for training, took "
        f"{UE_PCT.loc[UE_LAST, 'training_research_m']:.0f}% of revenue, which "
        f"left an operating margin of {UE_OPM[UE_LAST]:.0f}%.\n"
        "- **The top AI models now perform about the same**, so capability alone no "
        "longer sets a lab apart. The three US leaders score within about "
        f"{GPQA_TOP.max() - GPQA_TOP.min():.0f} points of each other "
        f"({GPQA_TOP.min():.1f} to {GPQA_TOP.max():.1f}) on GPQA-Diamond, and "
        "one customer using a model does not make it better for the next, so "
        "there are no clear network effects.\n"
        "- **Chinese open-weight models put a floor under AI prices**. DeepSeek, "
        "Alibaba's Qwen, Zhipu's GLM and Moonshot's Kimi trail the best closed "
        "models by single digits at a third to a tenth of the price (DeepSeek "
        "charges about \\$0.27 per million input tokens). Anyone can run them "
        "on their own servers, which makes it easy for customers to switch.\n"
        "- **AI startups are moving to building applications on top of the "
        "models**, "
        "because that is where new products and customers are. About 80% of Y "
        "Combinator's 2025 companies are AI startups (customer adoption and "
        "spending are on the Customer tab).")

    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### Frontier-lab revenue (annualized run-rate, \\$B)")
        figlr = px.bar(
            labrev.sort_values("revenue_b"), x="revenue_b", y="company",
            orientation="h", text="revenue_b", color="company",
            color_discrete_map={"Anthropic": "#D2691E", "OpenAI": "#10A37F",
                                "xAI": GREY, "Mistral": RED},
            labels={"revenue_b": "Run-rate revenue ($B)", "company": ""})
        figlr.update_traces(texttemplate="$%{text:.1f}B", textposition="outside")
        figlr.update_layout(height=320, showlegend=False,
                            xaxis_range=[0, labrev["revenue_b"].max() * 1.2])
        st.plotly_chart(figlr, width="stretch")
        st.caption(
            "**Sources:** Anthropic S-1; Reuters/FT; Sacra; Epoch AI.  \n"
            "**Notes:** annualized run-rates at various dates (Anthropic Oct-26, "
            "OpenAI Sep-26, xAI Dec-25, Mistral Jan-26); Anthropic went from \\$1B "
            f"to \\${LAB_RR['Anthropic']:.0f}B in under two years. Run-rates "
            "overstate realized revenue: Anthropic's is 28 days times 13, while "
            "its Q3 revenue of \\$17.0B annualizes to about \\$68B. Anthropic also "
            "reports gross of cloud-reseller spend, OpenAI closer to net.")
    with c2:
        st.markdown("#### Frontier capability by lab (GPQA-Diamond, %)")
        figb = px.line(
            bench_lab, x="date", y="score", color="lab", markers=True,
            color_discrete_map={"OpenAI": "#10A37F", "Anthropic": "#D2691E",
                                "Google": BLUE, "Meta": "#7B68EE",
                                "DeepSeek (China)": RED},
            labels={"date": "", "score": "GPQA-Diamond (%)", "lab": ""},
            hover_data=["model"])
        figb.add_hline(y=65, line_dash="dash", line_color=GREY,
                       annotation_text="PhD-expert ~65%")
        figb.update_layout(height=320, legend_title="", yaxis_range=[0, 100],
                           hovermode="x unified")
        st.plotly_chart(figb, width="stretch")
        st.caption(
            "**Sources:** model and system cards to early 2026; Artificial "
            "Analysis and OpenRouter leaderboards since (two early points "
            "estimated).  \n**Notes:** best published GPQA-Diamond score per lab "
            "at major releases; leaderboard figures mix independent runs and "
            "self-reports and can differ by a point or two. The latest Chinese "
            f"point dates from January 2026. Data as of {DATA_UPDATED}.")

    st.markdown("#### Inference price collapse ($ per million tokens, log scale)")
    ip = inference_prices.copy()
    ip["date"] = pd.to_datetime(ip["date"])
    figip = px.line(
        ip.sort_values("date"), x="date", y="price_per_m",
        color="capability_class", markers=True, log_y=True,
        color_discrete_map={"GPT-3 class": GREY, "GPT-4 class": BLUE},
        hover_data=["model"],
        labels={"date": "", "price_per_m": "$ / million tokens (log)",
                "capability_class": ""})
    figip.update_layout(height=320, hovermode="x unified", legend_title="")
    st.plotly_chart(figip, width="stretch")
    st.caption(
        "**Sources:** a16z (\"LLMflation\"), company price lists, Benedict Evans on "
        "token pricing.  \n**Notes:** blended list price (3:1 input:output) for a "
        "fixed capability level. GPT-3-class fell from \\$60 to about \\$0.06 "
        "in three years (about 1000x); GPT-4-class about 100x since 2023 and "
        "around \\$0.30-0.50 by 2026, the decline slowing toward compute cost. "
        "Falling price per token has not meant falling revenue: usage outgrows "
        "price, so total spend and lab run-rates keep rising (Anthropic and "
        f"OpenAI about \\${LAB_RR['Anthropic'] + LAB_RR['OpenAI']:.0f}B "
        f"combined). Data as of {DATA_UPDATED}.")

    st.markdown("#### OpenAI vs Anthropic: annualized revenue over time (\\$B)")
    lh = lab_hist.copy()
    lh["date"] = pd.to_datetime(lh["date"])
    figlh = px.line(
        lh, x="date", y="run_rate_b", color="company", markers=True,
        color_discrete_map={"Anthropic": "#D2691E", "OpenAI": "#10A37F"},
        hover_data={"confidence": True, "source_type": True},
        labels={"date": "", "run_rate_b": "Annualized revenue ($B)",
                "company": "", "confidence": "Confidence",
                "source_type": "Source"})
    figlh.update_layout(height=360, legend_title="", hovermode="x unified")
    st.plotly_chart(figlh, width="stretch")
    _lh_last = lh.sort_values("date").groupby("company").last()
    st.caption(
        "**Sources:** Epoch AI, AI companies revenue reports (company "
        "disclosures, Anthropic S-1, press reports).  \n**Notes:** annualized "
        "run-rates as reported, so the definitions vary. Anthropic reached "
        f"\\${_lh_last.loc['Anthropic', 'run_rate_b']:.0f}B "
        f"({_lh_last.loc['Anthropic', 'date']:%b-%y}) and OpenAI "
        f"\\${_lh_last.loc['OpenAI', 'run_rate_b']:.0f}B "
        f"({_lh_last.loc['OpenAI', 'date']:%b-%y}); Anthropic passed OpenAI "
        "around April 2026. Anthropic reports gross of cloud-reseller spend, "
        "OpenAI closer to net, which flatters the comparison.")

    st.markdown("#### Anthropic unit economics: costs by function vs revenue "
                "(\\$B)")
    ue = ant_ue.copy()
    ue_cols = [("inference_m", "Inference (cost of revenue)", BLUE),
               ("training_research_m", "Training and research (R&D)", PURPLE),
               ("distribution_m", "Distribution (sales and marketing)", YELLOW),
               ("other_m", "Other (G&A and settlement)", GREY)]
    figue = go.Figure()
    for col, name, color in ue_cols:
        figue.add_trace(go.Bar(
            x=ue["period"], y=ue[col] / 1000, name=name, marker_color=color,
            customdata=ue[col] / ue["revenue_m"] * 100,
            hovertemplate="%{y:$,.1f}B (%{customdata:.0f}% of revenue)"))
    _ann = ue["period"].str.startswith("FY")
    for mask, show in ((_ann, True), (~_ann, False)):
        figue.add_trace(go.Scatter(
            x=ue.loc[mask, "period"], y=ue.loc[mask, "revenue_m"] / 1000,
            name="Revenue", legendgroup="rev", showlegend=show,
            mode="lines+markers+text", line=dict(color="#202124", width=3),
            marker=dict(size=9), text=ue.loc[mask, "revenue_m"] / 1000,
            texttemplate="$%{text:.1f}B", textposition="top center",
            hovertemplate="%{y:$,.1f}B"))
    figue.add_vline(x=2.5, line_dash="dot", line_color=GREY)
    figue.update_layout(barmode="stack", height=420, legend_title="",
                        yaxis_title="$B", hovermode="x unified",
                        legend=dict(traceorder="reversed"))
    st.plotly_chart(figue, width="stretch")
    st.caption(
        "**Sources:** Anthropic final prospectus (424B4, Nov-2026), "
        "supplemental operating expense information.  \n**Notes:** full years "
        "left of the line, nine months to September right of it. Inference is "
        "cost of revenue, substantially all compute serving customers. Training "
        "and research is R&D, mostly compute for model development, research "
        "and internal use plus staff. Distribution is sales and marketing, "
        "including channel-partner fees and free-tier compute. Other includes a "
        f"\\${UE.loc['FY2025', 'bartz_settlement_m'] / 1000:.1f}B copyright "
        "settlement in 2025. Costs include stock-based compensation. Inference "
        f"cost per dollar of revenue fell from \\${UE.loc['FY2024', 'inference_m'] / UE.loc['FY2024', 'revenue_m']:.2f} "
        f"(2024) to \\${UE.loc[UE_LAST, 'inference_m'] / UE.loc[UE_LAST, 'revenue_m']:.2f} "
        f"({UE_LAST}).")

    st.markdown("#### Y Combinator: AI share of startup batches (%)")
    figyc = go.Figure()
    figyc.add_trace(go.Bar(x=yc_share["year"], y=yc_share["ai_share_pct"],
                           name="AI startups", marker_color=RED))
    figyc.add_trace(go.Bar(x=yc_share["year"],
                           y=100 - yc_share["ai_share_pct"],
                           name="Other startups", marker_color="#dadce0"))
    figyc.update_layout(barmode="stack", height=320, legend_title="",
                        yaxis_title="% of batch",
                        yaxis_range=[0, 100])
    st.plotly_chart(figyc, width="stretch")
    st.caption(
        "**Sources:** YC directory analyses and press reports (2015-2022 "
        "approximate).  \n**Notes:** AI share of YC batches ran 5-15% (2015-2022), "
        "then 44% (2023), about 70% (2024) and about 80% (2025); startup "
        f"formation has concentrated almost entirely on AI. Data as of {DATA_UPDATED}.")

    st.caption(
        "**Notes:** revenue is concentrating in Anthropic and OpenAI while "
        "benchmark scores converge in the mid-90s; lab revenue and multi-year "
        "compute commitments are the demand that underwrites the capex stack.")

    st.markdown("#### Notable compute-commitment signals")
    deals = pd.DataFrame([
        {"Lab": "OpenAI", "Counterparty": "CoreWeave",
         "Signal": "$11.2B backlog deal (multi-year GPU capacity)"},
        {"Lab": "Meta AI", "Counterparty": "Nebius",
         "Signal": "$27B compute deal (2027 capacity secured)"},
        {"Lab": "Anthropic", "Counterparty": "Google / Amazon",
         "Signal": "Anchor tenant on TPU & Trainium capacity"},
        {"Lab": "xAI", "Counterparty": "Self-build (Colossus)",
         "Signal": "100k+ GPU clusters; vertical power build-out"},
    ])
    st.dataframe(deals, width="stretch", hide_index=True)

# --------------------------------------------------------------------------- #
# 10 · System Integrators
# --------------------------------------------------------------------------- #
with tab_si:
    st.markdown("### 10 · System Integrators")
    st.markdown(
        "- **IT service firms give a real-world read on AI adoption**, because "
        "putting AI to work inside a company takes a lot of hands-on effort. "
        "Companies often pay firms such as Accenture, TCS, Infosys and "
        "Capgemini before they spend heavily on models.\n"
        "- **Accenture booked about \\$11B of generative AI work in under three "
        "years**, growing from \\$0.3B in fiscal 2023 to \\$5.9B in fiscal 2025 "
        "and \\$2.2B in the first quarter of fiscal 2026. It then stopped "
        "reporting the number because AI had become part of most projects.\n"
        "- **Most of Accenture's AI work replaces older work**, which is why Accenture's "
        "total revenue still grew only about 5% a year.\n"
        "- **AI is also shrinking the labor-heavy work IT firms bill by the "
        "hour**, and investors started pricing this in during mid-2026. Accenture "
        "fell about 18% on a guidance cut (consulting revenue +1%, bookings "
        "-2%), IBM fell about 25% as AI hardware took budget from software and "
        "services, and TCS and Infosys sold off.\n"
        "- **The most standardized IT work is hit first**, because it is the easiest "
        "for AI to automate. TCS revenue fell 0.5% in dollars (2.4% in constant "
        "currency) in its year to March 2026, while Accenture, which does more "
        "complex transformation projects, grew 6% in dollars (5% in local "
        "currency) in its year to August 2026. Accenture guides 3 to 6% for "
        "fiscal 2027 after 4% growth in the first quarter.\n"
        "- **The AI labs are starting to compete with IT service firms**, because "
        "they want "
        "to own the customer relationship. In May 2026 Anthropic launched an AI "
        "services company with Blackstone, Hellman & Friedman and Goldman "
        "Sachs (about \\$1.5B committed, per the WSJ), in which Anthropic "
        "engineers deploy Claude at mid-sized firms that the large integrators "
        "serve less. OpenAI sends its own engineers to work inside client "
        "companies alongside McKinsey, BCG, Accenture and Capgemini. The labs "
        "still call the integrators partners, but they now bid for the same "
        "projects.")

    st.markdown("---")
    st.markdown("#### Revenue by key player (\\$B)")
    sicolors = {"Accenture": "#A100FF", "TCS": BLUE, "Infosys": GREEN,
                "Capgemini": YELLOW}
    figsi2 = px.bar(
        si, x="year", y="revenue_b", color="company", barmode="group",
        color_discrete_map=sicolors,
        labels={"year": "Fiscal year", "revenue_b": "Revenue ($B)",
                "company": ""})
    figsi2.update_layout(height=380, hovermode="x unified", legend_title="")
    st.plotly_chart(figsi2, width="stretch")
    st.caption(
        "**Sources:** company results (Capgemini EUR-to-USD approximate).  \n**Notes:** "
        "fiscal years differ (Accenture ends August, TCS and Infosys March, "
        "Capgemini calendar), so 2026 has no Capgemini bar until it reports in "
        "early 2027. Deloitte and IBM Consulting are comparable but private or "
        "embedded in a larger group.")

    st.markdown("#### Accenture GenAI new bookings since 2023 (\\$B)")
    gb = genai_bookings
    figgb = go.Figure()
    figgb.add_trace(go.Bar(x=gb["period"], y=gb["bookings_b"],
                           name="New bookings per period",
                           marker_color="#A100FF", text=gb["bookings_b"],
                           texttemplate="$%{text:.1f}B",
                           textposition="outside"))
    figgb.update_layout(height=340, showlegend=False, yaxis_title="$B",
                        yaxis_range=[0, gb["bookings_b"].max() * 1.2])
    st.plotly_chart(figgb, width="stretch")
    st.caption(
        "**Sources:** Accenture 8-K filings.  \n**Notes:** GenAI new bookings ran \\$0.3B "
        "(FY2023), \\$3.0B (FY2024), \\$5.9B (FY2025) and a final \\$2.2B in Q1 "
        "FY2026 (about \\$11B cumulative); Accenture said Q1 FY2026 was the last "
        "quarter it would report the metric separately as advanced AI became "
        f"embedded across its work. Data as of {DATA_UPDATED}.")

# --------------------------------------------------------------------------- #
# 11 · Telecoms (context)
# --------------------------------------------------------------------------- #
with tab_telco:
    st.markdown("### 11 · Telecoms")
    st.markdown(
        "- **Telecom carriers deliver AI to users but earn little from it**, because "
        "connectivity is sold in flat-rate plans that do not rise with the "
        "traffic carried.\n"
        "- **A decade of fast traffic growth has not paid off for telecom "
        "shareholders**. "
        "Mobile traffic grew about 30 times since 2015 while sector capex "
        "stayed near \\$300B, yet returns ran about "
        f"{TSR_CAGR['Verizon']:.0f}% a year at Verizon and "
        f"{TSR_CAGR['AT&T']:.0f}% at AT&T against about "
        f"{TSR_CAGR['MSCI World (URTH)']:.0f}% for the MSCI World. BT "
        f"shareholders lost {-TSR_TOT['BT Group']:.0f}%, and only Deutsche "
        f"Telekom ({TSR_CAGR['Deutsche Telekom']:.0f}% a year) kept pace with "
        "the market.\n"
        "- **Telecom network investment has earned about its cost of capital at "
        "best**, "
        "because price competition kept revenue flat while networks needed "
        "constant upgrades. ROCE for major developed-market carriers averaged "
        "4 to 9% over 2020-25, against a 6 to 8% cost of capital.\n"
        "- **Carrier capex has flattened** because there is no 6G build on the "
        "horizon. Global telecom capex was about "
        f"\\${TEL_CAPEX[TEL_REP_YR]:.0f}B in {TEL_REP_YR}, a second year below "
        "\\$300B, and US carriers guide to about \\$50B for 2026 (AT&T "
        "\\$23-24B, Verizon \\$16-16.5B, T-Mobile \\$10B). That supports their "
        "cash flow and dividends but limits growth for their equipment "
        "suppliers.\n"
        "- **Most AI traffic moves inside and between data centers over fiber "
        "backbones**, so optical and data-center link vendors capture the growth "
        "and carriers' access networks see little of it. On mobile networks AI "
        "is still small but growing fast. Generative AI rose from 0.06% to "
        "0.31% of mobile traffic in 18 months (Ericsson, November 2026), and "
        "more of it is uplink, which carriers must add capacity for without "
        "earning more from flat-rate plans.\n"
        "- **Telecoms are a warning for AI infrastructure**, because heavy "
        "investment and strong usage growth did not produce good returns once "
        "the services built on top captured the value.")

    st.markdown("---")
    tt1, tt2 = st.columns(2)
    with tt1:
        st.markdown("#### Global data traffic: mobile vs fixed (EB per month)")
        figmt = go.Figure()
        mt = mobile_traffic.copy()
        ft = fixed_traffic.copy()
        figmt.add_trace(go.Bar(
            x=ft["year"], y=ft["traffic_eb_month"], name="Fixed",
            marker_color=GREEN,
            marker_pattern_shape=["/" if s == "forecast" else ""
                                  for s in ft["source_type"]]))
        figmt.add_trace(go.Bar(
            x=mt["year"], y=mt["traffic_eb_month"], name="Mobile",
            marker_color=BLUE,
            marker_pattern_shape=["/" if s == "forecast" else ""
                                  for s in mt["source_type"]]))
        figmt.update_layout(height=340, barmode="group", legend_title="",
                            yaxis_title="EB per month",
                            hovermode="x unified")
        st.plotly_chart(figmt, width="stretch")
        st.caption(
            "**Sources:** Ericsson Mobility Reports (mobile); Cisco VNI, ITU / "
            "TeleGeography (fixed, estimated).  \n**Notes:** mobile traffic rose from "
            "about 4.4 EB/month (2015) to 146 EB at end-2025 (excluding fixed "
            "wireless access), with about 162 in 2026 on Ericsson's path; fixed "
            "carries roughly 3x "
            "mobile. Hatched bars are forecasts; AI load lands mainly on the "
            "fixed and data-center side.")
    with tt2:
        st.markdown("#### Total shareholder return, indexed (2015 = 100)")
        ts = telco_tsr.copy()
        base = ts[ts["year"] == 2015].set_index("company")["adj"]
        ts["indexed"] = ts.apply(
            lambda r: r["adj"] / base[r["company"]] * 100, axis=1)
        figts2 = px.line(ts, x="year", y="indexed", color="company",
                         markers=True,
                         color_discrete_map={"AT&T": BLUE, "Verizon": RED,
                                             "Deutsche Telekom": "#E20074",
                                             "BT Group": "#5514B4",
                                             "MSCI World (URTH)": GREY},
                         labels={"year": "Year", "indexed": "Index (2015 = 100)",
                                 "company": ""})
        figts2.add_hline(y=100, line_dash="dash", line_color=GREY)
        figts2.update_layout(height=340, hovermode="x unified",
                             legend_title="")
        st.plotly_chart(figts2, width="stretch")
        st.caption(
            "**Sources:** Yahoo Finance adjusted closes (dividends reinvested, "
            "indexed to 100 on the first trading day of 2015).  \n**Notes:** "
            f"to {TSR_ASOF:%d %b %Y}: "
            + ", ".join(f"{TSR_TOT[c]:+.0f}% {c} ({TSR_CAGR[c]:.0f}%/yr)"
                        for c in ("Verizon", "AT&T", "Deutsche Telekom",
                                  "BT Group"))
            + f", versus {TSR_TOT['MSCI World (URTH)']:+.0f}% "
            f"({TSR_CAGR['MSCI World (URTH)']:.0f}%/yr) for the MSCI World ETF. "
            "Yearly points are the first trading day; the last is the latest "
            "close. Price-only comparisons understate telco returns given 4-7% "
            "dividend yields.")

    st.markdown("#### Return on capital employed vs cost of capital")
    figroce = go.Figure()
    figroce.add_hrect(y0=6, y1=8, fillcolor="rgba(154,160,166,0.25)",
                      line_width=0,
                      annotation_text="WACC band 6-8% (Damodaran, "
                                      "developed-market telecom)",
                      annotation_position="top right")
    figroce.add_trace(go.Bar(
        x=telco_roce["company"], y=telco_roce["roce_pct"],
        marker_color=[BLUE, RED, "#E20074", "#E60000", "#0066FF", "#5514B4"],
        text=telco_roce["roce_pct"],
        customdata=telco_roce["years"],
        hovertemplate="%{x}: %{y:.1f}% (avg %{customdata})<extra></extra>"))
    figroce.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
    figroce.update_layout(height=360, yaxis_title="Average ROCE (%)",
                          showlegend=False,
                          yaxis_range=[0, 11])
    st.plotly_chart(figroce, width="stretch")
    st.caption(
        "**Sources:** 10-K and 20-F filings (SEC EDGAR XBRL); Deutsche Telekom and "
        "BT approximated from annual reports (neither files with the SEC "
        "today).  \n**Notes:** ROCE is operating income over capital employed, "
        "averaged over the years shown, so it can differ from the latest-year "
        "figure on the Overview (AT&T averages 4% because of 2022 impairments, "
        "against about 7% in 2025). Only Verizon and BT reach the top of "
        "the 6-8% band; the sector earned roughly its cost of capital across "
        "the 5G buildout. One-offs distort single years but averages wash most "
        "out.")
    st.caption(
        "**BT earned an 8% return on its assets while shareholders lost half "
        "their money.** ROCE measures the whole asset base, while shareholder "
        "return goes to the thin equity slice behind it. BT carries roughly "
        "£15-20B of net debt and a large pension deficit, so little of the asset "
        "return reaches equity after interest and pension top-ups, and the "
        "shares de-rated as revenue stalled and Openreach capex rose. Data as "
        f"of {DATA_UPDATED}.")

    hyp_year = capex.groupby("fiscal_year")["capex_usd_b"].sum()

    k1, k2, k3 = st.columns(3)
    k1.metric(f"Global telecom capex {TEL_REP_YR}",
              f"~${TEL_CAPEX[TEL_REP_YR]:.0f}B", "second year below $300B",
              delta_color="off")
    k2.metric("Big-6 hyperscaler capex 2025", f"${hyp_year.loc[2025]:.0f}B",
              "overtook telecom")
    k3.metric("Big-6 FY2026E", f"${CAPEX_FC:.0f}B",
              f"~{CAPEX_FC / TEL_CAPEX[FC_YEAR]:.1f}x global telecom")

    st.markdown("#### Capex: hyperscalers vs telecoms (\\$B)")
    tc = telco_capex.copy()
    tc_hist = tc[tc["source_type"] != "forecast"]
    tc_fc = tc[tc["year"] >= int(tc_hist["year"].max())]
    hyp_hist_y = [y for y in range(2020, 2026) if y in hyp_year.index]
    figt = go.Figure()
    figt.add_trace(go.Scatter(
        x=tc_hist["year"], y=tc_hist["telecom_capex_b"],
        name="Global telecom capex", mode="lines+markers",
        line=dict(color=GREY, width=3)))
    figt.add_trace(go.Scatter(
        x=tc_fc["year"], y=tc_fc["telecom_capex_b"],
        name="Global telecom capex (forecast)", mode="lines+markers",
        line=dict(color=GREY, width=3, dash="dot")))
    figt.add_trace(go.Scatter(
        x=hyp_hist_y, y=[float(hyp_year.loc[y]) for y in hyp_hist_y],
        name="Big-6 hyperscaler capex", mode="lines+markers",
        line=dict(color=BLUE, width=3)))
    figt.add_trace(go.Scatter(
        x=[2025, FC_YEAR], y=[float(hyp_year.loc[2025]), CAPEX_FC],
        name="Big-6 hyperscaler capex (2026E)", mode="lines+markers",
        line=dict(color=BLUE, width=3, dash="dot")))
    figt.update_layout(height=380, hovermode="x unified", legend_title="",
                       yaxis_title="Capex ($B)", xaxis_title="Year")
    st.plotly_chart(figt, width="stretch")
    st.caption(
        "**Sources:** MTN Consulting (telecom, 2025 actual); Dell'Oro (2026 "
        "outlook, about -2%); company filings (hyperscaler).  \n"
        "**Notes:** telecom is global industry capex; hyperscaler is the Big-6 "
        "on the same 2026 basis as the Hyperscalers tab. Dotted segments are "
        "forecasts. The lines crossed in 2025, and by 2026 hyperscaler capex is "
        f"about {CAPEX_FC / TEL_CAPEX[FC_YEAR]:.1f} times global telecom capex.")

    st.markdown("#### US carriers: capex and revenue, with 2026 guidance (\\$B)")
    tc1, tc2 = st.columns(2)
    uscolors = {"AT&T": BLUE, "Verizon": RED, "T-Mobile US": "#E20074"}
    with tc1:
        figuc = px.bar(telco_us, x="year", y="capex_b", color="company",
                       barmode="group", color_discrete_map=uscolors,
                       labels={"year": "Year", "capex_b": "Capex ($B)",
                               "company": ""})
        figuc.update_layout(height=330, hovermode="x unified", legend_title="",
                            title="Capex")
        st.plotly_chart(figuc, width="stretch")
    with tc2:
        figur = px.bar(telco_us, x="year", y="revenue_b", color="company",
                       barmode="group", color_discrete_map=uscolors,
                       labels={"year": "Year", "revenue_b": "Revenue ($B)",
                               "company": ""})
        figur.update_layout(height=330, hovermode="x unified", legend_title="",
                            title="Revenue")
        st.plotly_chart(figur, width="stretch")
    st.caption(
        "**Sources:** 10-K filings through 2025 (EDGAR XBRL); 2026 company "
        "guidance.  \n**Notes:** "
        "2026 guidance AT&T \\$23-24B (fiber), Verizon \\$16-16.5B (cut), "
        "T-Mobile about \\$10B. AT&T revenue includes WarnerMedia until the "
        "April 2022 spin-off; Verizon's 2022 capex peak is C-Band, T-Mobile's "
        "2021-22 peak is Sprint integration. Steady-state capex near \\$50B "
        f"with no 6G spike. Data as of {DATA_UPDATED}.")

# --------------------------------------------------------------------------- #
# 12 · Customer — adoption, usage depth, spend and security
# --------------------------------------------------------------------------- #
with tab_customer:
    st.markdown("### 12 · Customer")
    _c0, _c1 = int(CLOUD.index.min()), int(CLOUD.index.max())
    _a0, _a1 = int(AI_USE.index.min()), int(AI_USE.index.max())
    _match = int((CLOUD - AI_USE[_a1]).abs().idxmin())   # cloud year at AI's level
    _ap = apps.set_index("year")
    st.markdown(
        "- **Companies take more than a decade to fully adopt a new technology**, "
        "because it means changing systems, skills and processes. Paid cloud "
        f"use among EU firms rose from {CLOUD[_c0]:.0f}% in {_c0} to "
        f"{CLOUD[_c1]:.0f}% in {_c1}, and only {CLOUD_SOPH[_c1]:.0f}% use more "
        "advanced services such as cloud databases, security or development "
        "platforms.\n"
        "- **AI adoption is at an early point on the same curve as cloud**. In "
        f"{_a1}, {AI_USE[_a1]:.0f}% of EU firms used at least one AI "
        f"technology, up from {AI_USE[_a0]:.0f}% in {_a0}, which is about where "
        f"cloud stood in {_match}. In the US, 17 to 20% of firms reported using "
        "AI in the Census Bureau's survey (December 2025 to May 2026).\n"
        "- **Many people use AI, but few use it deeply**. About "
        f"{CHATGPT_LAST['wau_m'] / 1000:.1f}B people reportedly use ChatGPT "
        "each week, yet only about 5% paid at the last count (50M of 900M in "
        "February 2026), and while 55% of US adults have tried generative AI, "
        "only about 12% use it every workday.\n"
        "- **Companies that do adopt AI are spending heavily**, and most of the "
        "money goes to a few labs. Enterprise AI spend reached "
        f"\\${ent_spend['spend_b'].sum():.0f}B in the year to September 2026, "
        "5.4 times 2025, according to Menlo Ventures. Applications took "
        f"\\${ent_spend['spend_b'].iloc[1:].sum():.0f}B, led by coding "
        f"(\\${ent_spend.set_index('category').loc['Coding', 'spend_b']:.0f}B), "
        "and Anthropic, OpenAI and Google captured 69% of all spend.\n"
        "- **AI makes it easy to build apps but has not made people download more "
        "of them**. New App Store apps rose "
        f"{(_ap.loc[2025, 'new_apps_k'] / _ap.loc[2024, 'new_apps_k'] - 1) * 100:.0f}% "
        f"to {_ap.loc[2025, 'new_apps_k']:.0f}K in 2025, the first meaningful "
        "rise since 2016, and releases were up 80% in early 2026, mainly "
        "because AI coding tools cut the effort, according to Appfigures. "
        "Downloads across both stores fell for a fifth year, to "
        f"{_ap.loc[2025, 'downloads_b']:.0f}B, "
        f"{(1 - _ap.loc[2025, 'downloads_b'] / _ap.loc[2020, 'downloads_b']) * 100:.0f}% "
        "below the 2020 peak.\n"
        f"- **AI is raising companies' security costs**. In {CVE_LAST}, "
        f"{CVE[CVE_LAST]:,.0f} software vulnerabilities (CVEs, the public "
        f"catalog of known flaws) were published, "
        f"{CVE[CVE_LAST] / CVE[CVE_LAST - 1]:.1f} times the "
        f"{CVE[CVE_LAST - 1]:,.0f} of {CVE_LAST - 1}, partly because AI tools "
        "find flaws faster than vendors can fix them. AI-written code also "
        "failed security tests in 45% of tasks in Veracode's 2025 benchmark.\n"
        "- **AI is also bringing forward a costly encryption upgrade**. On 2 "
        "December 2026 the NSA told operators of national-security systems to "
        "move to post-quantum cryptography immediately, after US AI companies "
        "reported findings that affect some encryption in use. Officials see "
        "no immediate, widespread threat, but eight of the largest AI and "
        "cloud providers urged all organizations to adopt NIST's post-quantum "
        "standards, which means replacing encryption across most company "
        "systems.")

    st.markdown("---")
    st.markdown("#### How long adoption takes: cloud vs AI "
                "(% of EU enterprises)")
    _ad = adoption.dropna(subset=["share_pct"])
    figad = px.line(
        _ad, x="year", y="share_pct", color="series", markers=True,
        color_discrete_map={"Cloud: any paid service": BLUE,
                            "Cloud: sophisticated services": "#0B57D0",
                            "AI: any AI technology": RED},
        labels={"year": "", "share_pct": "% of enterprises", "series": ""})
    figad.update_traces(selector=dict(name="Cloud: sophisticated services"),
                        line_dash="dot")
    figad.add_hline(y=50, line_dash="dash", line_color=GREY,
                    annotation_text="half of firms")
    figad.update_layout(height=380, legend_title="", yaxis_range=[0, 100],
                        hovermode="x unified")
    st.plotly_chart(figad, width="stretch")
    st.caption(
        "**Sources:** Eurostat, ICT usage in enterprises (isoc_cicce_use, "
        "isoc_eb_ai), EU27, firms with 10+ employees.  \n**Notes:** "
        "sophisticated cloud means security, databases or development "
        "platforms, measured since 2021. Large firms (250+ staff) adopt faster: "
        "85% use paid cloud. The survey runs every one or two years, and its "
        "AI technologies include text and image generation, speech and machine "
        "learning.")

    st.markdown("#### ChatGPT weekly active users (millions)")
    figw = px.area(chatgpt, x="date", y="wau_m",
                   labels={"date": "", "wau_m": "Weekly active users (M)"})
    figw.update_traces(line_color="#10A37F",
                       fillcolor="rgba(16,163,127,0.2)")
    figw.update_layout(height=280)
    st.plotly_chart(figw, width="stretch")
    st.caption(
        "**Sources:** OpenAI disclosures (May-2026 figure a third-party estimate, "
        "flagged in data).  \n**Notes:** weekly active users went from 100M (Aug-23) "
        "to 900M (Feb-26, the last formal disclosure). About 1B by July 2026 "
        "rests on internal figures reported by The Information, and 1.2B in "
        "November on an OpenAI executive's remarks reported in the press; both "
        "are flagged as estimates.")

    ud1, ud2 = st.columns(2)
    with ud1:
        st.markdown("#### Depth of use: broad but shallow (% of US adults)")
        figud = px.bar(usage_depth, x="share_pct", y="measure",
                       orientation="h", text="share_pct",
                       labels={"share_pct": "% of US adults (18-64)",
                               "measure": ""})
        figud.update_traces(marker_color=BLUE,
                            texttemplate="%{text:.0f}%",
                            textposition="outside")
        figud.update_layout(height=300,
                            xaxis_range=[0, 60],
                            yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(figud, width="stretch")
        st.caption(
            "**Sources:** Bick, Blandin and Deming, Real-Time Population Survey "
            "(NBER / St. Louis Fed / Fed FEDS note).  \n**Notes:** about 55% of US "
            "working-age adults have used generative AI (2025 wave, up from 40% "
            "in late 2024), but daily use stays low (about 12% every workday); "
            "the two past-week measures are late-2024 readings, flagged in "
            "data.")
    with ud2:
        st.markdown("#### Enterprise AI spend, year to Sep-2026 (\\$B)")
        figes = px.bar(ent_spend.sort_values("spend_b"), x="spend_b",
                       y="category", orientation="h", text="spend_b",
                       labels={"spend_b": "Annual spend ($B)", "category": ""})
        figes.update_traces(marker_color=GREEN,
                            texttemplate="$%{text:.1f}B",
                            textposition="outside")
        figes.update_layout(height=300,
                            xaxis_range=[0, ent_spend["spend_b"].max() * 1.25])
        st.plotly_chart(figes, width="stretch")
        st.caption(
            "**Sources:** Menlo Ventures, 2026: The State of Enterprise AI "
            "(Nov-2026; survey of about 400 US enterprises plus market "
            "analysis).  \n**Notes:** deployment spend of \\$177B, up 5.4 times "
            "from \\$33B in 2025 on the same basis (the 2025 report's \\$37B used "
            "a different method). Other applications is the applications total "
            "less coding and assistants. Menlo is an investor in Anthropic.")

    st.markdown("#### Everybody builds, fewer download: new apps vs app "
                "downloads (index, 2020 = 100)")
    figapp = go.Figure()
    for col, name, color, unit in (
            ("new_apps_k", "New apps released (App Store)", BLUE, "K apps"),
            ("downloads_b", "App downloads (App Store + Google Play)", RED,
             "B downloads")):
        s = apps.loc[apps["year"] >= 2020, ["year", col]].dropna()
        figapp.add_trace(go.Scatter(
            x=s["year"], y=s[col] / s.loc[s["year"] == 2020, col].iloc[0] * 100,
            name=name, mode="lines+markers", connectgaps=True,
            line=dict(color=color, width=3), customdata=s[col],
            hovertemplate=f"%{{x}}: index %{{y:.0f}} (%{{customdata:,.1f}} "
                          f"{unit})<extra></extra>"))
    figapp.add_hline(y=100, line_dash="dash", line_color=GREY)
    figapp.update_layout(height=360, legend_title="", hovermode="x unified",
                         yaxis_title="Index (2020 = 100)")
    figapp.update_xaxes(dtick=1)
    st.plotly_chart(figapp, width="stretch")
    st.caption(
        "**Sources:** Appfigures (new App Store apps, Dec-2025; downloads, Jan-2026 "
        "annual report via TechCrunch); Q1 2026 growth via TechCrunch.  \n"
        "**Notes:** both series are Appfigures estimates, but new apps cover the "
        "App Store only and downloads both stores, so the chart compares trends "
        "as an index. Appfigures did not publish 2021 values, so that year is "
        "bridged; 2023 downloads are derived from its reported 3.3% "
        "decline to 2024. Early 2026 widens the gap: new App Store releases "
        "rose 80% year on year in the first quarter. Sensor Tower counts "
        "downloads differently and shows them roughly flat.")

    st.markdown("#### Software vulnerabilities published per year (CVEs)")
    figcve = go.Figure()
    _cr = cves[cves["source_type"] == "reported"]
    _cy_ = cves[cves["source_type"] == "ytd"]
    figcve.add_trace(go.Bar(x=_cr["year"], y=_cr["cves"], name="Full year",
                            marker_color=RED, text=_cr["cves"],
                            texttemplate="%{text:,.0f}",
                            textposition="outside"))
    figcve.add_trace(go.Bar(x=_cy_["year"], y=_cy_["cves"],
                            name="Year to date", marker_color=RED,
                            marker_pattern_shape="/", text=_cy_["cves"],
                            texttemplate="%{text:,.0f}",
                            textposition="outside"))
    figcve.update_layout(height=360, legend_title="", yaxis_title="CVEs",
                         yaxis_range=[0, cves["cves"].max() * 1.15])
    figcve.update_xaxes(dtick=1)
    st.plotly_chart(figcve, width="stretch")
    st.caption(
        "**Sources:** NIST National Vulnerability Database (CVEs by publication "
        "date, rejected records excluded); Veracode GenAI Code Security Reports "
        "(2025, 2026).  \n**Notes:** the count measures disclosure, so it "
        "rises both because AI-written code adds flaws and because AI tools "
        "find old ones faster (Google, Microsoft and Oracle credit AI for "
        "record 2026 tallies). Either way, customers face a larger patching "
        "load. Exploited vulnerabilities have not risen in step. Veracode's "
        "2026 security pass rate for AI-generated code was 56%, unchanged on "
        "2025.")

    st.markdown("#### Post-quantum migration: AI pulls the next security bill "
                "forward")
    st.dataframe(pd.DataFrame([
        {"Date": "Jun 2026", "Step": "Executive Order 14412, Securing the "
         "Nation Against Advanced Cryptographic Attacks", "Who": "Federal "
         "agencies", "What it requires": "Name a migration lead; set the path "
         "to quantum-resistant encryption"},
        {"Date": "2 Dec 2026", "Step": "NSA advisory and joint NSA, CISA and "
         "ONCD statement", "Who": "National Security Systems and their "
         "contractors", "What it requires": "Immediately accelerate the move "
         "to post-quantum cryptography, after AI companies disclosed findings "
         "that affect some encryption in use"},
        {"Date": "2 Dec 2026", "Step": "Joint statement by Amazon, Anthropic, "
         "Apple, Cloudflare, Google, Microsoft, OpenAI and Oracle", "Who":
         "All organizations", "What it requires": "Adopt NIST's post-quantum "
         "standards"},
        {"Date": "Dec 2026", "Step": "Procurement rule (FAR) proposal due",
         "Who": "Federal contractors", "What it requires": "Post-quantum "
         "requirements in government contracts"},
        {"Date": "2027", "Step": "CNSA 2.0 applies to new acquisitions",
         "Who": "National Security Systems", "What it requires": "New "
         "equipment must use the NSA's quantum-resistant algorithm suite"},
        {"Date": "31 Dec 2030", "Step": "Key-establishment deadline",
         "Who": "Federal high-value and high-impact systems",
         "What it requires": "Quantum-resistant key exchange"},
        {"Date": "31 Dec 2031", "Step": "Signature deadline", "Who": "Federal "
         "high-value and high-impact systems", "What it requires":
         "Quantum-resistant digital signatures"},
    ]), width="stretch", hide_index=True)
    st.caption(
        "**Sources:** NSA, CISA and ONCD joint statement (2 Dec 2026); NSA "
        "advisory via Breaking Defense; Executive Order 14412 (Jun 2026) via "
        "The Hacker News and Palo Alto Networks.  \n**Notes:** the government "
        "says the disclosed AI findings (it uses the term super intelligence) "
        "do not present an immediate and widespread threat, and did not say "
        "what was found or that RSA or elliptic-curve encryption is broken. "
        "The risk it cites is adversaries harvesting encrypted data now to "
        "decrypt later, as AI and quantum computing advance. Breaking Defense "
        "reads the advisory as hastening the earlier 2030 timelines, though "
        "no new dates were set. For customers this is a multi-year "
        "replacement of encryption across software, devices and networks, "
        "on top of the patching load above.")
