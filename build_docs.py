import json, pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
R=json.load(open('results.json')); r=R['results']
# ---- data dictionary (csv) ----
dd=[('flight_id','Unique flight code (synthetic, FS1000+)','text','-','unique','none'),
('flight_date','Scheduled departure date','date','YYYY-MM-DD','2026-06-01..2026-08-31','none'),
('aircraft_id','Aircraft tail code (synthetic, 12 aircraft)','categorical','-','AY-01..AY-12','none'),
('rotation_leg','Order of the flight in the aircraft\'s day (1 = first)','integer','count','1..6','none'),
('origin','Departure airport (IATA)','categorical','-','ALA,NQZ,SCO,CIT,KGF,URA,GUW,AKX','none'),
('destination','Arrival airport (IATA)','categorical','-','same list','none'),
('distance_km','Approximate great-circle distance (+-15 km noise)','integer','km','500..2100','none'),
('sched_dep_time','Scheduled departure time','time','HH:MM (local)','05:30..23:59','none'),
('sched_turnaround_min','Scheduled minutes on the ground before this flight (airline minimum 30)','integer','minutes','30..60','NaN (leg 1 = not applicable; invalid or missing on legs 2+)'),
('prev_arrival_delay_min','Arrival delay of the previous flight of the same aircraft','float','minutes','0..300','NaN on leg 1 (no previous flight)'),
('dep_delay_min','Departure delay = TARGET for H0-A and H0-C','float','minutes','0..600','none (impossible values removed)'),
('arr_delay_min','Arrival delay','float','minutes','0..600','NaN (raw "NA")'),
('delay_cause','Main cause of own delay','categorical','-','none, weather, atc/airport, technical, crew, ground handling, late inbound aircraft','"none" = no delay cause'),
('passengers','Passengers on board (synthetic)','integer','people','120..180','none'),
('dep_hour','Derived: hour of sched_dep_time','integer','hour','5..23','none'),
('time_of_day','Derived: morning 05-10:59, midday 11-16:59, evening 17-24','categorical','-','morning/midday/evening','none'),
('late_dep','Derived TARGET for H0-B: 1 if dep_delay_min > 15','integer','0/1','0,1','none'),
('prev_late','Derived: 1 if previous flight arrived > 15 min late','float','0/1','0,1','NaN on leg 1')]
pd.DataFrame(dd,columns=['column','meaning','type','unit','allowed_range','missing_value_code']).to_csv('data_dictionary.csv',index=False)
ss=getSampleStyleSheet(); B=ParagraphStyle('b',parent=ss['BodyText'],fontSize=8.6,leading=11); H=ParagraphStyle('h',parent=ss['Heading2'],fontSize=11,spaceBefore=5,spaceAfter=2)
T=ParagraphStyle('t',parent=ss['Title'],fontSize=15,spaceAfter=2); lab=lambda a,b:Paragraph(f'<b>{a}</b> {b}',B)
# ---- memo.pdf ----
d=SimpleDocTemplate('memo.pdf',pagesize=A4,leftMargin=16*mm,rightMargin=16*mm,topMargin=12*mm,bottomMargin=10*mm)
A,Bc,C=r['A'],r['B'],r['C']
s=[Paragraph('FlyArystan: one late departure delays the next flights',T),
Paragraph('Project 2, Task 2 | Data Analytics | simulated flight log, 1 Jun - 31 Aug 2026 (5,436 clean flights)',B),Spacer(1,3),
lab('Problem (what hurts).','FlyArystan summer on-time performance (OTP) reached 84% in 2026 (73% in 2025), yet delays still cost money and passengers: in 2024 it was fined 1,000 MRP (3.69 mln tenge) after an Almaty-Astana delay without hotel and transfer. Sources: dknews.kz (OTP), kapital.kz (fine), informburo.kz (rotation interview).'),Spacer(1,3),
lab('Bottleneck (where it gets stuck).','Aircraft rotation. One plane flies 4-6 legs a day with intervals as short as 30 minutes, so a late arrival leaves no time to recover. The airline itself calls it a "domino effect".'),Spacer(1,3),
lab('H1 (my guess why).','Delays build up along the aircraft\'s day: late inbound aircraft and short scheduled turnarounds make the next departure late, so evening flights suffer most.'),Spacer(1,3),
lab('H0 (tested; three pairs).',f'A: evening and morning flights have the same mean departure delay. B: the share of flights &gt;15 min late is the same whether the inbound aircraft was late or on time. C: after a late inbound aircraft, a 30-min and a 45+ min scheduled turnaround give the same mean delay.'),Spacer(1,3),
lab('Result.',f'<b>A: H0 rejected</b> - evening {A["mean1"]:.1f} vs morning {A["mean2"]:.1f} min (+{A["diff"]:.1f}, 95% CI {A["ci95"][0]:.1f} to {A["ci95"][1]:.1f}; Welch p&lt;0.001). <b>B: H0 rejected</b> - {Bc["late_share_prev_late"]*100:.0f}% of flights depart late after a late inbound aircraft vs {Bc["late_share_prev_on_time"]*100:.0f}% after an on-time one (chi-square, n={Bc["n"]}, p&lt;0.001). <b>C: H0 rejected</b> - with a 30-min turnaround the delay is +{C["diff"]:.1f} min longer than with 45+ min (p={C["p"]:.3f}). Rank-based checks agree.'),Spacer(1,3),
lab('Advice (what to do next).','1) Do not add time everywhere: add 10-15 min of buffer only on rotations where the first late departures occur and before the evening legs (steps 2-3 of Goldratt: exploit and subordinate). 2) Keep a spare aircraft or crew at Almaty and Astana for the evening bank. 3) Re-run these three tests on the airline\'s real flight-level log (or public FlightStats/Civil Aviation Committee data) before spending money.'),Spacer(1,4),
Image('chart.png',width=165*mm,height=62*mm),Spacer(1,3),
Paragraph('<b>Honest limit.</b> The flight log is simulated around real anchors (OTP 84%, 30-min interval, 68% of delays outside airline control). The delay-carry mechanism was built into the simulator, so these results show that the method works and how large an effect to look for. They are not evidence about actual FlyArystan operations until repeated on real data.',B)]
d.build(s)
# ---- data_note.pdf ----
d=SimpleDocTemplate('data_note.pdf',pagesize=A4,leftMargin=16*mm,rightMargin=16*mm,topMargin=12*mm,bottomMargin=10*mm)
tbl=[['Source','What I took','URL (accessed 11 Dec 2026)']]+[
['dknews.kz, 10 Sep 2026','Summer 2026 OTP 84% (2025: 73%); Jan-Aug 81% vs 76%; OTP = departs within 15 min or arrives on time','dknews.kz/en/articles-in-english/404376-flyarystan-posts-its-best-summer-on-time-performance'],
['informburo.kz, 23 Dec 2025 (partner material)','30-min minimum interval between flights; "domino effect"; about 68% of 2025 delays outside direct airline control','informburo.kz/special/zaderzki-reisov-zimoi-interviu-s-direktorom-po-nazemnoi-sluzbe-flyarystan'],
['kapital.kz, 9 Aug 2024','Fine 1,000 MRP = 3,692,000 tenge, Almaty-Astana delay, no hotel/transfer','kapital.kz/gosudarstvo/128470/flyarystan-vyplatit-shtraf-v-razmere-3-6-mln-tenge.html']]
tbl=[[Paragraph(x,ParagraphStyle('c',parent=B,fontSize=7.5,leading=9)) for x in row] for row in tbl]
t=Table(tbl,colWidths=[38*mm,62*mm,78*mm]); t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.3,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eef2')),('VALIGN',(0,0),(-1,-1),'TOP')]))
s=[Paragraph('Data note: simulated FlyArystan flight log',T),
Paragraph('Data type: SIMULATED (no real flight records were downloaded). Seed 42, script <i>generate_raw.py</i>. Files: data_raw.csv (5,525 rows, 14 columns), data_clean.csv (5,436 rows, 18 columns), data_dictionary.csv (every column: meaning, type, unit, allowed range, missing-value code).',B),
Paragraph('Real base (3 public sources)',H),t,
Paragraph('How the rest was generated',H),
Paragraph('12 aircraft x 92 days, 4-6 legs per aircraft-day on 10 Kazakh route pairs (approximate great-circle km). Scheduled turnaround drawn from 30/35/40/45/60 min. Each flight gets an own delay with a probability that rises through the day (lognormal minutes), causes drawn so that weather + ATC/airport = 68%. Carry-over: a late inbound arrival, minus 0.6 x the buffer above 30 min, is added to the next departure; 0-9 min is recovered in the air. The own-delay probability was calibrated so 15.7% of flights depart more than 15 min late (OTP about 84%). Then I injected errors on purpose: duplicates, mixed date formats, minutes vs hours, airport names, impossible values (9999, negative turnaround), missing values. <i>analysis.ipynb</i> lists every cleaning step and its count.',B),
Paragraph('Bias check',H),
Paragraph('Covers one summer only (Jun-Aug 2026), so winter de-icing, fog and the Airbus software-update delays are missing; 12 aircraft and 10 routes are a small, tidy slice of the real network; there are no cancellations, diversions, or real weather. Because the carry-over rule is written into the simulator, A, B and C are expected to come out significant: the real effect size could be smaller or larger. Delay causes are coarse labels, not airline codes.',B),
Paragraph('Must not be used for',H),
Paragraph('Statements about real FlyArystan punctuality, real routes, regulatory or investment decisions, or any individual flight. No personal data: no names, phones, IIN or addresses; passenger counts are synthetic.',B)]
d.build(s)
