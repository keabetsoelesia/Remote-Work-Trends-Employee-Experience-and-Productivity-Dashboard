import pandas as pd

df_2020 = pd.read_csv("output/clean_2020.csv")
df_2021 = pd.read_csv("output/clean_2021.csv")

PREF = "Imagine that COVID-19 is cured or eradicated. Going forward, how much of your time would you prefer to work remotely?"

pref_order = [
    "I would prefer not to work remotely",
    "Less than 10% of my time",
    "10%", "20%", "30%", "40%",
    "50% - About half of my time",
    "60%", "70%", "80%", "90%",
    "100% - All of my time",
]

def pref_pct(df):
    return (df[PREF].value_counts(normalize=True) * 100).round(1).reindex(pref_order)

table = pd.DataFrame({"2020 (%)": pref_pct(df_2020), "2021 (%)": pref_pct(df_2021)})
print(table)
print("Answered (2020, 2021):", df_2020[PREF].notna().sum(), df_2021[PREF].notna().sum())

group_map = {
    "I would prefer not to work remotely": "1. Little or none",
    "Less than 10% of my time": "1. Little or none",
    "10%": "2. Under half", "20%": "2. Under half", "30%": "2. Under half", "40%": "2. Under half",
    "50% - About half of my time": "3. About half",
    "60%": "4. Majority", "70%": "4. Majority", "80%": "4. Majority",
    "90%": "4. Majority", "100% - All of my time": "4. Majority",
}
for df in (df_2020, df_2021):
    df["pref_group"] = df[PREF].map(group_map)

print(df_2020["pref_group"].isna().sum(), df_2021["pref_group"].isna().sum())

def by_group(df, col):
    d = df.dropna(subset=[PREF, col])
    pct = (pd.crosstab(d[col], d["pref_group"], normalize="index") * 100).round(1)
    pct["n"] = d[col].value_counts()
    return pct

for year, df in [(2020, df_2020), (2021, df_2021)]:
    print("\n", year, "- by Metro / Regional")
    print(by_group(df, "Metro / Regional"))

INDUSTRY = "Which of the following best describes your industry?"
ORGSIZE = "How many people are currently employed by your organisation?"

for year, df in [(2020, df_2020), (2021, df_2021)]:
    print("\n", year, "- by organisation size")
    print(by_group(df, ORGSIZE))

    print("\n", year, "- by industry (sorted by 'Majority' share)")
    ind = by_group(df, INDUSTRY).sort_values("4. Majority", ascending=False)
    print(ind)

def find_col(df, text):
    return [c for c in df.columns if text in c][0]

rep_2020_3m = find_col(df_2020, "remote working in the last 3 months?")
rep_2020_ly = find_col(df_2020, "remote working last year?")
rep_2021_q4 = find_col(df_2021, "last quarter of last year")
rep_2021_ty = find_col(df_2021, "have you spent working remotely this year")

def order_key(label):
    if label.startswith("Rarely"):
        return 0
    if label.startswith("Less than 10%"):
        return 5
    return int(label.split("%")[0])

def reported_pct(df, col):
    s = df[col].dropna()
    out = (s.value_counts(normalize=True) * 100).round(1)
    out = out.sort_index(key=lambda idx: idx.map(order_key))
    return out, len(s)

for label, df, col in [
    ("2020 - last 3 months", df_2020, rep_2020_3m),
    ("2020 - last year", df_2020, rep_2020_ly),
    ("2021 - last quarter of last year (Oct-Dec 2020)", df_2021, rep_2021_q4),
    ("2021 - this year", df_2021, rep_2021_ty),
]:
    table, n = reported_pct(df, col)
    print("\n", label, "| answered:", n)
    print(table)

    PROD = find_col(df_2020, "This question is about your productivity")

def prod_group(label):
    if not isinstance(label, str):
        return None
    if "more productive" in label:
        return "More productive"
    if "less productive" in label:
        return "Less productive"
    return "About the same"

for df in (df_2020, df_2021):
    df["prod_group"] = df[PROD].map(prod_group)

prod_table = pd.DataFrame({
    "2020 (%)": (df_2020["prod_group"].value_counts(normalize=True) * 100).round(1),
    "2021 (%)": (df_2021["prod_group"].value_counts(normalize=True) * 100).round(1),
})
print(prod_table)

