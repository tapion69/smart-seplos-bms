"""Pure telemetry calculations; no hardware commands."""
import math
import re

def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

def candidate(name):
    return bool(re.match(r'^(?:SP\d{1,3}B|CSY|BP0\d)', name or '', re.I))

def normalize(raw):
    # Seplos V3 reports enclosure telemetry at top level and cells/sensors in packs.
    packs=raw.get('packs') or []
    single=(raw.get('pack_count',1) in (0,1) and isinstance(packs,(list,tuple)) and len(packs)<=1)
    if single and len(packs)==1 and isinstance(packs[0],dict):
        merged=dict(raw)
        for key in ('cell_voltages','temperature','temp_values','temperatures','temp_count','delta_cell_voltage'):
            if key in packs[0] and (key not in merged or not merged[key]):
                merged[key]=packs[0][key]
        raw=merged
    s = {}
    for key in ('voltage','current','battery_level','battery_health','cycle_charge','design_capacity','total_charge','cycles','temperature','problem_code','balance_current','pack_count','cell_count','runtime','temp_count','heater_current'):
        v = raw.get(key)
        if number(v): s[key] = v
    if not (0 < s.get('voltage', 0) <= 100 and -2000 <= s.get('current', -9999) <= 2000 and 0 <= s.get('battery_level', -1) <= 100):
        raise ValueError('Missing or implausible voltage, current or SOC')
    for key in ('problem','chrg_mosfet','dischrg_mosfet','heater','balancer','battery_charging'):
        if isinstance(raw.get(key), bool): s[key] = raw[key]
    for key in ('cycle_charge','design_capacity','total_charge','cycles','battery_health'):
        if key in s and s[key] < 0: del s[key]
    if isinstance(raw.get('balancer'),int) and not isinstance(raw.get('balancer'),bool):
        s['balancer']=bool(raw['balancer'])
    s['power'] = round(s['voltage'] * s['current'], 2)
    cells = raw.get('cell_voltages')
    if not single: cells=None
    if isinstance(cells, (tuple,list)) and 1 <= len(cells) <= 32 and all(number(v) and 0 < v <= 5 for v in cells):
        s.update({f'cell_{i:02}':round(v,3) for i,v in enumerate(cells,1)})
        s.update(cell_min=min(cells),cell_max=max(cells),cell_min_index=cells.index(min(cells))+1,cell_max_index=cells.index(max(cells))+1,cell_delta=round((max(cells)-min(cells))*1000,1))
    temps = raw.get('temp_values', raw.get('temperatures', raw.get('temperature', [])))
    if not single: temps=[]
    if isinstance(temps,(list,tuple)):
        vals=[]; by_kind={}
        for i,t in enumerate(temps,1):
            v=getattr(t,'value',t)
            if number(v) and -80 <= v <= 150:
                s[f'temp_{i:02}']=v; vals.append(v)
                kind=str(getattr(getattr(t,'kind',None),'name','')).lower()
                if kind in ('ambient','mosfet'): by_kind.setdefault(kind,[]).append(v)
        if vals: s.update(temp_min=min(vals),temp_max=max(vals),temperature=round(sum(vals)/len(vals),2),temp_count=len(vals))
        for kind,values in by_kind.items(): s['temp_'+kind]=max(values)
    if isinstance(raw.get('problems'), (list,tuple)):
        s['alarm_description']='; '.join(str(getattr(p,'text',p)) for p in raw['problems'])[:250] or 'None reported'
    if 'cycle_charge' in s: s['remaining_energy']=round(s['cycle_charge']*s['voltage']/1000,3)
    # Multi-pack responses may include combined totals: never aggregate them.
    s['aggregate_eligible'] = single and (not packs or isinstance(packs[0],dict))
    if s['current'] < -0.1 and 'cycle_charge' in s:
        s['runtime']=round(s['cycle_charge']/(-s['current'])*3600)
    else:
        s.pop('runtime',None)
    return s

def aggregate(samples, expected):
    result={'online_count':len(samples),'expected_count':expected,'complete':False}
    if not samples or len(samples)!=expected or not all(s['aggregate_eligible'] for s in samples): return result
    result['complete']=True
    result.update(voltage=round(sum(s['voltage'] for s in samples)/expected,2),current=round(sum(s['current'] for s in samples),2),power=round(sum(s['power'] for s in samples),2))
    caps=[s.get('design_capacity') for s in samples]
    if all(number(c) and c>0 for c in caps):
        result['battery_level']=round(sum(s['battery_level']*c for s,c in zip(samples,caps))/sum(caps),2)
        result['design_capacity']=sum(caps)
    for key in ('cycle_charge','remaining_energy'):
        if all(key in s for s in samples): result[key]=round(sum(s[key] for s in samples),3)
    if all('problem' in s for s in samples): result['problem']=any(s['problem'] for s in samples)
    elif any(s.get('problem') is True for s in samples): result['problem']=True
    if all('temp_max' in s for s in samples): result['temp_max']=max(s['temp_max'] for s in samples)
    if all('cell_delta' in s for s in samples): result['cell_delta']=max(s['cell_delta'] for s in samples)
    if all('cell_min' in s for s in samples): result['cell_min']=min(s['cell_min'] for s in samples)
    if all('cell_max' in s for s in samples): result['cell_max']=max(s['cell_max'] for s in samples)
    if all('temp_min' in s for s in samples): result['temp_min']=min(s['temp_min'] for s in samples)
    if result['current'] < -0.1 and 'cycle_charge' in result:
        result['runtime']=round(result['cycle_charge']/(-result['current'])*3600)
    return result

def integrate(previous, now, power, max_gap):
    """Integrate W over seconds, splitting a linear sign change at zero."""
    if previous is None: return 0.,0.
    then,p0=previous; dt=now-then
    if not 0<dt<=max_gap: return 0.,0.
    if p0*power>=0:
        e=(p0+power)*dt/7200000
        return max(e,0),max(-e,0)
    t=dt*abs(p0)/(abs(p0)+abs(power))
    a=p0*t/7200000; b=power*(dt-t)/7200000
    return max(a,0)+max(b,0),max(-a,0)+max(-b,0)
