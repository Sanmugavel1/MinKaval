"""Sim 1: 3-D finite-volume DC/50Hz conduction model of an exposed live LT conductor
lying in shallow flood water on a road. Quasi-static (50 Hz -> resistive regime).
Outputs potential at road surface (feet level), step-voltage map, hazard radius, leak current."""
import numpy as np, json, time, sys

def axis(fine_half, d, outer, n_grow, r=1.35):
    core = np.arange(-fine_half, fine_half + 1e-9, d)            # cell faces in core
    faces = list(core)
    w = d; x = core[-1]
    while x < outer:
        w *= r; x += w; faces.append(x)
    right = np.array(faces[len(core):])
    faces = np.concatenate([-right[::-1], core, right])
    return faces

def solve(sig_water_uScm, depth_w=0.2, rho_road=300.0, rho_soil=100.0, V0=230.0, Lbare=0.5, verbose=True):
    fx = axis(6.0, 0.1, 30.0, 0)
    fy = fx.copy()
    # z faces: top=0 (water surface) downward positive
    dz = [0.05]*int(round(depth_w/0.05)) + [0.05, 0.05]   # water, road layer 0.1 m
    w = 0.05
    while sum(dz) < 25: w *= 1.45; dz.append(w)
    fz = np.concatenate([[0], np.cumsum(dz)])
    nwz = int(round(depth_w/0.05))
    dx, dy, dzz = np.diff(fx), np.diff(fy), np.diff(fz)
    nx, ny, nz = len(dx), len(dy), len(dzz)
    sig = np.empty(nz)
    sig[:nwz] = sig_water_uScm * 1e-4          # uS/cm -> S/m
    sig[nwz:nwz+2] = 1/rho_road
    sig[nwz+2:] = 1/rho_soil
    S = np.broadcast_to(sig[None,None,:], (nx,ny,nz))
    DX = dx[:,None,None]; DY = dy[None,:,None]; DZ = dzz[None,None,:]
    # half-cell resistances
    hx = DX/(2*S); hy = DY/(2*S); hz = DZ/(2*S)
    Ax = DY*DZ; Ay = DX*DZ; Az = DX*DY
    Gx = np.broadcast_to(Ax,(nx,ny,nz))[1:] / (hx[1:]+hx[:-1])   # between i,i+1
    Gy = np.broadcast_to(Ay,(nx,ny,nz))[:,1:] / (hy[:,1:]+hy[:,:-1])
    Gz = np.broadcast_to(Az,(nx,ny,nz))[:,:,1:] / (hz[:,:,1:]+hz[:,:,:-1])
    # Dirichlet 0 V at sides/bottom faces
    Gbx0 = np.broadcast_to(Ax,(nx,ny,nz))[0]/hx[0]; Gbx1 = np.broadcast_to(Ax,(nx,ny,nz))[-1]/hx[-1]
    Gby0 = np.broadcast_to(Ay,(nx,ny,nz))[:,0]/hy[:,0]; Gby1 = np.broadcast_to(Ay,(nx,ny,nz))[:,-1]/hy[:,-1]
    Gbz1 = np.broadcast_to(Az,(nx,ny,nz))[:,:,-1]/hz[:,:,-1]
    diag = np.zeros((nx,ny,nz))
    diag[1:] += Gx; diag[:-1] += Gx
    diag[:,1:] += Gy; diag[:,:-1] += Gy
    diag[:,:,1:] += Gz; diag[:,:,:-1] += Gz
    diag[0] += Gbx0; diag[-1] += Gbx1; diag[:,0] += Gby0; diag[:,-1] += Gby1; diag[:,:,-1] += Gbz1
    xc = 0.5*(fx[1:]+fx[:-1]); yc = 0.5*(fy[1:]+fy[:-1]); zc = 0.5*(fz[1:]+fz[:-1])
    # bare conductor: lying on road surface -> bottom water layer, along x
    src = np.zeros((nx,ny,nz), bool)
    ix = np.where(np.abs(xc) <= Lbare/2 + 1e-9)[0]
    iy = np.argmin(np.abs(yc))
    src[ix, iy, nwz-1] = True
    free = ~src
    def Amul(v):
        out = diag*v
        out[1:] -= Gx*v[:-1]; out[:-1] -= Gx*v[1:]
        out[:,1:] -= Gy*v[:,:-1]; out[:,:-1] -= Gy*v[:,1:]
        out[:,:,1:] -= Gz*v[:,:,:-1]; out[:,:,:-1] -= Gz*v[:,:,1:]
        return out
    Vfix = np.where(src, V0, 0.0)
    b = -Amul(Vfix); b[src] = 0
    x = np.zeros_like(diag); Minv = np.where(free, 1/diag, 0)
    r = b.copy(); r[src] = 0
    z = Minv*r; p = z.copy(); rz = np.vdot(r,z); bn = np.linalg.norm(b)
    t0 = time.time()
    for it in range(20000):
        Ap = Amul(p); Ap[src] = 0
        a = rz/np.vdot(p,Ap); x += a*p; r -= a*Ap
        if np.linalg.norm(r) < 1e-7*bn: break
        z = Minv*r; rzn = np.vdot(r,z); p = z + (rzn/rz)*p; rz = rzn
    V = x + Vfix
    # leakage current = net current out of source cells
    Ifull = Amul(V)
    I_leak = Ifull[src].sum()
    if verbose: print(f"sigma={sig_water_uScm} uS/cm: {it} iters {time.time()-t0:.1f}s, I_leak={I_leak:.2f} A")
    feet = V[:,:,nwz-1]          # potential at road surface (feet) level
    return dict(xc=xc, yc=yc, feet=feet, I=I_leak, nwz=nwz, V=V)

def step_profile(res, step=1.0):
    xc, yc, F = res['xc'], res['yc'], res['feet']
    iy0 = np.argmin(np.abs(yc))
    # radial profile perpendicular to wire (y direction), from wire centreline
    prof_y = F[np.argmin(np.abs(xc)), :]
    r = yc[yc >= 0]; v = prof_y[yc >= 0]
    rr = np.linspace(0.05, 12, 600); vv = np.interp(rr, r, v)
    st = vv - np.interp(rr+step, r, v)
    return rr, vv, st

if __name__ == "__main__":
    out = {}
    import pickle
    for s in [50, 200, 1000]:
        res = solve(s)
        rr, vv, st = step_profile(res)
        def rad(th):
            idx = np.where(st >= th)[0]
            return float(rr[idx[-1]]) if len(idx) else 0.0
        out[s] = dict(I=float(res['I']), r50=rad(50), r25=rad(25), r12=rad(12), rr=rr.tolist(), vv=vv.tolist(), st=st.tolist())
        print({k: round(v,2) for k,v in out[s].items() if not isinstance(v,list)})
        if s == 200:
            pickle.dump(dict(xc=res['xc'], yc=res['yc'], feet=res['feet']), open('field200.pkl','wb'))
    json.dump(out, open('sim1_results.json','w'))
