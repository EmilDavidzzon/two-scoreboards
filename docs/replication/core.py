"""Written by the separate Claude session that recalculated the results from the raw files and the registration alone.
Kept as it was, except for the folder: set AUDIT_DATA to one that holds contracts.yaml, panel_series.csv, polymarket/ and yahoo/."""
import json,yaml,os,numpy as np,pandas as pd
B=os.environ.get('AUDIT_DATA','.')+'/'
C=yaml.safe_load(open(B+'contracts.yaml')); CD={c['id']:c for c in C}
H=pd.Timedelta('1h')
def hourly(s):
    r=json.load(open(B+'yahoo/%s_1h.json'%s))['chart']['result'][0]
    t=pd.to_datetime(r['timestamp'],unit='s')
    return pd.Series(r['indicators']['quote'][0]['close'],index=t,dtype=float)
bz,cl=hourly('BZ_F'),hourly('CL_F')
def odds(i):
    d=json.load(open(B+'polymarket/prices/%s_43200.json'%i))['data']
    s=pd.Series([x['price'] for x in d],index=pd.to_datetime([x['timestamp'] for x in d],unit='s'),dtype=float)
    return s[~s.index.duplicated()]
OD={c['id']:odds(c['id']) for c in C}
EXP=[pd.Timestamp(x) for x in ['2026-03-31','2026-04-30','2026-05-29','2026-06-30','2026-07-31','2026-08-28','2026-09-30','2026-10-30']]
ROLL=[(e+pd.Timedelta('19h30min'),e+pd.Timedelta('43h30min')) for e in EXP]
def flags(b=bz,w=cl,pairs='each',thr=.02,log=True):
    """hourly Brent moves between consecutive Brent closes; WTI move over the same window"""
    x=b.dropna()
    if pairs=='common': x=x[w.reindex(x.index).notna()]
    y=w.ffill().reindex(x.index)
    f=(lambda s:np.log(s).diff()) if log else (lambda s:s.pct_change())
    d=pd.DataFrame({'b':f(x),'w':f(y)}); d['lb']=np.log(x).diff(); d['lw']=np.log(y).diff()
    ex=d.b-d.w
    d['flag']=(d.b.abs()>thr)&(ex.abs()>thr)&(np.sign(d.b)==np.sign(ex))
    return d.iloc[1:]
def steps(start='2026-02-03',end='2026-11-25 12:00',b=bz,w=cl,fl=None,jump='drop',roll=True,ew_init=20,ew_skip=True,decay=.94,jumpsum='net',freq='12h'):
    g=pd.date_range(start,end,freq=freq)
    P=b.reindex(g-H); P.index=g; P=P.dropna()
    fl=flags(b,w) if fl is None else fl
    S=pd.DataFrame({'t0':P.index[:-1],'t1':P.index[1:],'ret':np.diff(np.log(P.values))})
    known=fl.index+H  # move of bar s known at s+1h
    F=fl[fl.flag]; kF=F.index+H
    js=[];wt=[]
    for a,z in zip(S.t0,S.t1):
        m=(kF>a)&(kF<=z)
        v=(F.lb-F.lw)[m] if jumpsum=='excess' else F.lb[m]
        js.append(v.abs().sum() if jumpsum=='abs' else v.sum())
        wt.append((F.lw-F.lb)[m].sum())
    S['js']=js; S['adj']=wt
    S['jump']=S.js.abs()>.02
    S['roll']=[any(a<r1 and z>r0 for r0,r1 in ROLL) for a,z in zip(S.t0,S.t1)]
    S['raw']=S.ret
    if jump=='wti': S['ret']=S.ret+S.adj
    bad=pd.Series(False,index=S.index)
    if roll: bad|=S.roll
    if jump=='drop': bad|=S.jump
    S.loc[bad,'ret']=np.nan
    r=S.ret.values; ok=np.flatnonzero(~np.isnan(r))
    var=np.full(len(r),np.nan); v=np.mean(r[ok[:ew_init]]**2)
    for k in range(len(r)):
        if k>ok[ew_init-1]:
            var[k]=v
            if not np.isnan(r[k]): v=decay*v+(1-decay)*r[k]**2
    S['r']=r/np.sqrt(var)
    return S
