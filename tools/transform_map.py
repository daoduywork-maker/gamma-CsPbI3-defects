import numpy as np, itertools, sys
from ase.io import read, write
from ase import Atoms
from ase.build import make_supercell
from scipy.optimize import linear_sum_assignment
from scipy.linalg import polar
G0=read(sys.argv[1],format='vasp'); D0=read(sys.argv[2],format='vasp'); NMAX=int(sys.argv[3]); SMAX=float(sys.argv[4])
def hnf(n):
    out=[]
    for a in range(1,n+1):
        if n%a: continue
        for c in range(1,n//a+1):
            if (n//a)%c: continue
            f=n//a//c
            for b in range(c):
                for d in range(f):
                    for e in range(f): out.append(np.array([[a,0,0],[b,c,0],[d,e,f]]))
    return out
R=np.arange(-2,3); U=np.array(list(itertools.product(R,repeat=9))).reshape(-1,3,3); U=U[np.round(np.linalg.det(U)).astype(int)==1]
def assign(fg,fd,sg,sd,L,t):
    f=(fg+t)%1.0; perm=np.zeros(len(f),int); vec=np.zeros_like(f)
    for el in ('Cs','Pb','I'):
        ig=np.where(sg==el)[0]; idd=np.where(sd==el)[0]
        dd=fd[idd][None]-f[ig][:,None,:]; dd-=np.round(dd)
        dist=np.linalg.norm(dd@L,axis=2); r,c=linear_sum_assignment(dist**2)
        perm[ig[r]]=idd[c]; vec[ig[r]]=dd[r,c]
    return perm,vec
best=None
for n in range(1,NMAX+1):
    for Hg in hnf(n):
        G=make_supercell(G0,Hg); sg=np.array(G.get_chemical_symbols())
        for Hd in hnf(n):
            D=make_supercell(D0,Hd); sd=np.array(D.get_chemical_symbols()); fd=D.get_scaled_positions(); Ld=D.cell.array
            A=np.einsum('nij,jk->nik',U,G.cell.array)
            Ft=np.linalg.solve(A,np.broadcast_to(Ld,A.shape)); C=np.einsum('nij,nkj->nik',Ft,Ft)
            lam=np.sqrt(np.clip(np.linalg.eigvalsh(C),0,None)); sc=((lam-1)**2).sum(1)
            for k in np.where(sc<SMAX)[0]:
                Ak=A[k]; fg=G.positions@np.linalg.inv(Ak)
                # stretch-only frame: delta cell expressed as A @ S (rotation removed)
                F=np.linalg.solve(Ak,Ld).T        # Ld^T = F Ak^T
                Rr,S=polar(F)                     # F = R S
                Lmid=(Ak@ (np.eye(3)+0.5*(S-np.eye(3))).T)   # metric for displacement at mid-path
                for jd in np.where(sd=='Pb')[0]:
                    t=fd[jd]-fg[np.where(sg=='Pb')[0][0]]
                    for it in range(6):
                        perm,vec=assign(fg,fd,sg,sd,Lmid,t)
                        t=t+vec.mean(0)
                    perm,vec=assign(fg,fd,sg,sd,Lmid,t)
                    disp=np.linalg.norm(vec@Lmid,axis=1); rms=np.sqrt((disp**2).mean())
                    if best is None or rms<best[0]:
                        best=(rms,disp.max(),n,Hg,Hd,U[k],np.round(lam[k]-1,3),perm,t,fg,fd,sg,Ak,S)
            print('n',n,'Hg',Hg.tolist(),'Hd',Hd.tolist(),'best so far rms %.2f max %.2f'%(best[0],best[1]) if best else '',flush=True) if False else None
rms,mx,n,Hg,Hd,Uk,st,perm,t,fg,fd,sg,Ak,S=best
print('BEST atoms %d rms %.2f A max %.2f A stretches %s Hg=%s Hd=%s U=%s'%(20*n,rms,mx,st,Hg.tolist(),Hd.tolist(),Uk.tolist()))
f0=(fg+t); f1=f0+(lambda d: d-np.round(d))(fd[perm]-(f0%1.0))
import os; os.makedirs('path2',exist_ok=True)
N=8
for k in range(N+2):
    x=k/(N+1); cell=Ak@(np.eye(3)+x*(S-np.eye(3))).T; fr=(1-x)*f0+x*f1
    at=Atoms(sg,scaled_positions=fr%1.0,cell=cell,pbc=True)
    o=np.argsort([{'Cs':0,'Pb':1,'I':2}[s] for s in sg],kind='stable'); at=at[o]
    d=at.get_all_distances(mic=True); np.fill_diagonal(d,99)
    write('path2/%02d.vasp'%k,at,format='vasp',direct=True,sort=False)
    print('image %02d V/f.u. %.1f closest %.2f A'%(k,at.get_volume()/(len(at)/5),d.min()))
