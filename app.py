from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Remote Work Intelligence", layout="wide")

DATA_DIR = Path("output")

# Column names (these match the cleaned CSVs produced by prep.py)
PREF = ("Imagine that COVID-19 is cured or eradicated. Going forward, "
        "how much of your time would you prefer to work remotely?")
METRO = "Metro / Regional"
INDUSTRY = "Which of the following best describes your industry?"
OCCUPATION = "Which of the following best describes your current occupation?"

PREF_ORDER = [
    "I would prefer not to work remotely",
    "Less than 10% of my time",
    "10%", "20%", "30%", "40%",
    "50% - About half of my time",
    "60%", "70%", "80%", "90%",
    "100% - All of my time",
]


@st.cache_data
def load_data():
    d20 = pd.read_csv(DATA_DIR / "clean_2020.csv")
    d21 = pd.read_csv(DATA_DIR / "clean_2021.csv")

    # Reported remote working: DIFFERENT reference periods in each year
    rep20 = [c for c in d20.columns if "remote working in the last 3 months?" in c][0]
    rep21 = [c for c in d21.columns if "have you spent working remotely this year" in c][0]
    d20["reported_remote"] = d20[rep20]
    d21["reported_remote"] = d21[rep21]

    keep = ["survey_year", "Response ID", METRO, INDUSTRY, OCCUPATION, PREF, "reported_remote"]
    combined = pd.concat([d20[keep], d21[keep]], ignore_index=True)

    # Participation = reported any remote working (anything other than "Rarely or never")
    # 1 = participated, 0 = did not, blank = no answer (blanks are never counted as 0)
    combined["participated"] = (combined["reported_remote"] != "Rarely or never").astype(float)
    combined.loc[combined["reported_remote"].isna(), "participated"] = float("nan")
    return d20, d21, combined


d20, d21, data = load_data()

# ---------------- Sidebar: navigation and filters ----------------
page = st.sidebar.radio(
    "Page",
    [
        "1. Remote Work Overview",
        "2. Remote Work Preferences",
        "3. Productivity and Experience",
        "4. Remote Work Barriers",
        "5. Employer Policies and Hybrid Work",
    ],
)

st.sidebar.markdown("### Filters")
years = st.sidebar.multiselect("Survey year", [2020, 2021], default=[2020, 2021])
metro_options = sorted(data[METRO].dropna().unique())
metro_sel = st.sidebar.multiselect("Metro / Regional", metro_options, default=metro_options)
industry_options = sorted(data[INDUSTRY].dropna().unique())
industry_sel = st.sidebar.multiselect("Industry", industry_options, default=industry_options)

filtered = data[
    data["survey_year"].isin(years)
    & data[METRO].isin(metro_sel)
    & data[INDUSTRY].isin(industry_sel)
]

st.sidebar.caption(
    "2020 and 2021 are separate survey samples. Response IDs are not linked "
    "between years, so differences describe samples, not individual change."
)

if filtered.empty:
    st.warning("No respondents match the current filters.")
    st.stop()

# ---------------- Page 1 ----------------
if page.startswith("1"):
    st.title("Remote Work Overview")

    c1, c2, c3 = st.columns(3)
    c1.metric("Total respondents (filtered)", f"{len(filtered):,}")
    c2.metric("2020 sample", f"{(filtered['survey_year'] == 2020).sum():,}")
    c3.metric("2021 sample", f"{(filtered['survey_year'] == 2021).sum():,}")

    left, right = st.columns(2)

    with left:
        st.subheader("Respondents by survey year")
        by_year = filtered.groupby("survey_year").size().reset_index(name="respondents")
        by_year["survey_year"] = by_year["survey_year"].astype(str)
        fig = px.bar(by_year, x="survey_year", y="respondents", text="respondents",
                     labels={"survey_year": "Survey year"})
        st.plotly_chart(fig, width="stretch")

    with right:
        st.subheader("Remote-working participation")
        part = filtered.dropna(subset=["participated"])
        share = (part.groupby("survey_year")["participated"].mean() * 100).round(1)
        share = share.reset_index(name="pct")
        share["survey_year"] = share["survey_year"].astype(str)
        fig = px.bar(share, x="survey_year", y="pct", text="pct",
                     labels={"survey_year": "Survey year", "pct": "% reporting any remote working"})
        fig.update_yaxes(range=[0, 100])
        st.plotly_chart(fig, width="stretch")
        st.caption(
            "Participation = any answer other than 'Rarely or never'. "
            "2020: 'last 3 months'. 2021: 'this year'. These reference periods "
            "differ, so do not treat the two bars as the same measure."
        )

    st.subheader("Preferred remote-working time (post-COVID)")
    pref = filtered.dropna(subset=[PREF])
    dist = (pref.groupby("survey_year")[PREF].value_counts(normalize=True)
            .mul(100).round(1).reset_index(name="pct"))
    dist["survey_year"] = dist["survey_year"].astype(str)
    dist[PREF] = pd.Categorical(dist[PREF], categories=PREF_ORDER, ordered=True)
    dist = dist.sort_values(PREF)
    fig = px.bar(dist, x=PREF, y="pct", color="survey_year", barmode="group",
                 labels={PREF: "Preferred share of time remote", "pct": "% of respondents who answered",
                         "survey_year": "Survey year"})
    st.plotly_chart(fig, width="stretch")
    counts = pref.groupby("survey_year").size().to_dict()
    st.caption(f"Percentages use respondents who answered this question (n by year: {counts}).")

    left, right = st.columns(2)
    with left:
        st.subheader("Respondents by industry")
        ind = filtered.groupby([INDUSTRY, "survey_year"]).size().reset_index(name="respondents")
        ind["survey_year"] = ind["survey_year"].astype(str)
        order = ind.groupby(INDUSTRY)["respondents"].sum().sort_values().index.tolist()
        fig = px.bar(ind, y=INDUSTRY, x="respondents", color="survey_year",
                     orientation="h", barmode="group",
                     category_orders={INDUSTRY: order},
                     labels={INDUSTRY: "", "survey_year": "Survey year"})
        fig.update_layout(height=600)
        st.plotly_chart(fig, width="stretch")

    with right:
        st.subheader("Respondents by occupation")
        occ = filtered.groupby([OCCUPATION, "survey_year"]).size().reset_index(name="respondents")
        occ["survey_year"] = occ["survey_year"].astype(str)
        order = occ.groupby(OCCUPATION)["respondents"].sum().sort_values().index.tolist()
        fig = px.bar(occ, y=OCCUPATION, x="respondents", color="survey_year",
                     orientation="h", barmode="group",
                     category_orders={OCCUPATION: order},
                     labels={OCCUPATION: "", "survey_year": "Survey year"})
        fig.update_layout(height=600)
        st.plotly_chart(fig, width="stretch")

# ---------------- Pages 2-5: to build ----------------
elif page.startswith("2"):
    st.title("Remote Work Preferences")
    st.info("To build: reported vs preferred time, preferences by industry and Metro/Regional.")
elif page.startswith("3"):
    st.title("Productivity and Employee Experience")
    st.info("To build: self-reported productivity, organisational support, collaboration, wellbeing.")
elif page.startswith("4"):
    st.title("Remote Work Barriers")
    st.info("To build: 2020 barrier ranking, 2021 improved/worsened, colleague barriers.")
elif page.startswith("5"):
    st.title("Employer Policies and Hybrid Work")
    st.caption("2021 survey only")
    st.info("To build: policy changes, hybrid work, required attendance, policy satisfaction.")

