import asyncio, json, logging, os, re, signal, ssl, time
from pathlib import Path
from urllib.request import Request, urlopen
from datetime import datetime
from bleak import BleakScanner
from aiobmsble.utils import identify
import paho.mqtt.client as mqtt
from metrics import candidate, normalize, aggregate, integrate
from recovery import Recovery, scan_due
from slots import select_devices, display_name
from advanced import FIELDS as EXTRA_FIELDS, ExtendedV3, V3, telemetry, flatten_limits, info_fields
from bleak_retry_connector import close_stale_connections_by_address

LOG=logging.getLogger('smart_seplos')
DATA=Path('/data')
ROOT='smart_seplos'
FIELDS={
 'voltage':('Voltage','V','voltage'), 'current':('Current','A','current'), 'power':('Power','W','power'),
 'battery_level':('SOC','%','battery'), 'battery_health':('SOH','%',None),
 'cycle_charge':('Remaining capacity','Ah',None), 'design_capacity':('Design capacity','Ah',None),
 'total_charge':('Lifetime discharged charge','Ah',None), 'cycles':('Cycles',None,None),
 'temperature':('Temperature','°C','temperature'), 'temp_min':('Minimum temperature','°C','temperature'), 'temp_max':('Maximum temperature','°C','temperature'),
 'cell_min':('Minimum cell voltage','V','voltage'), 'cell_max':('Maximum cell voltage','V','voltage'), 'cell_min_index':('Minimum cell index',None,None), 'cell_max_index':('Maximum cell index',None,None), 'cell_delta':('Cell delta','mV','voltage'),
 'remaining_energy':('Estimated remaining energy','kWh','energy'), 'alarm_description':('Alarm description',None,None), 'problem_code':('Problem code',None,None), 'balance_current':('Balance current','A','current'), 'pack_count':('Reported pack count',None,None), 'cell_count':('Cell count',None,None),
 'temp_count':('Temperature sensors',None,None), 'temp_mosfet':('MOSFET temperature','°C','temperature'), 'temp_ambient':('Ambient temperature','°C','temperature'), 'runtime':('Estimated remaining runtime','s','duration'), 'heater_current':('Heater current','A','current'),
 'rssi':('Bluetooth RSSI','dBm','signal_strength'), 'last_seen':('Last successful read',None,'timestamp'), 'online_count':('Online batteries',None,None), 'expected_count':('Expected batteries',None,None),
 'energy_charge':('Charged energy total','kWh','energy'), 'energy_discharge':('Discharged energy total','kWh','energy')}
FIELDS.update(EXTRA_FIELDS)
BINARY={'problem':'BMS problem','chrg_mosfet':'Charge MOSFET','dischrg_mosfet':'Discharge MOSFET','heater':'Heater','balancer':'Balancer','battery_charging':'Charging','complete':'Global data complete'}

def broker(o):
    if o['mqtt_mode']=='manual':
        if not o['mqtt_host']: raise ValueError('Set mqtt_host in manual mode')
        return o['mqtt_host'],o['mqtt_port'],o['mqtt_username'],o['mqtt_password'],o['mqtt_tls']
    req=Request('http://supervisor/services/mqtt',headers={'Authorization':'Bearer '+os.environ['SUPERVISOR_TOKEN']})
    with urlopen(req,timeout=10) as r: d=json.load(r)['data']
    return d['host'],d['port'],d.get('username'),d.get('password'),bool(d.get('ssl',False))

