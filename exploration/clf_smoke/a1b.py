from a1_qpolicy import *
if __name__=='__main__':
    rng=np.random.default_rng(3); P=[(rng.uniform(0.9,1.2),rng.uniform(0.95,1.05,11),rng.uniform(0.1,0.5,4)) for _ in range(300)]
    for k in (2,3,4,9):
        a,lj,pv=P[k]
        r1=point(a,lj,pv,pv2pq=1,tds=True); r0=point(a,lj,pv,pv2pq=0,tds=True)
        print(k,f"alpha {a:.3f} pv {np.round(pv,2)} slackP {r1['slack_p']:.2f}",
              "| pv2pq=1:",r1['converted'],r1['tds_exit'],round(r1['flat_ddeg'],1),"| pv2pq=0: qviol",r0['qviol'],r0['tds_exit'],round(r0['flat_ddeg'],1))
