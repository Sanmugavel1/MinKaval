"""Sim 2: physics-based synthetic probe signals -> features -> tiny neural net (numpy).
Classes: 0 REAL conductive leakage, 1 GHOST capacitive pickup, 2 NOISE/interference (no hazard).
Each window: 200 ms @ 2 kS/s per channel (ADS1256 muxed, ~4 kS/s total). First 100 ms open-circuit (high-Z), last 100 ms with 1 kOhm load-test shunt
switched across probe pair 1-2 (LoZ principle used by electricians to reject 'ghost' voltages)."""
import numpy as np, json
rng = np.random.default_rng(7)
fs, T = 2000, 0.2; n = int(fs*T); t = np.arange(n)/fs; half = n//2
RL = 1000.0
def grid_wave(amp, ph, h3, h5, f0):
    w = 2*np.pi*f0
    return amp*(np.sin(w*t+ph) + h3*np.sin(3*w*t+3*ph+rng.uniform(-.3,.3)) + h5*np.sin(5*w*t+5*ph+rng.uniform(-.3,.3)))
def make(cls):
    f0 = 50 + rng.normal(0, 0.05)
    noise = rng.uniform(0.002, 0.03)                       # V rms front-end + environment
    if cls == 0:   # conductive leakage through water: low source resistance
        A = 10**rng.uniform(np.log10(0.03), np.log10(60))  # V per probe pair (0.03 V .. 60 V)
        Rs = 10**rng.uniform(np.log10(30), np.log10(3000))                          # Thevenin R of water path, ohm
        k = rng.uniform(1.1, 3.5)                          # radial fall-off: pair nearer source sees more
        h3, h5 = rng.uniform(.01,.05), rng.uniform(.01,.04)
        ph = rng.uniform(0, 2*np.pi)
        v12 = grid_wave(A, ph, h3, h5, f0); v23 = grid_wave(A/k, ph + rng.normal(0,.05), h3, h5, f0)
        v12[half:] *= RL/(RL+Rs)
    elif cls == 1: # capacitive / induced pickup on probe leads: very high source impedance
        A = 10**rng.uniform(np.log10(0.03), np.log10(60))
        C = 10**rng.uniform(-11, -8.0)                      # 10 pF .. 10 nF coupling
        Zc = 1/(2*np.pi*50*C)
        boost = rng.uniform(1, 3)                          # capacitive path may boost harmonics
        h3, h5 = boost*rng.uniform(.01,.05), boost*rng.uniform(.01,.04)
        ph = rng.uniform(0, 2*np.pi)
        v12 = grid_wave(A, ph, h3, h5, f0)
        same = rng.random() < .5                           # half the time both leads couple to the same line
        v23 = grid_wave(A*rng.uniform(.3, 1.5), ph + (rng.normal(0,.05) if same else rng.uniform(-1.5, 1.5)), h3, h5, f0)
        v12[half:] *= RL/abs(RL + 1/(1j*2*np.pi*50*C))
    else:          # interference: impulses (lightning/switching), galvanic DC, off-frequency hum, small 50 Hz
        v12 = rng.uniform(-0.8, 0.8)*np.ones(n); v23 = rng.uniform(-0.8, 0.8)*np.ones(n)
        if rng.random() < .6:
            for _ in range(rng.integers(1,6)):
                i0 = rng.integers(0, n-8); amp = 10**rng.uniform(-1, 1.7)
                pulse = amp*np.exp(-np.arange(8)/rng.uniform(0.5,2))
                v12[i0:i0+8] += pulse; v23[i0:i0+8] += pulse*rng.uniform(.2,1)
        if rng.random() < .5:
            fo = rng.choice([25, 100, 150, 300, 413, 700]) + rng.normal(0,1)
            a = 10**rng.uniform(-2, 0.5)
            v12 += a*np.sin(2*np.pi*fo*t); v23 += a*rng.uniform(.3,1)*np.sin(2*np.pi*fo*t+1)
        a50 = 10**rng.uniform(-2.5, -0.5)
        v12 += grid_wave(a50, rng.uniform(0,6.3), .02, .02, f0)
        v23 += grid_wave(a50*rng.uniform(.3,2), rng.uniform(0,6.3), .02, .02, f0)
    v12 += rng.normal(0, noise, n); v23 += rng.normal(0, noise, n)
    return v12, v23
def tone(x, f):
    m = len(x); tt = np.arange(m)/fs
    return 2*np.abs(np.sum(x*np.exp(-2j*np.pi*f*tt)))/m, np.angle(np.sum(x*np.exp(-2j*np.pi*f*tt)))
