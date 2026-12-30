import yfinance as yf,pandas as pd,pickle,gzip,io,requests
D={}
for t in "GC=F SI=F HG=F PL=F PA=F CL=F BZ=F HO=F RB=F NG=F ZC=F ZS=F ZW=F ZL=F ZM=F KC=F SB=F CC=F CT=F OJ=F LE=F HE=F GF=F LBS=F GLD SLV PPLT PALL CPER USO BNO UNG UGA DBA CORN WEAT SOYB CANE URA GDX DBC ^VIX ^VIX1D ^VIX9D ^VIX3M SPY XSP=F ^SPX ^GSPC".split():
    for tf,p in (("1d","max"),("1h","730d")):
        if tf=="1h" and not (t.endswith("=F") or t in("GLD","SLV","USO","SPY","^GSPC")): continue
        try:
            d=yf.Ticker(t).history(period=p,interval=tf,auto_adjust=False)
            if len(d): D[t,tf]=d[["Open","High","Low","Close","Volume"]]; print(t,tf,len(d),d.index[0],d.index[-1])
            else: print(t,tf,"empty")
        except Exception as e: print(t,tf,repr(e)[:100])
for x in ("VIX1D","VIX9D","VIX","VIX3M","PUT","WPUT","CNDR","BFLY","BXMD","SKEW"):
    try:
        r=requests.get(f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{x}_History.csv",timeout=40); d=pd.read_csv(io.StringIO(r.text)); D["cboe",x]=d; print("cboe",x,r.status_code,len(d),d.iloc[0].tolist(),d.iloc[-1].tolist())
    except Exception as e: print(x,repr(e)[:100])
pickle.dump(D,gzip.open("out/commodities.pkl.gz","wb"))
