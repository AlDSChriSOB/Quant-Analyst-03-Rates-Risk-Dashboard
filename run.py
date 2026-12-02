"""Rate scenario dashboard using official Treasury par curve—not zero rates."""
import argparse,bisect,math
from pathlib import Path
from common import TREASURY,TREASURY_PAGE,market,rows,write,dump,provenance,number,yields,chart,dashboard,evidence_table
HERE=Path(__file__).resolve().parent
DAY='2024-12-31'
TENORS=[.5,1,2,3,5,7,10,20,30]
COLUMNS=['6 Mo','1 Yr','2 Yr','3 Yr','5 Yr','7 Yr','10 Yr','20 Yr','30 Yr']
POSITIONS=[('Bond A (demo)',2.,.04125,2_000_000),('Bond B (demo)',5.,.04,3_000_000),('Bond C (demo short)',10.,.046,-1_000_000)]
SCENARIOS={'Parallel +100 bp':[100]*9,'Parallel −100 bp':[-100]*9,
           'Steepener short −50 / long +75 bp':[-50,-50,-35,-20,0,20,35,55,75],
           'Flattener short +75 / long −50 bp':[75,70,55,40,20,10,-10,-35,-50]}

def interpolate(ts,ys,t):
    i=bisect.bisect_left(ts,t)
    if i==0:return ys[0]
    if i==len(ts):raise ValueError('No extrapolation')
    return ys[i-1]+(ys[i]-ys[i-1])*(t-ts[i-1])/(ts[i]-ts[i-1])

def bootstrap(par):
    if len(par)!=len(TENORS) or any(not math.isfinite(x) or not -.10<x<.20 for x in par):raise ValueError('Unexpected par inputs')
    discount=[]
    for step in range(1,61):
        c=interpolate(TENORS,par,step/2)/2
        d=(1-c*sum(discount))/(1+c)
        if not 0<d<2:raise ValueError('Non-positive or implausible discount factor')
        discount.append(d)
    return discount

def price(p,discount):
    _,m,c,face=p;k=int(m*2)
    if not 1<=k<=len(discount) or 2*m!=k:raise ValueError('Cash flows must be on the semiannual grid')
    return face*(discount[k-1]+c/2*sum(discount[:k]))

def shift(par,bp):
    if len(bp)!=len(par):raise ValueError('Scenario tenor count mismatch')
    return [a+b/10000 for a,b in zip(par,bp)]

def risk(par):
    current=bootstrap(par);base=[price(p,current) for p in POSITIONS]
    shock=lambda bp:[price(p,bootstrap(shift(par,bp))) for p in POSITIONS]
    up,down=shock([1]*9),shock([-1]*9)
    dv01=[(b-a)/2 for a,b in zip(up,down)]
    key={}
    for j,t in enumerate(TENORS):
        bp=[int(i==j) for i in range(len(TENORS))]
        key[t]=(sum(shock([-v for v in bp]))-sum(shock(bp)))/2
    basepv=sum(base)
    scen=[]
    for name,bp in SCENARIOS.items():
        values=shock(bp)
        pnl=sum(values)-basepv
        l=-sum(key[t]*x for t,x in zip(TENORS,bp))
        scen.append(dict(scenario=name,shocked_pv_usd=round(sum(values),2),fully_repriced_pnl_usd=round(pnl,2),
                         keyrate_linear_pnl_usd=round(l,2),nonlinear_residual_usd=round(pnl-l,2)))
    instruments=[dict(position=p[0],maturity_years=p[1],coupon_percent=round(100*p[2],5),signed_face_usd=p[3],pv_usd=round(b,2),parallel_dv01_usd=round(d,2)) for p,b,d in zip(POSITIONS,base,dv01)]
    nodes=[dict(year=t,published_par_percent=round(100*c,5),derived_discount_factor=round(current[int(t*2)-1],9),
                implied_semiannual_zero_percent=round(200*(current[int(t*2)-1]**(-1/(2*t))-1),5),
                keyrate_dv01_usd=round(key[t],3)) for t,c in zip(TENORS,par)]
    return instruments,nodes,scen,basepv,sum(dv01),sum(key.values())

def build():
    all_=list(rows((HERE/'source.csv').read_bytes()))
    if not all_ or len(all_)!=1 or all_[0]['date']!=DAY:raise ValueError('Valuation date did not match frozen data')
    par=[number(all_[0][k])/100 for k in COLUMNS]
    ins,node,scen,pv,dv,keys=risk(par)
    write(HERE/'positions.csv',ins);write(HERE/'curve_and_key_rate.csv',node);write(HERE/'scenarios.csv',scen)
    stats=dict(valuation_date=DAY,net_present_value_usd=round(pv,2),parallel_dv01_usd=round(dv,4),sum_keyrate_dv01_usd=round(keys,4),
               keyrate_parallel_residual_usd=round(keys-dv,6),scenario_results=scen,positions_are_demo=True)
    dump(HERE/'results.json',stats)
    dashboard(HERE/'index.html','Rates risk: DV01 and full repricing',f'Frozen demonstration book priced from official U.S. Treasury par rates observed {DAY}. All positions are fictional.',
              [('Modelled net PV',f'${pv:,.0f}'),('Parallel DV01 (USD loss per +1 bp)',f'${dv:,.2f}'),('Sum of key-rate DV01s',f'${keys:,.2f}')],
              [('scenario','Scenario'),('shocked_pv_usd','PV (USD)'),('fully_repriced_pnl_usd','Fully repriced P&L'),('keyrate_linear_pnl_usd','Linear key-rate P&L'),('nonlinear_residual_usd','Difference')],scen,
              ['Linearly interpolate published par yields to semiannual maturities; solve the par-price equation for discount factors. The implied spot curve is independently derived, not an official Treasury series.',
               'Positive DV01 denotes value loss for a one-basis-point rise. Central bumps rebootstrap the par curve; all specified scenarios reprice full future cash flows.',
               'Curve graphic shows the labeled key tenors at equally spaced x positions (not a time-scaled axis). No accrued interest, settlement, carry, liquidity, independent curve quotes or live trade certification.',
               'See curve_and_key_rate.csv and positions.csv for tenor and instrument attribution.'],TREASURY_PAGE,'scenarios.csv',
              chart('Published par and derived spot at 0.5 / 1 / 2 / 3 / 5 / 7 / 10 / 20 / 30 years (%)',[('Par',[n['published_par_percent'] for n in node]),('Implied zero',[n['implied_semiannual_zero_percent'] for n in node])])+evidence_table('Key-rate curve', [('year','Years'),('published_par_percent','Par yield %'),('implied_semiannual_zero_percent','Derived zero yield %'),('keyrate_dv01_usd','Key-rate DV01 (USD)')],node,'curve_and_key_rate.csv'))
    print(stats)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--refresh',action='store_true');p.add_argument('--source');a=p.parse_args()
    if a.refresh:
        b=market(a.source,TREASURY);write(HERE/'source.csv',yields(b,COLUMNS,DAY,DAY));provenance(HERE/'provenance.json',TREASURY,b,'Select published nominal par yields at nine tenors, 2024-12-31. No live dealer, futures, swaps, or individual security pricing data.')
    build()
