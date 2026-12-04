import numpy as np, sys, os
from ase.io import read, write
from scipy.optimize import minimize
src=sys.argv[1]; dst=sys.argv[2]; N=len([f for f in os.listdir(src) if f.endswith('.vasp')])
imgs=[read('%s/%02d.vasp'%(src,k)) for k in range(N)]
def dvec(f,L):
    d=f[None,:,:]-f[:,None,:]; d-=np.round(d); return d@L
n=len(imgs[0]); iu=np.triu_indices(n,1)
d0=np.linalg.norm(dvec(imgs[0].get_scaled_positions(),imgs[0].cell.array),axis=2)[iu]
d1=np.linalg.norm(dvec(imgs[-1].get_scaled_positions(),imgs[-1].cell.array),axis=2)[iu]
os.makedirs(dst,exist_ok=True)
for k,at in enumerate(imgs):
    x=k/(N-1); L=at.cell.array; tgt=(1-x)*d0+x*d1
    if 0<k<N-1:
        def obj(v):
            f=v.reshape(-1,3); r=dvec(f,L); d=np.linalg.norm(r,axis=2)
            dd=d[iu]; w=1/dd**4; E=(w*(dd-tgt)**2).sum()
            # gradient
            g=np.zeros((n,n)); coef=(2*w*(dd-tgt) - 4*w/dd*(dd-tgt)**2)/dd
            g[iu]=coef; g=g+g.T
            gr=-(g[:,:,None]*r).sum(1)   # dE/dr_i
            return E,(gr@L.T).ravel()
        res=minimize(obj,at.get_scaled_positions().ravel(),jac=True,method='L-BFGS-B',options={'maxiter':5000})
        at.set_scaled_positions(res.x.reshape(-1,3)%1.0)
    d=at.get_all_distances(mic=True); np.fill_diagonal(d,99)
    write('%s/%02d.vasp'%(dst,k),at,format='vasp',direct=True,sort=False)
    print('image %02d closest %.2f A'%(k,d.min()))