class Publisher:
    def __init__(self,o):
        host,port,user,pw,tls=broker(o)
        self.client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='smart_seplos_bms')
        self.client.will_set(ROOT+'/status','offline',qos=1,retain=True)
        if user: self.client.username_pw_set(user,pw)
        if tls: self.client.tls_set_context(ssl.create_default_context())
        self.keys={'global'}
        def connected(c,u,f,rc,p):
            if rc==0:
                for key in tuple(self.keys): c.publish(f'{ROOT}/{key}/availability','offline',qos=1,retain=True)
                c.publish(ROOT+'/status','online',qos=1,retain=True)
            else: LOG.error('MQTT connection refused: %s',rc)
        self.client.on_connect=connected
        self.client.connect_async(host,port,60); self.client.loop_start()
    def send(self,topic,payload): self.client.publish(topic,payload,qos=1,retain=True)
    def status(self,key,value):
        self.keys.add(key)
        if self.client.is_connected(): self.send(f'{ROOT}/{key}/availability',value)
    def publish(self,key,name,state,global_device=False):
        self.keys.add(key)
        if not self.client.is_connected(): return
        base=f'{ROOT}/{key}'
        for field in state:
            spec=FIELDS.get(field)
            binary=field in BINARY
            if field.startswith('cell_') and field[5:].isdigit(): spec=(f'Cell {field[5:]}','V','voltage')
            if field.startswith('temp_') and field[5:].isdigit(): spec=(f'Temperature {field[5:]}','°C','temperature')
            if not spec and not binary: continue
            component='binary_sensor' if binary else 'sensor'
            conf={'name':BINARY[field] if binary else spec[0], 'unique_id':f'smart_seplos_{key}_{field}', 'state_topic':base+'/state', 'value_template': '{{ value_json.'+field+' }}', 'availability_mode':'all', 'availability':[{'topic':ROOT+'/status'},{'topic':base+'/availability'}], 'device':{'identifiers':['smart_seplos_'+key],'name':name,'manufacturer':'Seplos','model':'BLE telemetry' if not global_device else 'Parallel battery monitor'}}
            if global_device and field not in ('complete','online_count','expected_count'):
                conf['availability'].append({'topic':base+'/state','value_template':'{{ "online" if value_json.complete else "offline" }}'})
            # Keep per-field availability separate so missing data is not reported as zero.
            conf['availability'].append({'topic':base+'/state','value_template':'{{ "online" if value_json.'+field+' is defined else "offline" }}'})
            if field.startswith(('setting_','bms_info_','bms_')): conf['entity_category']='diagnostic'
            if binary:
                conf.update(payload_on='True',payload_off='False')
                if field=='problem': conf['device_class']='problem'
            else:
                if spec[1]: conf['unit_of_measurement']=spec[1]
                if spec[2]: conf['device_class']=spec[2]
                if field in ('energy_charge','energy_discharge'): conf['state_class']='total_increasing'
                elif spec[1] and field not in ('remaining_energy','total_charge') and not field.startswith('setting_'): conf['state_class']='measurement'
                elif field=='remaining_energy': conf['state_class']='measurement'
                if field=='total_charge': conf['state_class']='total_increasing'
                if field.startswith('cell_') and (field[5:].isdigit() or field in ('cell_min','cell_max')): conf['suggested_display_precision']=3
                if field in ('voltage','current'): conf['suggested_display_precision']=2
            self.send(f'homeassistant/{component}/smart_seplos_{key}_{field}/config',json.dumps(conf))
        self.send(base+'/state',json.dumps(state,allow_nan=False)); self.status(key,'online')
    def close(self):
        if self.client.is_connected():
            msg=self.client.publish(ROOT+'/status','offline',qos=1,retain=True); msg.wait_for_publish(timeout=3)
        self.client.disconnect(); self.client.loop_stop()

def read_json(path,default):
    try: return json.loads(path.read_text())
    except FileNotFoundError: return default

def save_json(path,value):
    tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(value,allow_nan=False)); os.replace(tmp,path)

