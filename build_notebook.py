import nbformat as nbf
nb=nbf.v4.new_notebook(); c=[]
md=lambda s:c.append(nbf.v4.new_markdown_cell(s)); code=lambda s:c.append(nbf.v4.new_code_cell(s))
md("""# FlyArystan: turnaround and delay chains (Project 2, Task 2)
**Problem:** FlyArystan's summer on-time performance (OTP) rose to 84% in 2026 (73% in 2025), but delays still cost money (1,000 MRP = 3.69 mln tenge fine, 2024) and anger passengers.  
**Bottleneck:** aircraft rotation. The same plane flies 4-6 legs a day with a 30-minute minimum interval, so one late departure pushes the next flights late (the airline's own "domino effect").  
**Data:** `data_raw.csv` is SIMULATED (seed 42) around real anchors; see `data_note.pdf`. Run order: `generate_raw.py` -> this notebook -> `data_clean.csv`.""")
code("""import pandas as pd, numpy as np, json
from scipy import stats
raw = pd.read_csv('data_raw.csv', dtype=str)
print('raw shape', raw.shape)
raw.head()""")
md("## 1. Cleaning (every step is deterministic: same raw file -> same clean file)")
code("""log = {}
df = raw.copy()
# 1 duplicates
n0 = len(df); df = df.drop_duplicates(); log['exact duplicate rows removed'] = n0 - len(df)
assert df.flight_id.is_unique
# 2 dates: two formats (YYYY-MM-DD and DD/MM/YYYY)
iso = df.flight_date.str.match(r'^\\d{4}-')
df['flight_date'] = np.where(iso, pd.to_datetime(df.flight_date.where(iso), format='%Y-%m-%d', errors='coerce').dt.strftime('%Y-%m-%d'),
                             pd.to_datetime(df.flight_date.where(~iso), format='%d/%m/%Y', errors='coerce').dt.strftime('%Y-%m-%d'))
df['flight_date'] = pd.to_datetime(df.flight_date); log['dates in DD/MM/YYYY converted'] = int((~iso).sum())
# 3 departure time '07.35' -> '07:35', hour and time-of-day bucket
df['sched_dep_time'] = df.sched_dep_time.str.replace('.', ':', regex=False)
df['dep_hour'] = df.sched_dep_time.str.slice(0, 2).astype(int)
df['time_of_day'] = pd.cut(df.dep_hour, [-1, 4, 10, 16, 24], labels=['night', 'morning', 'midday', 'evening'])
# 4 airport names -> IATA, cause labels -> lower case, trimmed
df['origin'] = df.origin.replace({'Almaty': 'ALA', 'Astana': 'NQZ', 'Aktau': 'SCO'}); log['airport names harmonised'] = int(raw.origin.str.len().gt(3).sum())
df['delay_cause'] = df.delay_cause.str.strip().str.lower()
# 5 numbers; delay in hours -> minutes
def to_min(s):
    s = s.strip()
    return float(s[:-1]) * 60 if s.endswith('h') else float(s)
df['dep_delay_min'] = df.dep_delay_min.map(to_min); log['delay values converted hours->min'] = int(raw.dep_delay_min.str.endswith('h', na=False).sum())
for c in ['rotation_leg', 'distance_km', 'sched_turnaround_min', 'prev_arrival_delay_min', 'arr_delay_min', 'passengers']:
    df[c] = pd.to_numeric(df[c], errors='coerce')            # 'NA' -> NaN
# 6 impossible values. Target is dep_delay: >600 min (10 h) is a data error (max real value in file is far lower) -> drop row
bad = df.dep_delay_min > 600; log['rows dropped: dep_delay > 600 min (impossible 9999)'] = int(bad.sum()); df = df[~bad]
# 7 turnaround: leg 1 has no previous flight -> NaN by design; negative or missing -> NaN (not imputed, excluded only from the test that needs it)
df.loc[df.rotation_leg == 1, 'sched_turnaround_min'] = np.nan
neg = df.sched_turnaround_min < 30   # airline's own minimum is 30 min
log['turnaround < 30 min set to missing'] = int(neg.sum()); df.loc[neg, 'sched_turnaround_min'] = np.nan
log['turnaround missing on legs 2+ (kept, not imputed)'] = int(df[df.rotation_leg > 1].sched_turnaround_min.isna().sum())
# 8 derived target flags (OTP rule: departure at most 15 min late)
df['late_dep'] = (df.dep_delay_min > 15).astype(int)
df['prev_late'] = np.where(df.prev_arrival_delay_min.isna(), np.nan, (df.prev_arrival_delay_min > 15).astype(float))
# 9 outliers: long delays are real events (weather, technical). Kept; tests also run rank-based (Mann-Whitney) as a check.
log['dep_delay > 120 min (kept, real events)'] = int((df.dep_delay_min > 120).sum())
df = df.sort_values('flight_id').reset_index(drop=True)
df.to_csv('data_clean.csv', index=False)
print(pd.Series(log).to_string()); print('clean shape', df.shape)
print('share of flights departing >15 min late:', df.late_dep.mean().round(3), '-> OTP-style on-time', (1-df.late_dep.mean()).round(3), '(real anchor: 84%)')""")
md("## 2. Quick look")
code("""print(df.groupby('time_of_day', observed=True).agg(flights=('flight_id','count'), mean_delay=('dep_delay_min','mean'), late_share=('late_dep','mean')).round(2))
print(df.groupby('rotation_leg').agg(flights=('flight_id','count'), mean_delay=('dep_delay_min','mean'), late_share=('late_dep','mean')).round(2))""")
md("""## 3. Hypotheses (written before running; none changed after seeing results; alpha = 0.05)
| # | H0 (tested) | H1 | Test |
|---|---|---|---|
| A | Mean departure delay is the same for evening (17:00+) and morning (05:00-10:59) flights | Evening flights are delayed more | Welch t-test |
| B | Share of flights >15 min late is the same whether the previous flight of the same aircraft arrived late (>15 min) or on time | Late inbound aircraft -> more late departures | Chi-square |
| C | Among flights whose inbound aircraft was late, mean departure delay is the same with a 30-min and a 45+ min scheduled turnaround | A longer buffer cuts the delay | Welch t-test |""")
code("""res = {}
def welch(a, b, name):
    t, p = stats.ttest_ind(a, b, equal_var=False)
    u, pu = stats.mannwhitneyu(a, b, alternative='two-sided')
    diff = a.mean() - b.mean(); se = np.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
    r = dict(n1=len(a), n2=len(b), mean1=a.mean(), mean2=b.mean(), diff=diff, ci95=[diff-1.96*se, diff+1.96*se], t=t, p=p, mannwhitney_p=pu)
    res[name] = r; return r
# A
mor = df[df.time_of_day == 'morning'].dep_delay_min; eve = df[df.time_of_day == 'evening'].dep_delay_min
print('A', welch(eve, mor, 'A'))""")
code("""# B (legs 2+ only: leg 1 has no previous flight)
sub = df[df.rotation_leg > 1].dropna(subset=['prev_late'])
tab = pd.crosstab(sub.prev_late, sub.late_dep); print(tab)
chi2, p, dof, exp = stats.chi2_contingency(tab, correction=False)
sh = sub.groupby('prev_late').late_dep.mean()
res['B'] = dict(late_share_prev_on_time=sh[0.0], late_share_prev_late=sh[1.0], chi2=chi2, p=p, n=len(sub), counts=tab.values.tolist())
print('B', res['B'])""")
code("""# C
lat = df[(df.prev_late == 1) & df.sched_turnaround_min.notna()]
short = lat[lat.sched_turnaround_min == 30].dep_delay_min; long_ = lat[lat.sched_turnaround_min >= 45].dep_delay_min
print('C', welch(short, long_, 'C'))
dec = {k: ('H0 rejected' if v['p'] < 0.05 else 'H0 not rejected') for k, v in res.items()}; print(dec)
json.dump({'results': res, 'decision': dec, 'cleaning_log': log, 'n_clean': len(df)}, open('results.json', 'w'), indent=1, default=float)""")
md("## 4. Chart")
code("""import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
fig, ax = plt.subplots(1, 2, figsize=(9, 3.4))
g = df.groupby('time_of_day', observed=True).dep_delay_min.mean().reindex(['morning','midday','evening'])
ax[0].bar(g.index, g.values, color='#3b82a0'); ax[0].set_title('Mean departure delay by time of day'); ax[0].set_ylabel('minutes')
s = sub.groupby('prev_late').late_dep.mean()*100
ax[1].bar(['Inbound on time', 'Inbound >15 min late'], s.values, color=['#3b82a0', '#d1603d']); ax[1].set_title('% of flights departing >15 min late'); 
for a in ax: a.spines[['top','right']].set_visible(False)
plt.tight_layout(); plt.savefig('chart.png', dpi=160)""")
nb['cells']=c; nbf.write(nb,'analysis.ipynb')