def agree_summary(df, col):
    s = df[col].dropna()
    agree = s.isin(["Strongly agree", "Somewhat agree"]).mean() * 100
    disagree = s.isin(["Strongly disagree", "Somewhat disagree"]).mean() * 100
    return round(agree, 1), round(disagree, 1), len(s)

statements = [
    ("Organisation encouraged remote work", "My organisation encouraged people to work remotely"),
    ("Organisation well prepared", "My organisation was well prepared for me to work remotely"),
    ("Easy to get permission", "It was easy to get permission to work remotely"),
    ("Common in my organisation", "It was common for people in my organisation to work remotely"),
    ("Could easily collaborate", "I could easily collaborate with colleagues when working remotely"),
]

rows = []
for name, text in statements:
    c20 = [c for c in df_2020.columns if "in the last 3 months, how strongly" in c and text in c][0]
    c21 = [c for c in df_2021.columns if "in the last 6 months, how strongly" in c and text in c][0]
    a20 = agree_summary(df_2020, c20)
    a21 = agree_summary(df_2021, c21)
    rows.append([name, a20[0], a20[1], a20[2], a21[0], a21[1], a21[2]])

print(pd.DataFrame(rows, columns=["Statement", "2020 agree %", "2020 disagree %", "2020 n",
                                  "2021 agree %", "2021 disagree %", "2021 n"]))

rec = [c for c in df_2020.columns if "in the last 3 months, how strongly" in c and "I would recommend remote working to others" in c][0]
print("Would recommend (2020 only):", agree_summary(df_2020, rec))

best_cols = [c for c in df_2020.columns if "Select the best aspect of remote working" in c]
worst_cols = [c for c in df_2020.columns if "Select the worst aspect of remote working" in c]

best = pd.concat([df_2020[c] for c in best_cols]).value_counts()
worst = pd.concat([df_2020[c] for c in worst_cols]).value_counts()

aspects = pd.DataFrame({"best": best, "worst": worst}).fillna(0).astype(int)
aspects["net"] = aspects["best"] - aspects["worst"]
print(aspects.sort_values("net", ascending=False))
print("Rows:", len(aspects), "| best total:", aspects["best"].sum(), "| worst total:", aspects["worst"].sum())

wellbeing = [
    "I feel better on days when I see my colleagues in person",
    "On days when I work remotely I feel better",
    "On days when I work remotely I am more active",
    "I take more regular breaks while working remotely",
    "Working remotely reduces my chances of promotion",
]
for text in wellbeing:
    col = [c for c in df_2021.columns if text in c][0]
    print(text, "->", agree_summary(df_2021, col))

def appearances(cols):
    counts = {}
    for c in cols:
        options = [o.strip() for o in c.split(" - ", 1)[1].split(";")]
        for o in options:
            counts[o] = counts.get(o, 0) + 1
    return pd.Series(counts)

def choice_table(df, key):
    cols = [c for c in df.columns if key in c]
    sub = df[df[cols].notna().all(axis=1)]
    chosen = pd.concat([sub[c] for c in cols]).value_counts()
    shown = appearances(cols) * len(sub)
    out = pd.DataFrame({"chosen": chosen, "times_shown": shown})
    out["pct_when_shown"] = (out["chosen"] / out["times_shown"] * 100).round(1)
    print(key, "| respondents:", len(sub), "| picks:", int(out["chosen"].sum()))
    return out.sort_values("pct_when_shown", ascending=False)

print(choice_table(df_2020, "select the most significant barrier"))
print(choice_table(df_2020, "select the least significant barrier"))

imp_cols = [c for c in df_2021.columns if "improved or worsened" in c]
rows = []
for c in imp_cols:
    s = df_2021[c].dropna()
    barrier = s[s != "Not a barrier for me"]
    rows.append({
        "Barrier": c.split(" - ", 1)[1],
        "Not a barrier % (of all)": round((s == "Not a barrier for me").mean() * 100, 1),
        "Improved %": round(barrier.isin(["Somewhat improved", "Significantly improved"]).mean() * 100, 1),
        "Same %": round((barrier == "Stayed about the same").mean() * 100, 1),
        "Worsened %": round(barrier.isin(["Somewhat worsened", "Significantly worsened"]).mean() * 100, 1),
        "n (a barrier)": len(barrier),
    })
