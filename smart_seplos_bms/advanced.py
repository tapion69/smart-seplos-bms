"""Read-only register decoding for Seplos V3, aiobmsble 1.0.0b6.
Register reference: syssi/esphome-seplos-bms docs/XZH BMS Modbus-RTU Protocol.md.
No write function codes, estimates or synthetic measurements.
"""
import math
from aiobmsble.bms.seplos_bms import BMS as V3
from aiobmsble.exceptions import BMSDataError

# address, stable key, unit, multiplier, signed, offset.
EIA=[
 (0x2006,'reported_total_capacity','Ah',.01,False,0),
 (0x2008,'reported_lifetime_discharge','Ah',10,False,0),
 (0x200c,'online_pack_flags',None,1,False,0),
 (0x200e,'protected_pack_flags',None,1,False,0),
 (0x2010,'recommended_max_discharge_current','A',.1,False,0),
 (0x2012,'recommended_max_charge_current','A',.1,False,0),
 (0x2014,'recommended_upper_voltage','V',.1,False,0),
 (0x2015,'recommended_lower_voltage','V',.1,False,0),
]
EIB=[
 (0x2100,'reported_cell_max','V',.001,False,0),
 (0x2101,'reported_cell_min','V',.001,False,0),
 (0x2102,'reported_cell_max_id',None,1,False,0),
 (0x2103,'reported_cell_min_id',None,1,False,0),
 (0x2104,'reported_pack_max_voltage','V',.01,False,0),
 (0x2105,'reported_pack_min_voltage','V',.01,False,0),
 (0x2106,'reported_pack_max_voltage_id',None,1,False,0),
 (0x2107,'reported_pack_min_voltage_id',None,1,False,0),
 (0x2108,'reported_cell_max_temperature','°C',.1,False,-273.1),
 (0x2109,'reported_cell_min_temperature','°C',.1,False,-273.1),
 (0x210a,'reported_cell_avg_temperature','°C',.1,False,-273.1),
 (0x210b,'reported_cell_max_temperature_id',None,1,False,0),
 (0x210c,'reported_cell_min_temperature_id',None,1,False,0),
 (0x210d,'reported_mosfet_max_temperature','°C',.1,False,-273.1),
 (0x210e,'reported_mosfet_min_temperature','°C',.1,False,-273.1),
 (0x210f,'reported_mosfet_avg_temperature','°C',.1,False,-273.1),
 (0x2110,'reported_mosfet_max_temperature_id',None,1,True,0),
 (0x2111,'reported_mosfet_min_temperature_id',None,1,True,0),
 (0x2112,'reported_pack_max_soc','%',.1,False,0),
 (0x2113,'reported_pack_min_soc','%',.1,False,0),
 (0x2114,'reported_pack_max_cycles',None,1,False,0),
 (0x2115,'reported_pack_max_soh','%',.1,False,0),
]
SPA=[]
def add(start, keys, unit, scale=1, signed=False, offset=0):
    for i,key in enumerate(keys.split()):
        SPA.append((start+i,'setting_'+key,unit,scale,signed,offset))
add(0x1300,'ntc_count cell_count',None)
add(0x1302,'pack_high_alarm_release pack_high_alarm pack_ovp_release pack_ovp_trip pack_low_alarm_release pack_low_alarm pack_uvp_release pack_uvp_trip','V',.01)
add(0x130a,'cell_high_alarm_release cell_high_alarm cell_ovp_release cell_ovp_trip cell_low_alarm_release cell_low_alarm cell_uvp_release cell_uvp_trip cell_uv_fault cell_diff_protection','V',.001)
add(0x1315,'charge_high_release','A')
add(0x1316,'charge_high_alarm','A',signed=True)
add(0x1317,'charge_ocp_trip','A')
add(0x1318,'charge_ocp_delay','s',.1)
add(0x1319,'charge_secondary_ocp','A',signed=True)
add(0x131a,'charge_secondary_delay','ms',signed=True)
add(0x131b,'discharge_low_release discharge_low_alarm','A',signed=True)
add(0x131d,'discharge_ocp_trip','A',signed=True)
add(0x131e,'discharge_ocp_delay','s',.1)
add(0x131f,'discharge_secondary_ocp','A',signed=True)
add(0x1320,'discharge_secondary_delay','ms',signed=True)
add(0x1321,'short_circuit_trip','A')
add(0x1322,'short_circuit_delay','µs')
add(0x1323,'overcurrent_recovery_delay','s',.1)
add(0x1324,'overcurrent_lock_count',None,signed=True)
add(0x1325,'charge_limit_switch_delay','s',.1)
add(0x1326,'pulse_current','A')
add(0x1327,'pulse_duration','s',.1)
add(0x132b,'precharge_short_percent precharge_stop_percent precharge_fault_percent','%',.1)
add(0x132e,'precharge_timeout','s')
add(0x132f,'charge_high_temp_alarm_release charge_high_temp_alarm charge_otp_release charge_otp_trip charge_low_temp_alarm_release charge_low_temp_alarm charge_utp_release charge_utp_trip discharge_high_temp_alarm_release discharge_high_temp_alarm discharge_otp_release discharge_otp_trip discharge_low_temp_alarm_release discharge_low_temp_alarm discharge_utp_release discharge_utp_trip ambient_high_alarm_release ambient_high_alarm ambient_otp_release ambient_otp_trip ambient_low_alarm_release ambient_low_alarm ambient_utp_release ambient_utp_trip mosfet_high_alarm_release mosfet_high_alarm mosfet_otp_release mosfet_otp_trip heating_stop heating_start balance_high_temp_prohibit balance_low_temp_prohibit','°C',.1,offset=-273.1)
add(0x134f,'static_balance_time','h')
add(0x1350,'balance_start_voltage balance_start_delta balance_stop_delta','V',.001)
add(0x1353,'soc_full_release soc_low_release soc_low_alarm soc_under_release soc_under_protection','%',.1)
add(0x1358,'rated_capacity total_capacity residual_capacity','Ah',.01)
add(0x135b,'standby_sleep_time','h')
add(0x135c,'output_delay','s',.1)
add(0x135d,'output_interval','min')
add(0x135e,'pcs_output_count compensation_position_1',None)
add(0x1360,'compensation_resistance_1','mΩ')
add(0x1361,'compensation_position_2',None)
add(0x1362,'compensation_resistance_2','mΩ')
add(0x1363,'cell_diff_alarm cell_diff_alarm_release','V',.001)
add(0x1365,'pcs_charge_voltage','V',.01)
add(0x1366,'pcs_charge_current pcs_discharge_current','A')

