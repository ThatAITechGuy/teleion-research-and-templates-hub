"""Small public readback of actual content. No credentials or writes to Teleion."""
from pathlib import Path
import datetime as dt
import json, os, re, time, urllib.parse, html, subprocess
base=Path(__file__).resolve().parent
status_file=base/'state/public-health.json'
rate_file=base/'state/rate-limit.json'
start='https://intel.teleionlabs.com/'
url='i/intel-door-8347c0dda0a0d371cf55-9c886058e8'
queries=['items.json?q=godot&limit=3&sort=newest',url]
def available():
    if rate_file.exists():
        v=json.loads(rate_file.read_text())
        if time.time()<v['at']+int(v.get('delay') or 180):
            raise RuntimeError('Wait for the documented retry interval')
def write(record):
    stage=status_file.with_name('public-health.'+str(os.getpid())+'.new')
    stage.write_text(json.dumps(record,indent=2))
    stage.replace(status_file)
    with (base/'state/checks.jsonl').open('a') as f:print(json.dumps(record),file=f)
def fetch(path):
    available()
    if path not in queries:raise ValueError('Use an approved health probe path')
    r=subprocess.run(['curl','-q','--proto','=https','-sS','--max-time','20','--max-filesize','650000','-w','\n%{http_code}\n%{content_type}',start+path],capture_output=True)
    result=r.stdout.decode('utf8','replace').rsplit('\n',2)
    if len(result)!=3:return None,'unavailable',''
    data,code,mime=result
    if code=='429':
        rate_file.write_text(json.dumps({'at':time.time(),'delay':300}))
        raise RuntimeError('Rate limited. Request deferred.')
    return data if not r.returncode else None,code,mime
def inspect(data,code,mime,index):
    if not data or code!='200':return False,'No readable 200 response'
    if 'Nothing has been placed here yet' in data:return False,'Empty-site placeholder'
    if index==0:
        try:answer=json.loads(data)
        except (TypeError,ValueError):return False,'The catalog did not return JSON'
        if not isinstance(answer,dict) or not isinstance(answer.get('items'),list):return False,'Malformed catalog result'
        if not answer['items']:return False,'No rows for a known populated query'
        valid=any(item.get('id') and 'godot' in json.dumps(item).casefold() for item in answer['items'])
        return valid,'Known query returned '+str(len(answer['items']))+' rows'
    match=re.search(r'<title[^>]*>(.*?)</title>',data,re.S|re.I)
    if not match:return False,'No page title'
    value=html.unescape(match.group(1)).strip()
    return 'retention' in value.casefold() and 'youtube' in value.casefold(),value[:154]
def probe():
    results=[]
    for index,path in enumerate(queries):
        data,code,mime=fetch(path)
        ok,what=inspect(data,code,mime,index)
        results.append({'url':start+path,'code':code,'content_type':mime,'ok':ok,'observation':what})
    good=all(x['ok'] for x in results)
    record={'time':dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds'),'ok':good,'results':results,'message':'Catalog search and sample bit verified.' if good else 'Public check incomplete. Do not send new items until the responses are verified.'}
    write(record)
    return record
def require_catalog():
    available()
    previous=json.loads(status_file.read_text())if status_file.exists() else {}
    how_old=time.time()-status_file.stat().st_mtime if previous else 99999
    if how_old>900:previous=probe()
    if not previous.get('ok'):raise RuntimeError('Public catalog readback unsuccessful. Recheck with python3 catalog_health.py first.')
if __name__=='__main__':print(json.dumps(probe(),indent=2))