imp_table = pd.DataFrame(rows).sort_values("Worsened %", ascending=False)
print(imp_table.to_string(index=False))

print(choice_table(df_2021, "What were the biggest barriers"))
print(choice_table(df_2021, "What were the smallest barriers"))

def share_table(df, text, order=None):
    col = find_col(df, text)
    s = df[col].dropna()
    out = (s.value_counts(normalize=True) * 100).round(1)
    if order:
        out = out.reindex(order)
    print("\n", col[:110], "| answered:", len(s))
    print(out)

sentiment = ["Strongly Positive", "Somewhat Positive", "Neither positive nor negative",
             "Somewhat Negative", "Strongly Negative"]
hybrid_order = ["Less than 10% of my time", "10%", "20%", "30%", "40%",
                "50% - About half of my time", "60%", "70%", "80%", "90%",
                "100% - All of my time"]

share_table(df_2021, "changed or updated their policy")
share_table(df_2021, "worked part of your day remotely")
share_table(df_2021, "How often do you work this way", hybrid_order)
share_table(df_2021, "How often would you like to work this way", hybrid_order)
share_table(df_2021, "policy that workers must be at")
share_table(df_2021, "How much of your work time does your employer", hybrid_order)
share_table(df_2021, "How do you feel about your employer", sentiment)
share_table(df_2021, "positive or a negative for your employer", sentiment)

pos = {label: i for i, label in enumerate(hybrid_order)}
cur = df_2021[find_col(df_2021, "How often do you work this way")].map(pos)
want = df_2021[find_col(df_2021, "How often would you like to work this way")].map(pos)
both = cur.notna() & want.notna()

print("\nn:", both.sum())
print("Want more:", round((want[both] > cur[both]).mean() * 100, 1))
print("Same:", round((want[both] == cur[both]).mean() * 100, 1))
print("Want less:", round((want[both] < cur[both]).mean() * 100, 1))

policy_statements = [
    "My employer's remote working policy suits me",
    "I choose which days I work remotely",
    "I get to choose how much work I do remotely",
    "My direct manager has discretion to allow or deny remote work",
]

policy_cols = [c for c in df_2021.columns if "policy on remote working" in c and "how strongly" in c]
print("Columns found:", len(policy_cols))

for c in policy_cols:
    print(c.split(" - ", 1)[1], "->", agree_summary(df_2021, c))

ACTS = ["Preparing for work and commuting", "Working",
        "Personal and family time", "Caring and domestic responsibilities"]

def time_block(df, key):
    cols = [c for c in df.columns if key in c and "how many hours" in c]
    d = df[cols].copy()
    d.columns = [c.split(" - ")[-1] for c in cols]
    d = d[ACTS]
    total = d.sum(axis=1)
    valid = (d.notna().all(axis=1) & (d >= 0).all(axis=1) & (d <= 24).all(axis=1)
             & (total > 0) & (total <= 24))
    return d[valid]

blocks = {
    ("2020", "Workplace"): time_block(df_2020, "On a day when you attend your employer"),
    ("2020", "Remote"):    time_block(df_2020, "On a day when you do remote work"),
    ("2021", "Workplace"): time_block(df_2021, "On a day when you attend your employer"),
    ("2021", "Remote"):    time_block(df_2021, "On a day when you work remotely"),
}

print({k: len(v) for k, v in blocks.items()})

rows = []
for (year, place), d in blocks.items():
    for act in ACTS:
        rows.append({"Year": year, "Where": place, "Activity": act,
                     "Median": d[act].median(), "Mean": round(d[act].mean(), 2)})
summary = pd.DataFrame(rows)
print(summary.pivot_table(index="Activity", columns=["Year", "Where"], values="Median"))
print(summary.pivot_table(index="Activity", columns=["Year", "Where"], values="Mean"))    

for year in ["2020", "2021"]:
    w = blocks[(year, "Workplace")]
    r = blocks[(year, "Remote")]
    idx = w.index.intersection(r.index)
    print(year, "paired respondents:", len(idx))
    print((r.loc[idx] - w.loc[idx]).mean().round(2))