def feats(v12, v23):
    o, l = v12[:half], v12[half:]
    a_o, p_o = tone(o, 50); a_l, _ = tone(l, 50)
    a23, p23 = tone(v23[:half], 50)
    h3 = tone(o,150)[0]/(a_o+1e-6); h5 = tone(o,250)[0]/(a_o+1e-6)
    rms = np.sqrt(np.mean(o**2)) + 1e-9
    load_ratio = a_l/(a_o+1e-6)
    dphi = np.abs(np.angle(np.exp(1j*(p_o-p23))))
    frac50 = (a_o/np.sqrt(2))/rms                         # share of energy at 50 Hz
    crest = np.max(np.abs(o - o.mean()))/ (np.std(o)+1e-9)
    return np.array([np.log10(a_o+1e-4), np.log10(a23+1e-4), load_ratio, h3, h5, dphi,
                     np.log10((a_o+1e-4)/(a23+1e-4)), frac50, crest, np.abs(o.mean())])
FEAT = ["log V50 pair1-2","log V50 pair2-3","load-test ratio","3rd harmonic","5th harmonic",
        "phase diff 12/23","log gradient ratio","50 Hz energy share","crest factor","DC offset"]
N = 3000
X, y, amp = [], [], []
for c in range(3):
    for _ in range(N):
        a, b = make(c); X.append(feats(a, b)); y.append(c)
X = np.array(X); y = np.array(y)

def train_mlp(Xtr, ytr, H=16, ep=400, lr=0.05, seed=0):
    r = np.random.default_rng(seed)
    mu, sd = Xtr.mean(0), Xtr.std(0)+1e-9; Z = (Xtr-mu)/sd
    W1 = r.normal(0, .5, (Z.shape[1], H)); b1 = np.zeros(H); W2 = r.normal(0, .5, (H, 3)); b2 = np.zeros(3)
    Y = np.eye(3)[ytr]
    for e in range(ep):
        idx = r.permutation(len(Z))
        for s in range(0, len(Z), 256):
            j = idx[s:s+256]; h = np.tanh(Z[j]@W1+b1); o = h@W2+b2
            p = np.exp(o-o.max(1,keepdims=True)); p /= p.sum(1,keepdims=True)
            g = (p-Y[j])/len(j); gW2 = h.T@g; gb2 = g.sum(0); gh = g@W2.T*(1-h**2)
            W2 -= lr*gW2; b2 -= lr*gb2; W1 -= lr*(Z[j].T@gh); b1 -= lr*gh.sum(0)
    return lambda Xq: np.argmax(np.tanh(((Xq-mu)/sd)@W1+b1)@W2+b2, 1), (W1.size+b1.size+W2.size+b2.size)

def cv(cols, k=5):
    idx = rng.permutation(len(y)); folds = np.array_split(idx, k); cm = np.zeros((3,3), int)
    for i in range(k):
        te = folds[i]; tr = np.concatenate([folds[j] for j in range(k) if j != i])
        f, npar = train_mlp(X[tr][:,cols], y[tr]); pr = f(X[te][:,cols])
        for a, b in zip(y[te], pr): cm[a, b] += 1
    return cm, npar
allc = list(range(10))
cm_full, npar = cv(allc)
cm_noload, _ = cv([c for c in allc if c != 2])
def thr_cm(th):
    pred = np.where(X[:,0] > np.log10(th+1e-4), 0, 2)   # alarm (=REAL) if 50 Hz > threshold
    cm = np.zeros((3,3), int)
    for a, b in zip(y, pred): cm[a, b] += 1
    return cm
cm_ampOnly = thr_cm(0.1)
acc = lambda cm: float(np.trace(cm)/cm.sum())
# hazard-relevant metrics (REAL is the positive class)
def rates(cm):
    tp = cm[0,0]; fn = cm[0,1:].sum(); fp = cm[1:,0].sum(); tn = cm[1:,1:].sum()
    return dict(recall_real=float(tp/(tp+fn)), false_alarm=float(fp/(fp+tn)))
# recall on dangerous leaks (> 12 V on 1 m pair) in full model is reported via amplitude subset
res = dict(n_per_class=N, params=int(npar), acc_full=acc(cm_full), acc_noload=acc(cm_noload), acc_amp=acc(cm_ampOnly),
           cm_full=cm_full.tolist(), cm_noload=cm_noload.tolist(), cm_amp=cm_ampOnly.tolist(),
           rates_full=rates(cm_full), rates_noload=rates(cm_noload), rates_amp=rates(cm_ampOnly), features=FEAT)
json.dump(res, open('sim2_results.json','w'), indent=1)
print(json.dumps({k:v for k,v in res.items() if k!='features'}, indent=1))
# save example waveforms for figure
ex = {}
for c in range(3):
    rng = np.random.default_rng(100+c)
    a, b = make(c); ex[c] = a.tolist()
json.dump(ex, open('sim2_examples.json','w'))