def panel(S,ids=None,lo=.03,hi=.97,mind=3,s0='2026-03-10',late='2026-08-01',bal=True,wins='pooled',startonly=False,inclusive=True):
    ids=ids or [c['id'] for c in C if c['eligible']]
    S=S[(S.t0>=pd.Timestamp(s0))&S.r.notna()].reset_index(drop=True)
    R=[]
    for i in ids:
        c=CD[i]; p=OD[i]; dl=pd.Timestamp(c['deadline_utc']).tz_localize(None)
        q=p[(p>=lo)&(p<=hi)&((dl-p.index)>=pd.Timedelta(days=mind))]
        a=q.reindex(S.t0).values; z=(p if startonly else q).reindex(S.t1).values
        ok=~np.isnan(a)&~np.isnan(z)
        k=np.flatnonzero(ok)
        l=lambda x:np.log(x/(1-x))
        dd=(dl-S.t0.values[k]).total_seconds()/86400 if False else np.array([(dl-t).total_seconds()/86400 for t in S.t0.iloc[k]])
        R.append(pd.DataFrame({'s':k,'id':i,'pw':int(c['arm']=='portwatch'),'dy':l(z[k])-l(a[k]),'abs':np.abs(l(a[k])),'ld':np.log(dd),'lv':np.log(c['volume_usd'])}))
    D=pd.concat(R,ignore_index=True)
    if wins=='pre': q=D.dy.quantile([.01,.99]).values; D['dy']=D.dy.clip(*q)
    if bal:
        n=D.groupby('s').pw.agg(['min','max']); D=D[D.s.isin(n.index[n['min']!=n['max']])]
    D=D.reset_index(drop=True)
    if wins=='pooled': q=D.dy.quantile([.01,.99]).values; D['dy']=D.dy.clip(*q)
    D['r']=S.r.values[D.s]; D['t0']=S.t0.values[D.s]; D['late']=(D.t0>=pd.Timestamp(late)).astype(float)
    D['w']=1/D.groupby(['s','pw']).id.transform('count')
    return D
def sbidx(T,rng,L=10):
    new=rng.random(T)<1/L; new[0]=True
    st=rng.integers(0,T,T); idx=np.empty(T,int)
    for t in range(T): idx[t]=st[t] if new[t] else (idx[t-1]+1)%T
    return idx
def fit(D,kind='main',n=1999,seed=20261226,L=10,fixmean=True):
    s,us=pd.factorize(D.s,sort=True); T=len(us); i,ui=pd.factorize(D.id)
    w=D.w.values; y=D.dy.values; r=D.r.values; pw=D.pw.values; la=D.late.values
    lateT=pd.Series(la).groupby(s).first().values
    if kind=='main':
        Z=D[['abs','ld','lv']].values; Z=Z-Z.mean(0)
        X=np.column_stack([r*pw,r*pw*la,pw*la,Z[:,:2],r[:,None]*Z,(r*la)[:,None]*Z]); 
    elif kind=='yard': X=r[:,None]
    elif kind=='yardlate': X=np.column_stack([r*(1-la),r*la,la])
    k=X.shape[1]
    A=np.zeros((len(D),k+len(ui)+1)); A[:,:k]=X; A[np.arange(len(D)),k+i]=1; A[:,-1]=y
    if kind=='main':
        W=np.bincount(s,w,T)
        for j in range(A.shape[1]): A[:,j]-=(np.bincount(s,w*A[:,j],T)/W)[s]
    G=np.zeros((T,A.shape[1],A.shape[1]))
    for t in range(T):
        a=A[s==t]; G[t]=(a*w[s==t][:,None]).T@a
    def sol(cnt):
        M=np.tensordot(cnt,G,1); return np.linalg.lstsq(M[:-1,:-1],M[:-1,-1],rcond=1e-10)[0][:k]
    b=sol(np.ones(T)); 
    def th(b,cnt): return np.r_[b[0]+b[1]*(cnt@lateT/cnt.sum()),b] if kind=='main' else b
    e=th(b,np.ones(T))
    out={'T':T,'early':int((lateT==0).sum()),'late':int(lateT.sum()),'N':len(D),'n_id':len(ui),'est':e}
    if n:
        rng=np.random.default_rng(seed); dr=[]
        for _ in range(n):
            cnt=np.bincount(sbidx(T,rng,L),minlength=T).astype(float); bb=sol(cnt)
            dr.append(th(bb,np.ones(T)) if fixmean else th(bb,cnt))
        dr=np.array(dr)-e; 
        out['half']=np.quantile(np.abs(dr),.95,axis=0); out['p2']=(1+(np.abs(dr)>=np.abs(e)).sum(0))/(n+1); out['p1']=(1+(dr>=e).sum(0))/(n+1)
        out['se']=dr.std(0)
    return out
def show(name,o,j=(0,2)):
    print(name,{k:o[k] for k in ['T','early','late','N','n_id']},end=' ')
    for q in j:
        print('| %.4f'%o['est'][q], end='')
        if 'half' in o: print(' [%.4f, %.4f] p2=%.4f p1=%.4f'%(o['est'][q]-o['half'][q],o['est'][q]+o['half'][q],o['p2'][q],o['p1'][q]),end='')
    print()
