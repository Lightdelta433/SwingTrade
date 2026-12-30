import os,subprocess,time,pymysql,pandas as pd
D=os.environ["D"]
p=subprocess.Popen(["dolt","sql-server","--data-dir",D,"--port","3307","--host","127.0.0.1"],stdout=open("/tmp/s.log","w"),stderr=subprocess.STDOUT); time.sleep(12)
c=pymysql.connect(host="127.0.0.1",port=3307,user="root",read_timeout=3000)
def q(s,db=None):
    t=time.time(); 
    try:
        if db: c.select_db(db)
        d=pd.read_sql(s,c); print("--",s[:150],"%.1fs"%(time.time()-t)); print(d.head(80).to_string()); return d
    except Exception as e: print("--",s[:150],repr(e)[:300])
q("show databases")
for db in ("options","earnings","stocks"):
    for t in q("show tables",db).iloc[:,0]: q(f"describe `{t}`",db)
q("select min(date),max(date) from option_chain","options")
for d in ("2019-06-07","2020-03-16","2021-07-26","2021-07-27","2021-07-28","2023-02-01","2023-02-02","2023-02-03","2026-11-02","2026-11-03"):
    q(f"select date,count(*) n,count(distinct act_symbol) s from option_chain where date='{d}'")
    q(f"select expiration,count(*) n,min(strike) lo,max(strike) hi from option_chain where date='{d}' and act_symbol='AAPL' group by expiration")
q("select * from option_chain where date='2026-11-02' and act_symbol='AAPL' order by expiration,strike limit 60")
q("select * from volatility_history where act_symbol='AAPL' order by date desc limit 3")
q("select `when`,count(*) from earnings_calendar group by `when`","earnings"); q("select * from eps_history where act_symbol='AAPL' limit 3")
q("select * from ohlcv where act_symbol='AAPL' order by date desc limit 3","stocks"); q("select min(date),max(date) from ohlcv where act_symbol='AAPL'"); q("select * from split where act_symbol='AAPL'")
q("select date,count(*) n from option_chain where act_symbol='AAPL' group by date","options").to_csv("out/dates.csv")