async def run(o,stop):
    remembered=read_json(DATA/'devices.json',{})
    known,names,allowed,strict=select_devices(o,remembered)
    counters=read_json(DATA/'energy.json',{}); previous={}; latest={}
    parameter_cache={}; parameter_attempt={}
    parameter_interval=o.get('parameters_interval_seconds') or 3600
    read_parameters=o.get('read_bms_parameters') is not False
    p=Publisher(o)
    # Excluded devices retain their identity/history, but must be offline.
    for mac in set(remembered)|set(known):
        p.status(mac.replace(':','').lower(),'offline')
    LOG.info('BLE selection mode=%s expected=%s', 'manual MAC filter' if strict else 'automatic discovery',list(known))
    for mac,label in names.items(): LOG.info('Configured battery: %s = %s',label,mac)
    health={mac:Recovery() for mac in known}
    cached={}; last_scan=None
    normal_scan=o.get('rescan_seconds') or 180; missing_scan=o.get('missing_rescan_seconds') or 30
    recover_enabled=o.get('recover_stale_connections') is True
    recover_after=o.get('stale_connection_after_seconds') or 180
    LOG.info('BLE scan normal=%ss missing=%ss targeted recovery=%s after=%ss',normal_scan,missing_scan,recover_enabled,recover_after)
    for m in known: p.status(m.replace(':','').lower(),'offline')
    try:
        while not stop.is_set():
            started=time.monotonic()
            try:
                missing=any(mac not in cached or health[mac].failures for mac in known)
                if scan_due(last_scan,started,normal_scan,missing_scan,missing):
                    last_scan=started
                    async with asyncio.timeout(o['scan_interval']+10):
                        found=await BleakScanner.discover(timeout=o['scan_interval'],return_adv=True,adapter=o['bluetooth_adapter'])
                    observed={device.address.upper():(device,adv) for device,adv in found.values()}
                    scanned_at=time.monotonic()
                    for mac in known:
                        h=health.setdefault(mac,Recovery())
                        was_missing=h.missing_since is not None
                        h.scan(mac in observed,scanned_at)
                        if not was_missing and h.missing_since is not None:
                            LOG.warning('%s absent from BLE scan; slot retained',mac)
                        elif was_missing and h.missing_since is None:
                            LOG.info('%s advertising again',mac)
                    cached={mac:(device,adv) for mac,(device,adv) in observed.items()
                            if (not strict or mac in allowed) and
                            (mac in known or (o['auto_discover'] and candidate(adv.local_name or device.name)))}
                # Poll observed devices independently. Prefer healthy packs first.
                for mac,(device,adv) in sorted(cached.items(),key=lambda item:health.setdefault(item[0],Recovery()).failures):
                    if stop.is_set(): break
                    name=adv.local_name or device.name or ''
                    h=health.setdefault(mac,Recovery())
                    if not h.due(time.monotonic()): continue
                    h.last_attempt=time.monotonic()
                    try:
                        classes=await identify(adv,device.address)
                        cls=next((c for c in classes if 'seplos' in c.__module__.lower()),None)
                        if cls is None:
                            LOG.warning('%s %s: no Seplos protocol matched',mac,name); continue
                        if cls is V3: cls=ExtendedV3
                        async with asyncio.timeout(30):
                            async with cls(ble_device=device) as bms:
                                raw=await bms.update()
                                direct=telemetry(bms,raw)
                        s=normalize(raw); now=time.monotonic(); known[mac]=name or mac; h.success(now)
                        s.update(direct)
                        if read_parameters: s.update(parameter_cache.get(mac,{}))
                        s['rssi']=adv.rssi; s['last_seen']=datetime.now().astimezone().isoformat()
                        if s['aggregate_eligible']:
                            ch,dis=integrate(previous.get(mac),now,s['power'],o['stale_after']); previous[mac]=(now,s['power'])
                            c=counters.setdefault(mac,[0.,0.]); c[0]+=ch; c[1]+=dis
                            s.update(energy_charge=round(c[0],6),energy_discharge=round(c[1],6))
                            save_json(DATA/'energy.json',counters)
                        else: previous.pop(mac,None)
                        latest[mac]=(now,s); remembered.update(known); save_json(DATA/'devices.json',remembered)
                        p.publish(mac.replace(':','').lower(),display_name(mac,known,names),s)
                        LOG.info('%s %s: %.2f V %.2f A SOC %.1f%% RSSI %s pack_count=%s',mac,name,s['voltage'],s['current'],s['battery_level'],adv.rssi,s.get('pack_count'))
                        # Separate, infrequent read; an unsupported parameter must never invalidate telemetry.
                        if read_parameters and (mac not in parameter_attempt or now-parameter_attempt[mac]>=parameter_interval):
                            parameter_attempt[mac]=now
                            extra={}
                            try:
                                async with asyncio.timeout(18):
                                    async with cls(ble_device=device) as bms:
                                        try:
                                            async with asyncio.timeout(10):
                                                limits=await bms.limits()
                                                extra.update(getattr(bms,'extra_settings',{}))
                                                extra.update(flatten_limits(limits))
                                        except Exception as e:
                                            LOG.warning('%s parameter read unavailable: %s: %s',mac,type(e).__name__,e)
                                        try:
                                            async with asyncio.timeout(4):
                                                extra.update(info_fields(await bms.device_info(raw=True)))
                                        except Exception as e:
                                            LOG.debug('%s device information unavailable: %s',mac,e)
                            except Exception as e:
                                LOG.warning('%s optional diagnostics connection: %s: %s',mac,type(e).__name__,e)
                            if extra:
                                extra['bms_parameters_read_at']=datetime.now().astimezone().isoformat()
                            # Drop previous fields that were not refreshed rather than present stale settings.
                            for field in parameter_cache.get(mac,{}): s.pop(field,None)
                            parameter_cache[mac]=extra
                            s.update(extra)
                            p.publish(mac.replace(':','').lower(),display_name(mac,known,names),s)
                            LOG.info('%s BMS diagnostic fields=%d',mac,len(extra))
                        LOG.debug('Decoded sample fields: %s',sorted(raw))
                        LOG.debug('%s nested packs=%s; published cells=%s temperatures=%s eligible=%s',mac,
                                  [sorted(pack) for pack in (raw.get('packs') or []) if isinstance(pack,dict)],
                                  sum(k.startswith('cell_') and k[5:].isdigit() for k in s),
                                  s.get('temp_count'),s['aggregate_eligible'])
                    except Exception as e:
                        h.failures+=1; h.last_attempt=time.monotonic()
                        previous.pop(mac,None); latest.pop(mac,None); p.status(mac.replace(':','').lower(),'offline')
                        LOG.warning('%s %s read failed: %s: %s',mac,name,type(e).__name__,e)
            except Exception: LOG.exception('BLE scan failed')
            for mac in known:
                if stop.is_set(): break
                h=health[mac]; now=time.monotonic()
                if h.recover(now,recover_enabled,recover_after):
                    h.last_cleanup=now
                    LOG.warning('%s absent and unreadable: targeted stale BLE disconnect',mac)
                    try:
                        async with asyncio.timeout(12):
                            await close_stale_connections_by_address(mac)
                    except Exception as e:
                        LOG.warning('%s targeted BLE recovery failed: %s: %s',mac,type(e).__name__,e)
            fresh=[]; now=time.monotonic()
            for mac in known:
                if mac in latest and now-latest[mac][0]<=o['stale_after']:
                    fresh.append(latest[mac][1]); p.publish(mac.replace(':','').lower(),display_name(mac,known,names),latest[mac][1])
                else:
                    latest.pop(mac,None); previous.pop(mac,None); p.status(mac.replace(':','').lower(),'offline')
            p.publish('global','Smart Seplos Global',aggregate(fresh,len(known)),True)
            try: await asyncio.wait_for(stop.wait(),timeout=max(1,o['poll_interval']-(time.monotonic()-started)))
            except TimeoutError: pass
    finally: p.close()

async def main():
    o=json.loads((DATA/'options.json').read_text()); logging.basicConfig(level=o['log_level'].upper(),format='%(asctime)s %(levelname)s %(message)s')
    for noisy in ('bleak','dbus_fast','bleak_retry_connector'):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    stop=asyncio.Event(); loop=asyncio.get_running_loop()
    for sig in (signal.SIGTERM,signal.SIGINT): loop.add_signal_handler(sig,stop.set)
    await run(o,stop)

if __name__=='__main__': asyncio.run(main())
