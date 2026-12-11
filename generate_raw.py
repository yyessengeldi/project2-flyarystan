"""Build data_raw.csv: a SIMULATED FlyArystan flight log for 1 Jun - 31 Aug 2026.
Real anchors (see data_note.pdf): summer-2026 OTP 84% (dknews.kz), min 30-min interval between
flights + 'domino effect' (informburo.kz, 23 Dec 2025), ~68% of delays from causes outside the
airline's direct control (same interview). Everything else is generated (seed 42).
Usage: python generate_raw.py  ->  data_raw.csv   (deliberately dirty, see analysis.ipynb)"""
import numpy as np, pandas as pd, sys
SEED=42; P_OWN=float(sys.argv[1]) if len(sys.argv)>1 else 0.22
rng=np.random.default_rng(SEED)
# (origin,dest,approx great-circle km) - round-trips are built from these
ROUTES=[('ALA','NQZ',970),('ALA','SCO',1330),('ALA','CIT',620),('ALA','KGF',830),('ALA','URA',2000),
        ('NQZ','SCO',1350),('NQZ','CIT',1100),('ALA','GUW',1750),('NQZ','AKX',1070),('ALA','AKX',1650)]
CAUSES=['weather','ATC/airport','technical','crew','ground handling']
CAUSE_P=[0.30,0.38,0.12,0.08,0.12]      # weather+ATC/airport = 68% outside airline control (informburo)
days=pd.date_range('2026-06-01','2026-08-31'); fleet=[f'AY-{i:02d}' for i in range(1,13)]
rows=[]; fid=1000
for day in days:
    for ac in fleet:
        legs=int(rng.choice([4,5,6],p=[.25,.5,.25])); t=float(rng.uniform(5.5,8.0))*60  # first dep, minutes
        origin,dest,km=ROUTES[rng.integers(len(ROUTES))]
        if rng.random()<.5: origin,dest=dest,origin
        prev_arr=0.0
        for leg in range(1,legs+1):
            turn=int(rng.choice([30,35,40,45,60],p=[.22,.18,.25,.2,.15])) if leg>1 else 0
            hour=t/60
            if leg>1:
                absorbed=max(0,turn-30)*0.6          # extra buffer above the 30-min minimum absorbs part of a late arrival
                carry=max(0.0,prev_arr-absorbed)
            else: carry=0.0
            storm=1.0+0.6*(day.month==7)*(13<=hour<=19)*(rng.random()<.5)
            p=P_OWN*(0.7+0.12*(hour-6)/16*8/1.0*0.5)*storm; p=min(p,.8)
            own=0.0;cause='none'
            if rng.random()<p:
                own=float(rng.lognormal(2.7,0.75)); cause=str(rng.choice(CAUSES,p=CAUSE_P))
            dep=carry+own; arr=max(0.0,dep-float(rng.uniform(0,9)))   # small recovery in the air
            if carry>15 and own==0: cause='late inbound aircraft'
            rows.append(dict(flight_id=f'FS{fid}',flight_date=day.strftime('%Y-%m-%d'),aircraft_id=ac,rotation_leg=leg,
                origin=origin,destination=dest,distance_km=km+int(rng.integers(-15,16)),
                sched_dep_time=f'{int(hour):02d}:{int((hour%1)*60):02d}',sched_turnaround_min=turn,
                prev_arrival_delay_min=round(prev_arr,1) if leg>1 else np.nan,dep_delay_min=round(dep,1),
                arr_delay_min=round(arr,1),delay_cause=cause,passengers=int(rng.integers(120,181))))
            fid+=1; block=km/700*60+25
            t+=block+turn if leg<legs else 0; prev_arr=arr
            origin,dest=dest,origin
            if t/60>23.2: break
df=pd.DataFrame(rows)
if __name__=='__main__': print(len(df),'late(>15) share',(df.dep_delay_min>15).mean().round(3)); 
if len(sys.argv)>2 and sys.argv[2]=='calib': sys.exit()
# ---------- make it dirty on purpose (documented in analysis.ipynb) ----------
d=df.copy().astype(object); n=len(d)
idx=lambda k: rng.choice(n,size=k,replace=False)
for i in idx(int(.04*n)): d.at[i,'delay_cause']=str(d.at[i,'delay_cause']).upper() if rng.random()<.5 else str(d.at[i,'delay_cause'])+' '
for i in idx(int(.03*n)): d.at[i,'origin']={'ALA':'Almaty','NQZ':'Astana','SCO':'Aktau'}.get(d.at[i,'origin'],d.at[i,'origin'])
for i in idx(int(.05*n)): d.at[i,'flight_date']=pd.Timestamp(d.at[i,'flight_date']).strftime('%d/%m/%Y')
for i in idx(int(.03*n)): d.at[i,'dep_delay_min']=f"{float(d.at[i,'dep_delay_min'])/60:.2f} h"        # unit mix
for i in idx(int(.02*n)): d.at[i,'arr_delay_min']='NA'
for i in idx(int(.03*n)): d.at[i,'sched_turnaround_min']=np.nan
for i in idx(int(.015*n)): d.at[i,'sched_turnaround_min']=-5                                          # impossible
for i in idx(8): d.at[i,'dep_delay_min']=9999                                                         # impossible
for i in idx(int(.02*n)): d.at[i,'sched_dep_time']=d.at[i,'sched_dep_time'].replace(':','.')
d=pd.concat([d,d.iloc[idx(int(.015*n))]],ignore_index=True)                                           # exact duplicates
d=d.sample(frac=1,random_state=SEED).reset_index(drop=True)
d.to_csv('data_raw.csv',index=False); print('wrote data_raw.csv',d.shape)
