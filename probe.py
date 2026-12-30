import requests,json,time,datetime as dt
def q(db,s):
    t=time.time(); r=requests.get(f"https://www.dolthub.com/api/v1alpha1/post-no-preference/{db}/master",params={"q":s},timeout=90); 
    try: j=r.json()
    except Exception: j={"err":r.text[:200]}
    print(r.status_code,"%.1fs"%(time.time()-t),s[:110],j.get("query_execution_status"),j.get("query_execution_message","")[:120],len(j.get("rows") or [])); return j.get("rows") or []
print(q("options","SELECT max(date) d FROM option_chain WHERE act_symbol='AAPL'"))
for d in ("2026-12-28","2026-12-29","2026-12-30"): q("options",f"SELECT * FROM option_chain WHERE date='{d}' AND act_symbol='MU'")
for d in ("2026-12-30","2026-12-31","2027-01-13","2027-01-14"): r=q("earnings",f"SELECT * FROM earnings_calendar WHERE date='{d}'"); print([ (x['act_symbol'],x['when']) for x in r][:30])
