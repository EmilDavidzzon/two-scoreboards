"""Forecast cell of the independent recalculation. See core.py."""
from core import *
from scipy.stats import norm,t as tdist
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV,TimeSeriesSplit
PS=pd.read_csv(B+'panel_series.csv')
def fname(s): return s.replace('^','').replace('=','_').replace('-','_')
def daily(sym):
    r=json.load(open(B+'yahoo/%s_1d.json'%fname(sym)))['chart']['result'][0]
    ts=pd.to_datetime(r['timestamp'],unit='s',utc=True).tz_convert(r['meta']['exchangeTimezoneName'])
    d=pd.DatetimeIndex(ts.tz_localize(None).normalize())
    s=pd.Series(r['indicators']['quote'][0]['close'],index=d,dtype=float).dropna()
    return s[~s.index.duplicated(keep='last')]
DLY={s:daily(s) for s in PS.symbol}
def brent_daily(days,flagadj=True,fl=None):
    f=flags() if fl is None else fl
    m=np.where(f.flag&flagadj,f.lw,f.lb); k=f.index+H
    c=pd.Series(m,index=k).cumsum(); lev=c.reindex(c.index.union(days)).ffill().reindex(days)
    return lev.diff()
def index(arm,days,ids=None,lo=.03,hi=.97,mind=3,T=60,ff=True):
    ids=ids or [c['id'] for c in C if c['eligible']]
    hz=[]
    for i in ids:
        c=CD[i]
        if c['arm']!=arm: continue
        dl=pd.Timestamp(c['deadline_utc']).tz_localize(None); p=OD[i].reindex(days); dd=(dl-days)/pd.Timedelta(days=1)
        ok=(p>=lo)&(p<=hi)&(dd>=mind)
        hz.append((-np.log(1-p)/dd).where(ok))
    h=pd.concat(hz,axis=1).mean(axis=1); 
    P=1-np.exp(-T*h); x=np.log(P/(1-P))
    return (x.ffill() if ff else x), h.isna()
def build(start='2026-03-10',warm='2026-02-03',end='2026-11-25',grid='B',panelchg='level',idxstart='2026-03-10',flagadj=True,vol='std',ids=None,h=5,fl=None):
    g=pd.date_range(warm,'2026-12-24',freq='D'); g=g[g.weekday<5] if grid=='B' else g[(g.weekday>=1)&(g.weekday<=5)]
    r=brent_daily(g,flagadj,fl)*100
    A=pd.DataFrame({'r1':r,'r5':r.rolling(5).sum(),'r20':r.rolling(20).sum(),'v20':r.rolling(20).std() if vol=='std' else np.sqrt((r**2).rolling(20).mean())})
    for s,tr in zip(PS.symbol,PS.transformation):
        x=DLY[s]; k=pd.Series(x.values,index=x.index+pd.Timedelta('1D'))
        y=np.log(k) if tr=='dlog' else k
        if panelchg=='level': a=y.reindex(y.index.union(g)).ffill().reindex(g).diff()
        else: q=y.diff(); a=q.reindex(q.index.union(g)).ffill().reindex(g)
        A['d_'+s]=a
        if s in ('^OVX','^VIX'): A['lev_'+s]=k.reindex(k.index.union(g)).ffill().reindex(g)
    idays=g[(g>=idxstart)&(g<=end)]
    pol,mp=index('political',idays,ids); pwx,mq=index('portwatch',idays,ids)
    last=min(mp.index[~mp][-1],mq.index[~mq][-1])
    info={'last':last,'missing':int((mp|mq)[(mp.index>=start)&(mp.index<=last)].sum()),'mp':int(mp[(mp.index>=start)&(mp.index<=last)].sum()),'mq':int(mq[(mq.index>=start)&(mq.index<=last)].sum())}
    B_=pd.DataFrame({'pol':pol,'pol1':pol.diff(),'pol5':pol.diff(5)}).reindex(g); Cc=pd.DataFrame({'pw':pwx,'pw1':pwx.diff(),'pw5':pwx.diff(5)}).reindex(g)
    y=r.rolling(h).sum().shift(-h)
    days=g[(g>=start)&(g<=last)]
    info['days']=len(days)
    return A,B_,Cc,y,days,info
def cw(y,a,b,L=4,kern='bart'):
    f=(y-a)**2-((y-b)**2-(a-b)**2); n=len(f); e=f-f.mean()
    v=e@e/n
    for j in range(1,L+1): v+=2*(1-j/(L+1) if kern=='bart' else 1)*(e[j:]@e[:-j])/n
    s=f.mean()/np.sqrt(v/n) if v>0 else np.nan; return s,1-norm.cdf(s)
def oos(X,y,days,h=5,mintrain=90,scoring='neg_mean_squared_error',gap=None,within=False,first=None,comp=None):
    """X rows for 'days'; expanding window. target for origin d uses the next h stamps of the full weekday grid"""
    ok=X.notna().all(axis=1)&(comp if comp is not None else True)
    X=X[ok]; yy=y.reindex(X.index); pos=pd.Series(np.arange(len(y)),index=y.index)
    p=pos.reindex(X.index).values; Xv=X.values; yv=yy.values; out=[]
    lastpos=pos[days[-1]]
    for i in range(len(X)):
        tr=np.flatnonzero(p+h<=p[i]); 
        if len(tr)<mintrain or np.isnan(yv[i]) or (within and p[i]+h>lastpos): continue
        m=GridSearchCV(Pipeline([('s',StandardScaler()),('m',Ridge())]),{'m__alpha':[1,10,100,1000]},cv=TimeSeriesSplit(3,gap=h if gap is None else gap),scoring=scoring).fit(Xv[tr],yv[tr])
        out.append((X.index[i],yv[i],m.predict(Xv[i:i+1])[0],m.best_params_['m__alpha'],len(tr)))
    return pd.DataFrame(out,columns=['t','y','f','a','ntr']).set_index('t')
def cell(name,build_k={},oos_k={},sets=('A','B','C')):
    A,B_,Cc,y,days,info=build(**build_k); 
    XA=A.loc[days]; XB=XA.join(B_); XC=XB.join(Cc)
    comp=XC.notna().all(axis=1) if oos_k.pop('common',True) else None
    R={k:oos(X,y,days,comp=comp,**oos_k) for k,X in zip('ABC',(XA,XB,XC)) if k in sets}
    ix=R['A'].index.intersection(R['B'].index); a=R['A'].loc[ix]; b=R['B'].loc[ix]; y_=a.y.values
    r2=lambda f:1-((y_-f)**2).sum()/(y_**2).sum()
    s,p=cw(y_,a.f.values,b.f.values); s2,p2=cw(y_,a.f.values,b.f.values,kern='rect')
    print(name,info['days'],info['missing'],(info['mp'],info['mq']),str(info['last'])[:10],'n=%d %s..%s R2A=%.4f R2B=%.4f CW=%.4f p=%.4f rect p=%.4f'%(len(ix),str(ix[0])[:10],str(ix[-1])[:10],r2(a.f.values),r2(b.f.values),s,p,p2),'alphas',a.a.value_counts().to_dict(),b.a.value_counts().to_dict(),flush=True)
    if 'C' in R and ix.isin(R['C'].index).all():
        c=R['C'].loc[ix]; s,p=cw(y_,b.f.values,c.f.values); print('     R2C=%.4f CW C|B %.4f p=%.4f'%(r2(c.f.values),s,p))
    return R
