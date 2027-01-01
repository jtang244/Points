import re, json, html, sys
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
import subprocess

source = 'https://frequentmiler.com/current-point-transfer-bonuses/'
page = Path(sys.argv[1]).read_text() if len(sys.argv)>1 else subprocess.check_output(["curl","-fsSL","--max-time","40",source]).decode()
def clean(cell):
    visible = re.sub(r'<p[^>]*display:\s*none.*?</p>', '', cell)
    return html.unescape(re.sub('<[^>]+>', '', visible)).strip()

def date(s):
    return datetime.strptime(s,'%m/%d/%y').date().isoformat()

offers = {}
for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>',page,re.S|re.I):
    cells = re.findall(r'<td\b[^>]*>(.*?)</td>',row,re.S|re.I)
    if len(cells)!=5 or clean(cells[0]) not in ('Bilt','Chase Ultimate Rewards'): continue
    issuer, partner, details, start, end = map(clean,cells)
    rates = re.findall(r'(\d+(?:\.\d+)?)\s*%',details)
    rate = max(map(float,rates))
    link = re.search("""href=['"](https://frequentmiler.com/[^'"]+)""",cells[2])
    start,end = date(start),date(end)
    if start>end: print('Reversed dates',details,start,end); continue
    offers[issuer,partner,start] = dict(bank=issuer.split()[0],partner=partner,start=start,end=end,
        bonus=rate,variable='up to' in details.lower() or len(rates)>1,
        targeted='targeted' in details.lower(),url=html.unescape(link[1]) if link else source)
if len(offers)<120: raise ValueError('Incomplete archive')
print(len(offers),max(x['bonus'] for x in offers.values() if x['bank']=='Chase'))
today = datetime.now(ZoneInfo('America/New_York')).date().isoformat()
data = json.dumps(list(offers.values()),indent=1).replace('<',r'\u003c')
Path('site').mkdir(exist_ok=True)
Path('site/index.html').write_text(Path('template.html').read_text().replace('CHECKED',today).replace('OFFERS',data,1))
