from pathlib import Path
import pandas as pd
import re

DATA_DIR = Path("data")

df_2020 = pd.read_csv(DATA_DIR / "2020_rws.csv")
df_2021 = pd.read_csv(DATA_DIR / "2021_rws.csv")

print("2020 shape:", df_2020.shape)
print("2021 shape:", df_2021.shape)

cols_2020 = set(df_2020.columns)
cols_2021 = set(df_2021.columns)

common = cols_2020 & cols_2021
only_2020 = cols_2020 - cols_2021
only_2021 = cols_2021 - cols_2020

print("Common:", len(common))
print("Only 2020:", len(only_2020))
print("Only 2021:", len(only_2021))

print(common)

print("\n2020 columns:")
for c in sorted(cols_2020):
    print("-", c)

print("\n2021 columns:")
for c in sorted(cols_2021):
    print("-", c)

name = "What is your gender?     "
print(re.sub(r"\s+", " ", name).strip())

def clean_name(name):
    name = re.sub(r"\s+", " ", name)
    return name.strip()

print(clean_name("What is your gender?     "))

clean_2020 = [clean_name(c) for c in df_2020.columns]
clean_2021 = [clean_name(c) for c in df_2021.columns]

print(len(clean_2020), len(clean_2021))

set_2020 = set(clean_2020)
set_2021 = set(clean_2021)

common_clean = set_2020 & set_2021
only_2020_clean = set_2020 - set_2021
only_2021_clean = set_2021 - set_2020

print("Common:", len(common_clean))
print("Only 2020:", len(only_2020_clean))
print("Only 2021:", len(only_2021_clean))

print("\nCommon columns:")
for c in sorted(common_clean):
    print("-", c)

rename_2021 = {
    "Metro or Regional": "Metro / Regional",
    "Do you manage people as part of your current job?": "Do you manage people as part of your current occupation?",
    "How long have you been in your current job? If you have more than one job, please answer all questions for your main job.": "How long have you been in your current job?",
    "Imagine that COVID-19 is cured or eradicated. Going forward, how much of your work time would you prefer to work remotely? If you work a 5 day week, each day of remote working equals 20% of your time.": "Imagine that COVID-19 is cured or eradicated. Going forward, how much of your time would you prefer to work remotely?",
}

harmonised_2021 = [rename_2021.get(c, c) for c in clean_2021]    

set_2021_h = set(harmonised_2021)
common_h = set_2020 & set_2021_h

print("Common after matching:", len(common_h))

for old, new in rename_2021.items():
    print(old in clean_2021, "|", new in clean_2020, "|", old)

missing_2020_pct = (df_2020.isna().mean() * 100).round(1)
print(missing_2020_pct.sort_values(ascending=False).head(10))

missing_2021_pct = (df_2021.isna().mean() * 100).round(1)
print(missing_2021_pct.sort_values(ascending=False).head(10))

print("2020 duplicate IDs:", df_2020["Response ID"].duplicated().sum())

print("2021 duplicate IDs:", df_2021["Response ID"].duplicated().sum())

df_2020["survey_year"] = 2020
print(df_2020[["Response ID", "survey_year"]].head())

df_2021["survey_year"] = 2021
print(df_2021[["Response ID", "survey_year"]].head())

print(df_2020.shape, df_2021.shape)

df_2020.columns = [clean_name(c) for c in df_2020.columns]
df_2021.columns = [rename_2021.get(clean_name(c), clean_name(c)) for c in df_2021.columns]

gender = "What is your gender?"
print(df_2020[gender].value_counts(dropna=False))
print(df_2021[gender].value_counts(dropna=False))

df_2021["What is your gender?"] = df_2021["What is your gender?"].replace(
    {"I would rather not say": "Rather not say"}
)
print(df_2021["What is your gender?"].value_counts(dropna=False))

# 1. Clean stray spaces inside the answers themselves
for df in (df_2020, df_2021):
    for col in df.columns:
        if pd.api.types.is_string_dtype(df[col]):
            df[col] = df[col].str.replace(r"\s+", " ", regex=True).str.strip()

# 2. Shortcuts for the long column names
GENDER = "What is your gender?"
INDUSTRY = "Which of the following best describes your industry?"
OCCUPATION = "Which of the following best describes your current occupation?"
ORGSIZE = "How many people are currently employed by your organisation?"
HOUSEHOLD = "Which of the following best describes your household?"
PROD = [c for c in df_2020.columns if c.startswith("This question is about your productivity")][0]

# 3. Gender
df_2021[GENDER] = df_2021[GENDER].replace({"I would rather not say": "Rather not say"})

# 4. Industry (2020 -> the shorter 2021 labels)
industry_map = {
    "Professional, Scientific and Technical Services": "Professional, Scientific and Technical",
    "Financial and Insurance Services": "Financial and Insurance",
    "Administrative and Support Services": "Administrative and Support",
    "Arts and Recreation Services": "Arts and Recreation",
    "Electricity, Gas, Water and Waste Services": "Electricity, Gas, Water and Waste",
    "Accommodation and Food Services": "Accommodation and Food",
    "Rental, Hiring and Real Estate Services": "Rental, Hiring and Real Estate",
}
df_2020[INDUSTRY] = df_2020[INDUSTRY].replace(industry_map)

# 5. Occupation (2021 -> broad group, keep the detail in its own column)
df_2021["occupation_detailed"] = df_2021[OCCUPATION]
df_2021[OCCUPATION] = df_2021[OCCUPATION].str.split(" - ").str[0]
occupation_map = {
    "Clerical and administrative workers": "Clerical and administrative",
    "Sales workers": "Sales",
    "Technicians and trades workers": "Technicians and trades",
    "Community and personal service workers": "Community and personal service",
}
df_2021[OCCUPATION] = df_2021[OCCUPATION].replace(occupation_map)

# 6. Organisation size (assumption: only employee ~ sole trader)
df_2020[ORGSIZE] = df_2020[ORGSIZE].replace({"I am the only employee": "Sole trader / only employee"})
df_2021[ORGSIZE] = df_2021[ORGSIZE].replace({"I am a sole trader/owner-operator": "Sole trader / only employee"})

# 7. Productivity wording
df_2021[PROD] = df_2021[PROD].str.replace("(or worse)", "(or less)", regex=False)

# 8. The three "Imagine that COVID-19..." statements -> 1 to 5 scores (originals kept)
imagine_cols = [c for c in df_2020.columns if c.startswith("Imagine that COVID-19 is cured or eradicated. How likely")]
agree_scale = {"Strongly disagree": 1, "Somewhat disagree": 2, "Neither agree nor disagree": 3,
               "Somewhat agree": 4, "Strongly agree": 5}
likely_scale = {"Very unlikely": 1, "Somewhat unlikely": 2, "Neither unlikely or likely": 3,
                "Somewhat likely": 4, "Very likely": 5}
for col in imagine_cols:
    df_2020[col + " (score 1-5)"] = df_2020[col].map(agree_scale)
    df_2021[col + " (score 1-5)"] = df_2021[col].map(likely_scale)

# 9. Check: do both years now use the same labels?
for col in [GENDER, INDUSTRY, OCCUPATION, ORGSIZE, HOUSEHOLD, PROD]:
    print(set(df_2020[col].dropna()) == set(df_2021[col].dropna()), "|", col[:60])

Path("output").mkdir(exist_ok=True)
df_2020.to_csv("output/clean_2020.csv", index=False)
df_2021.to_csv("output/clean_2021.csv", index=False)
