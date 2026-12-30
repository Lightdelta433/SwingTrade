import os,subprocess,time,pymysql,warnings,numpy as np,pandas as pd,bisect
warnings.filterwarnings("ignore")
D=os.environ["D"]
subprocess.Popen(["dolt","sql-server","--data-dir",D,"--port","3307","--host","127.0.0.1"],stdout=open("/tmp/s.log","w"),stderr=subprocess.STDOUT); time.sleep(12)
c=pymysql.connect(host="127.0.0.1",port=3307,user="root",read_timeout=6000)
def q(s,db):
    c.select_db(db); t=time.time(); k=c.cursor(); k.execute(s); d=pd.DataFrame(k.fetchall(),columns=[x[0] for x in k.description]); print(s[:110],len(d),"%.0fs"%(time.time()-t),flush=True); return d
def f32(d,cols):
    for x in cols: d[x]=pd.to_numeric(d[x],errors="coerce").astype("float32")
    return d
# Tage mit Ketten: über ein Symbol, das immer dabei ist
dt=set()
for s in ("AAPL","SPY","MSFT"): dt|=set(q(f"select distinct date from option_chain where act_symbol='{s}'","options")["date"])
dates=sorted(dt); print(len(dates),dates[0],dates[-1])
cal=q("select * from earnings_calendar where date>='2019-01-25'","earnings"); cal.to_parquet("out/calendar.parquet")
q("select * from eps_history","earnings").astype({"reported":float,"estimate":float}).to_parquet("out/eps.parquet")
v=q("select date,act_symbol,hv_current,iv_current from volatility_history","options"); f32(v,["hv_current","iv_current"]).to_parquet("out/vol.parquet",compression="zstd")
syms=sorted(v.act_symbol.unique()); print("symbols",len(syms))
px=[]
for y in range(2018,2027):
    d=q(f"select date,act_symbol,open,high,low,close,volume from ohlcv where date between '{y}-01-01' and '{y}-12-31'","stocks"); d=d[d.act_symbol.isin(set(syms))]; px.append(f32(d,["open","high","low","close","volume"]))
px=pd.concat(px); px.to_parquet("out/px.parquet",compression="zstd")
q("select * from split where ex_date>='2018-01-01'","stocks").astype({"to_factor":float,"for_factor":float}).to_parquet("out/split.parquet"); q("select act_symbol,security_name,is_etf from symbol","stocks").to_parquet("out/symbol.parquet")
td=sorted(px[px.act_symbol=="SPY"].date.unique()); 
def tday(d): return td[bisect.bisect_right(td,d)-1]
snap={}                                                                     # Handelstag → Kettendatum (Samstag = Freitagsschluss)
for d in dates: snap.setdefault(tday(d),d)
sd=sorted(snap)
ev=[]
for r in cal[cal.act_symbol.isin(set(syms))].itertuples():
    w=r.when; 
    if w is None or not isinstance(w,str) or r.date>td[-1]: continue
    i=bisect.bisect_left(td,r.date)
    if i>=len(td): continue
    a,b=(i,i+1) if w.startswith("After") else (i-1,i)                      # a = letzter Schluss davor, b = erster Schluss danach
    if a<1 or b>=len(td): continue
    x=bisect.bisect_right(sd,td[a])-1; y=bisect.bisect_left(sd,td[b])
    if x<0 or y>=len(sd): continue
    ev.append((r.act_symbol,r.date,w[0],td[a],td[b],sd[x],sd[y],a-td.index(sd[x]),td.index(sd[y])-b))
ev=pd.DataFrame(ev,columns=["sym","date","when","d0","d1","s0","s1","g0","g1"]); ev=ev[(ev.g0<=2)&(ev.g1<=2)]; ev.to_parquet("out/events.parquet"); print("events",len(ev),(ev.g0.eq(0)&ev.g1.eq(0)).sum())
need={}
for r in ev.itertuples(): need.setdefault(r.s0,set()).add(r.sym); need.setdefault(r.s1,set()).add(r.sym)
etf={"SPY","DIA","MDY","XLF","XLE","XLK","XLV","XLI","XLY","XLP","XLU","XLB","XLRE","XLC","XBI","XOP","KRE","XRT","XHB","XME","GLD","GDX","TLT","SMH","IWM","QQQ"}
big={"AAPL","MSFT","NVDA","AMZN","META","FB","GOOGL","TSLA","AMD","NFLX","JPM","BAC","XOM","CVX","DIS","BA","INTC","MU","CRM","ORCL","WMT","COST","HD","JNJ","PFE","UNH","V","MA","KO","PEP","MCD","NKE","SBUX","GE","CAT","GS","C","WFC","F","GM","T","VZ","PYPL","ADBE","QCOM","AVGO","TXN","CSCO","IBM","UBER"}
out=[];ful=[];y0=None;n=0;t0=time.time()
def flush(l,nm):
    if l:
        d=pd.concat(l); print(nm,len(d),flush=True); d.to_parquet(f"out/{nm}.parquet",compression="zstd",index=False); l.clear()
for s in sd:
    y=str(s)[:4]
    if y!=y0: 
        if y0: flush(out,"ev_"+y0); flush(ful,"full_"+y0)
        y0=y
    c.select_db("options"); k=c.cursor(); k.execute(f"select act_symbol,expiration,strike,call_put,bid,ask,vol,delta from option_chain where date='{snap[s]}'"); d=pd.DataFrame(k.fetchall(),columns=["sym","exp","k","cp","bid","ask","iv","delta"])
    if not len(d): continue
    d=d[d.sym.isin(need.get(s,set())|etf|big)]; f32(d,["k","bid","ask","iv","delta"]); d["cp"]=(d.cp=="Call").astype("int8"); d.insert(0,"day",s)
    out.append(d[d.sym.isin(need.get(s,set()))]); ful.append(d[d.sym.isin(etf|big)]); n+=1
    if n%100==0: print(s,n,"%.0fs"%(time.time()-t0),flush=True)
flush(out,"ev_"+y0); flush(ful,"full_"+y0)
