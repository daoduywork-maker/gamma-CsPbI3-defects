import numpy as np, itertools, sys
from ase.io import read
G=read(sys.argv[1],format='vasp'); D=read(sys.argv[2],format='vasp'); NMAX=int(sys.argv[3])
Lg=G.cell.array; Ld=D.cell.array
def hnf(n):
    out=[]
    for a in range(1,n+1):
        if n%a: continue
        for c in range(1,n//a+1):
            if (n//a)%c: continue
            f=n//a//c
            for b in range(c):
                for d in range(f):
                    for e in range(f):
                        out.append(np.array([[a,0,0],[b,c,0],[d,e,f]]))
    return out
R=np.arange(-2,3)
U=np.array(list(itertools.product(R,repeat=9))).reshape(-1,3,3)
U=U[np.round(np.linalg.det(U)).astype(int)==1]
res=[]
for n in range(1,NMAX+1):
    Hs=hnf(n)
    for Hg in Hs:
        Ag=Hg@Lg
        A=np.einsum('nij,jk->nik',U,Ag)
        for Hd in Hs:
            B=Hd@Ld
            Ft=np.linalg.solve(A,np.broadcast_to(B,A.shape))
            C=np.einsum('nij,nkj->nik',Ft,Ft)
            lam=np.sqrt(np.clip(np.linalg.eigvalsh(C),0,None))
            sc=((lam-1)**2).sum(1); k=sc.argmin()
            res.append((sc[k],n,Hg.tolist(),Hd.tolist(),(U[k]).tolist(),np.round(lam[k]-1,3).tolist()))
res.sort(key=lambda r:r[0])
seen=set()
for r in res:
    key=(r[1],tuple(sorted(r[5])))
    if key in seen: continue
    seen.add(key); print('n=%d atoms=%d score=%.4f stretches=%s Hg=%s Hd=%s U=%s'%(r[1],20*r[1],r[0],r[5],r[2],r[3],r[4]))
    if len(seen)>=12: break
import json; json.dump(res[:200],open('lat_cands.json','w'))
