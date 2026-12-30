import requests,json,time,pandas as pd
B="https://eea.okx.com"
def g(p,**k):
    for i in range(5):
        r=requests.get(B+p,params=k,timeout=30)
        if r.status_code==200: return r.json().get("data") or []
        time.sleep(2)
    print(p,r.status_code,r.text[:200]); return []
o=[]
for t in ("FUTURES","SWAP"):
    x=g("/api/v5/public/instruments",instType=t); print(t,len(x)); o+=x
json.dump(o,open("out/okx.json","w"))
x=[q for q in o if q.get("ruleType")=="xperp" or "XPERP" in q["instId"]]; print("xperp",len(x)); print(x[:1]); print(sorted((q["instId"],pd.Timestamp(int(q["listTime"]),unit="ms").date().isoformat()) for q in x))