DEV={'V':'voltage','A':'current','°C':'temperature','Ah':None,'%':None,'s':'duration','ms':'duration','µs':None,'h':'duration','min':'duration','mΩ':None}
FIELDS={k:(k.replace('_',' ').capitalize(),u,DEV.get(u)) for _,k,u,_,_,_ in EIA+EIB+SPA}
# These are source register IDs, not cell numbers inferred from them.
INFO_KEYS=('manufacturer','model','model_id','name','serial_number','fw_version','sw_version','hw_version')
FIELDS.update({f'bms_info_{k}':(f'BMS {k.replace("_"," ")}',None,None) for k in INFO_KEYS})
FIELDS.update({'bms_problem_details':('BMS problem details',None,None),'bms_event_bytes':('BMS event bytes',None,None),'bms_parameters_read_at':('BMS parameters read at',None,'timestamp')})

def payload(frame, registers):
    if not frame or len(frame)!=registers*2+5 or frame[1]!=4 or frame[2]!=registers*2:
        return None
    return frame[3:-2]

def decode(data, base, table, long_until=None):
    if data is None: return {}
    result={}
    for address,key,unit,scale,signed,offset in table:
        pos=(address-base)*2
        size=4 if long_until is not None and address<long_until else 2
        if pos<0 or pos+size>len(data): continue
        chunk=data[pos:pos+size]
        if size==4: chunk=chunk[2:]+chunk[:2] # Seplos low word first
        raw=int.from_bytes(chunk,'big',signed=signed)
        # 0xffff / 0xffffffff commonly signals unavailable unsigned registers.
        if not signed and raw==(1<<(size*8))-1: continue
        v=round(raw*scale+offset,4)
        if unit=='°C' and not -80<=v<=150: continue
        if unit=='%' and not 0<=v<=100: continue
        if key=='setting_discharge_ocp_trip': v=abs(v) # protection magnitude per library
        result[key]=v
    return result

def telemetry(bms, raw):
    result={}
    if isinstance(bms,V3):
        msg=bms._msg
        result.update(decode(payload(msg.get(bms._EIA_LEN),bms._EIA_LEN),0x2000,EIA,0x2014))
        result.update(decode(payload(msg.get(bms._EIB_LEN),bms._EIB_LEN),0x2100,EIB))
        event=msg.get(bms._EIC_LEN)
        if event and len(event)==15 and event[1]==1 and event[2]==10:
            result['bms_event_bytes']=event[3:-2].hex().upper()
    if isinstance(raw.get('problems'),(list,tuple)):
        result['bms_problem_details']='; '.join(str(p) for p in raw['problems'])[:250] or 'None reported'
    return result

class ExtendedV3(V3):
    """Reuse the pinned library's CRC-validated SPA reads and expose more registers."""
    async def _fetch_limits(self):
        buf=bytearray()
        self.extra_settings={}
        for start in V3._SPA_BLOCKS:
            self._msg.pop(V3._SPA_LEN,None)
            await self._await_msg(V3._cmd(0,4,start,V3._SPA_LEN))
            block=payload(self._msg.pop(V3._SPA_LEN,None),V3._SPA_LEN)
            if block is None: raise BMSDataError
            buf.extend(block)
        self.extra_settings=decode(buf,0x1300,SPA)
        return V3._decode_limits(V3._LIMIT_FIELDS,bytes(buf))

def flatten_limits(limits):
    # For V2 and other supported Seplos versions, only publish explicitly returned thresholds.
    result={}
    for key,threshold in limits.items():
        name=str(key)
        if name not in ('cell_ovp','cell_uvp','pack_ovp','pack_uvp','charge_ocp','discharge_ocp','charge_otp','charge_utp','discharge_otp','discharge_utp','fet_otp','fet_utp'): continue
        if name.startswith('fet_'): name='mosfet_'+name[4:]
        for field in ('trip','release','delay'):
            value=getattr(threshold,field,None)
            if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(value):
                result['setting_'+name+'_'+field]=value
    return result

for name in ('cell_ovp','cell_uvp','pack_ovp','pack_uvp','charge_ocp','discharge_ocp','charge_otp','charge_utp','discharge_otp','discharge_utp','mosfet_otp','mosfet_utp'):
    unit='V' if name.startswith(('cell_','pack_')) else 'A' if name.endswith('_ocp') else '°C'
    for field in ('trip','release','delay'):
        u='s' if field=='delay' else unit
        FIELDS.setdefault('setting_'+name+'_'+field,(f'{name.replace("_"," ")} {field}',u,DEV.get(u)))

def info_fields(info):
    return {'bms_info_'+k:v.strip()[:250] for k,v in info.items() if k in INFO_KEYS and isinstance(v,str) and v.strip()}
