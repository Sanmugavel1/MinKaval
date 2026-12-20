"""Sim 3: which pillar box / pole is leaking?  4 nodes on a 60 m street, 8 candidate assets.
Each node reports its local 1 m step-gradient magnitude. Forward model = radial step profile from Sim 1.
Estimator assumes 200 uS/cm profile shape but truth uses 50/200/1000 (model mismatch) + 15 % noise.
Sim 4: LoRa (865-867 MHz) time-on-air + Okumura-Hata link budget; node energy budget."""
import numpy as np, json
rng = np.random.default_rng(3)
S1 = json.load(open('sim1_results.json'))
prof = {int(k): (np.array(v['rr']), np.array(v['st'])) for k, v in S1.items()}
def g(r, s):
    rr, st = prof[s]; r = np.clip(r, rr[0], 30)
    # extend beyond 12 m with ~1/r^2 tail fitted at the end
    out = np.interp(r, rr, st); far = r > rr[-1]
    out[far] = st[-1]*(rr[-1]/r[far])**2
    return out
nodes = np.array([[0, 0], [20, 7], [40, 0], [60, 7]], float)         # x along street, y across (m)
assets = np.array([[0,0.8],[10,7],[20,6.2],[28,0],[40,0.8],[48,7],[60,6.2],[52,0]], float)  # pillar boxes / poles
names = [f"A{i+1}" for i in range(len(assets))]
grid = np.stack(np.meshgrid(np.linspace(-5,65,141), np.linspace(-2,9,45)), -1).reshape(-1,2)
def locate(meas, s_assumed=200):
    best = None
    for p in grid:
        d = np.linalg.norm(nodes-p, axis=1); m = np.log(g(d, s_assumed)+1e-9)
        lm = np.log(meas+1e-9); c = np.mean(lm-m)                     # unknown source strength
        e = np.sum((lm-m-c)**2)
        if best is None or e < best[0]: best = (e, p)
    return best[1]
errs, hit, trials = [], 0, 1500
for _ in range(trials):
    k = rng.integers(len(assets)); src = assets[k] + rng.normal(0, .5, 2)  # leak near an asset
    s_true = rng.choice([50, 200, 1000]); scale = 10**rng.uniform(-0.5, 0.3)
    d = np.linalg.norm(nodes-src, axis=1)
    meas = g(d, s_true)*scale*np.exp(rng.normal(0, .15, len(nodes))) + np.abs(rng.normal(0, .003, len(nodes)))
    est = locate(meas)
    errs.append(np.linalg.norm(est-src)); hit += int(np.argmin(np.linalg.norm(assets-est, axis=1)) == k)
errs = np.array(errs)
loc = dict(trials=trials, median_err=float(np.median(errs)), p90_err=float(np.percentile(errs,90)),
           asset_hit=float(hit/trials), errs=errs.tolist(), nodes=nodes.tolist(), assets=assets.tolist())
print({k:v for k,v in loc.items() if k not in ('errs','nodes','assets')})

# ---- LoRa time on air (Semtech SX127x formula), BW 125 kHz, CR 4/5, preamble 8, explicit header, CRC on
def toa(PL, SF, BW=125e3, CR=1, npre=8, H=0, DE=None):
    Ts = 2**SF/BW; DE = (1 if Ts > 16e-3 else 0) if DE is None else DE
    n = 8 + max(np.ceil((8*PL - 4*SF + 28 + 16 - 20*H)/(4*(SF-2*DE)))*(CR+4), 0)
    return (npre + 4.25)*Ts + n*Ts
sens = {7:-123, 8:-126, 9:-129, 10:-132, 11:-134.5, 12:-137}       # SX1276 @125 kHz (datasheet)
def hata(d_km, f=866, hb=15, hm=2.5):
    a = (1.1*np.log10(f)-0.7)*hm - (1.56*np.log10(f)-0.8)
    return 69.55 + 26.16*np.log10(f) - 13.82*np.log10(hb) - a + (44.9-6.55*np.log10(hb))*np.log10(d_km)
Ptx, Gt, Gr, cable, margin = 14, 2, 3, 1, 10                          # dBm, dBi, dBi, dB, dB (flood/rain/fade)
link = []
for SF in range(7, 13):
    budget = Ptx + Gt + Gr - cable - sens[SF] - margin
    d = 10**((budget - hata(1))/(44.9-6.55*np.log10(15)))
    link.append(dict(SF=SF, toa_ms=round(toa(24, SF)*1e3, 1), sens=sens[SF], range_km=round(float(d), 2)))
for l in link: print(l)
# ---- energy budget (2 x 18650 in parallel, 3.7 V 6.4 Ah = 23.7 Wh, 80 % usable)
E = 23.7*0.8
# standby: ESP32-S3-WROOM-1 deep sleep ~8 uA, low-Iq LDO ~2 uA, RFM95W sleep ~0.2 uA, front-end/ADC/beacon power-gated off,
# float switch passive; hourly 1 s heartbeat at ~120 mA incl. LoRa TX
standby_uA = 8 + 2 + 0.2
heartbeat_uA_avg = 120e3*1/3600
standby_mW = 3.7*(standby_uA + heartbeat_uA_avg)/1000
armed_mW = 3.3*0.09*1000 + 25                                         # flood-armed: CPU+ADC ~90 mA + front-end 25 mW
alarm_mW = (12*0.35*1000*0.5)/0.85 + 2000*0.3                        # beacon 12 V 350 mA 50 % duty via 85 % boost + 2 W audio 30 %
energy = dict(E_Wh=E, standby_mW=round(standby_mW,3), hours_armed_no_sun=round(E*1000/armed_mW,1),
              hours_alarm_no_sun=round(E*1000/(alarm_mW + armed_mW),1), solar_Wh_day=round(6*4*0.6,1))
print(energy)
json.dump(dict(loc=loc, link=link, energy=energy), open('sim3_results.json','w'))
