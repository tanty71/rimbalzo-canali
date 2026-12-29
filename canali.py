#!/usr/bin/env python3
"""Rigenera l'elenco canali. Uso: canali.py italy.md it.m3u canali_extra.json channels.js canali.json
italy.md  = github.com/Free-TV/IPTV  lists/italy.md        (elenco principale)
it.m3u    = github.com/iptv-org/iptv streams/it.m3u        (integra quello che manca)
canali_extra.json = canali aggiunti a mano da noi: vincono su tutto
canali_en.json = canali in inglese, scelti a mano: stanno a parte ("x") cosi' le versioni dell'app fino alla 1.7 li ignorano"""
import os
import re,sys,json,datetime
from urllib.parse import urlparse
src=open(sys.argv[1],encoding='utf8').read()
BAD=('d3k8wzt41aflvx.cloudfront.net','netplus.ch','youtube.com','twitch.tv','dailymotion.com')  # copie non dell'emittente o pagine
RP='https://www.raiplay.it/dirette/'; MI='https://mediasetinfinity.mediaset.it/'; DP='https://www.discoveryplus.com/it'
RAI={'Rai 1':'rai1','Rai 2':'rai2','Rai 3':'rai3','Rai 4':'rai4','Rai 5':'rai5','Rai Movie':'raimovie','Rai Premium':'raipremium','Rai Gulp':'raigulp','Rai YoYo':'raiyoyo','Rai News 24':'rainews24','Rai Storia':'raistoria','Rai Scuola':'raiscuola','Rai Sport':'raisport'}
MED={'Rete 4','Canale 5','Italia 1','20 Mediaset','Iris','27 Twentyseven','La 5','Cine34','Focus','Top Crime','BOING','Cartoonito','Italia 2','TGCOM 24','Mediaset Extra'}
WEB={'TV8':'https://www.tv8.it/streaming','Cielo':'https://www.cielotv.it/streaming','Sky TG24':'https://tg24.sky.it/diretta','La7':'https://www.la7.it/dirette-tv','TV 2000':'https://www.tv2000.it/live/'}
MUS=('radio','rtl','r101','deejay','rds','rai radio')
NAME={'BOING':'Boing','20 Mediaset':'20','27 Twentyseven':'27','TGCOM 24':'TGCOM24','TV 2000':'TV2000','La 5':'La5','HGTV – Home & Garden Tv':'HGTV','RadioItaliaTV':'Radio Italia TV','Radio24-IlSole24OreTV':'Radio 24 TV','Rai Radio 2 Visual Radio':'Rai Radio 2'}
out=[];seen=set();sec=''
for l in src.split('\n'):
    h=re.match(r'<h2>(.*?)</h2>',l)
    if h: sec=h.group(1); continue
    if sec not in('National DVB-T','Satellite','Regional DVB-T'): continue
    m=re.match(r'\|\s*(\d+)\s*\|\s*(.+?)\s*\|\s*\[>\]\((\S+?)\)\s*\|',l)
    if not m: continue
    n,raw,url=int(m[1]),m[2],m[3]
    name=re.sub(r'\s*[ⒼⓈⓎ]','',raw).strip()
    sky=name in('TV8','Cielo','Sky TG24')
    if not sky and any(b in url for b in BAD): continue
    if name in seen: continue
    seen.add(name)
    if sec=='Regional DVB-T': g='loc'; n=0
    elif name in RAI: g='rai'
    elif name in MED: g='med'
    elif 'aurora.enhanced.live' in url: g='wbd'
    elif name.lower().startswith(MUS) or name in('Virgin Radio TV',): g='mus'
    else: g='naz'
    c={'n':n,'t':NAME.get(name,name),'g':g}
    if not sky: c['u']=url                       # Sky: indirizzi firmati, si usa la pagina ufficiale
    lg=re.search(r'<img[^>]*src="(https://[^"]+)"',l)
    if lg: c['l']=lg.group(1)                    # logo: solo l'indirizzo, l'immagine non sta nell'APK
    p=RP+RAI[name] if name in RAI else WEB.get(name) or (MI if name in MED else DP if g=='wbd' else None)
    if p: c['p']=p
    out.append(c)
# ---- seconda fonte: solo canali che mancano, esclusi quelli a pagamento e i ripetitori non dell'emittente
NOHOST=BAD+('team-tv.co','ranapkz.site','pages.dev','giatvcdn.com','d15umi5iaezxgx.cloudfront.net','squirrel.cdn.plenitas.pro')
PAY=re.compile(r'^(sky |caccia|pesca e|dea kids|cartoon net|comedy|nick|mtv|milan tv|inter tv|boing plus|discovery|horse|nautical|lazio style|la7|mediaset italia|rai italia|rai world|rai sport 2|italiana$|twentyseven|passione lotto|a2i|class tv)',re.I)
GR={'Bike Channel':('naz',259),'ACI Sport TV':('naz',0),'Adnkronos':('naz',0),'Radio Radicale TV':('mus',0),'Romantica TV':('mus',0),'Euro Indie Music Chart TV':('mus',0),'Juwelo Italia':('naz',0),'Paci Contemporary Channel':('naz',0),'Sportitalia 24':('naz',0),'Sportitalia Motori':('naz',0),'Peer TV South Tyrol':('loc',0),'Wedding TV':('naz',0),'Telemontecarlo':('naz',0)}
REN={'Peer TV South Tyrol':'Peer TV (inglese)','GRP VERATV':'GRP Vera TV','teleMonteneve':'TeleMonteneve','FM ITALIA':'FM Italia','tv9 Telemaremma':'TV9 Telemaremma','70-80 TV':'70-80 TV','Rai 3 Trentino-Alto Adige Trento':'Rai 3 Trentino','Rai 3 Trentino-Alto Adige Bolzano':'Rai 3 Alto Adige','Rai Sudtirol':'Rai Südtirol','Rai 3 Friuli Venezia Giulia':'Rai 3 Friuli V.G.','Rai 3 BIS FJK':'Rai 3 BIS'}
# provati il 28/12/2026 da una rete italiana: non rispondono o non verificabili
DROP={'Adnkronos','Wedding TV','D Television','Gold TV Sat','Televallo','TV7 Meteo','TV7 Triveneta','TVR Sicilia','Sportitalia 24','Sportitalia Motori','Radio Radicale TV','Antenna Tre Veneto','MediterraniaTV','Tele Sondrio News','TeleFormula','Video Rola','Radio Iglesias','Super J TV Teramo','Telegranda','teleMonteneve','Visual Radio'}
GR.update({'Sportitalia':('naz',0),'7 Gold':('naz',0)})
import unicodedata
def key(x): return re.sub(r'tele|tv|hd|channel|canale|radio|italia$','',re.sub(r'[^a-z0-9]','',unicodedata.normalize('NFD',x.lower()))) or re.sub(r'[^a-z0-9]','',x.lower())
extra=json.load(open(sys.argv[3],encoding='utf8'))
ex={key(c['t']) for c in extra}   # {"t":"Nome","togli":true} = canale da escludere
out=[c for c in out if key(c['t']) not in ex]+[c for c in extra if not c.get('togli')]
have={key(c['t']) for c in out}|ex; urls={c.get('u','').split('?')[0] for c in out}; agg=[]
for b in open(sys.argv[2],encoding='utf8').read().split('#EXTINF:')[1:]:
    r=b.split('\n'); u=next((x.strip() for x in r[1:] if x.startswith('http')),''); h=urlparse(u).hostname or ''
    t=re.sub(r'\s*[\(\[].*','',r[0].split(',',1)[1]).strip(); t=re.sub(r' HD$','',t)
    if not u or re.fullmatch(r'[\d.]+',h) or any(x in u for x in NOHOST) or PAY.match(t) or t in DROP or key(t) in have or u.split('?')[0] in urls: continue
    have.add(key(t)); urls.add(u.split('?')[0])
    g,n=GR.get(t,('rai',0) if t.startswith('Rai ') else ('mus',0) if t.startswith(('RTL','Radio','Kiss')) else ('loc',0))
    out.append({'n':n,'t':REN.get(t,t),'g':g,'u':u}); agg.append(REN.get(t,t))
if len(sys.argv)>6: json.dump(agg,open(sys.argv[6],'w',encoding='utf8'))
print('aggiunti dalla seconda fonte:',len(agg),', '.join(agg))
o={'rai':0,'med':1,'wbd':2,'naz':3,'mus':4,'loc':5}
out.sort(key=lambda c:(o[c['g']],c['n'] or 9999,c['t'].lower()))
v=int(datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d%H%M'))
en=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'canali_en.json'),encoding='utf8'))
ge=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'guida_id.json'),encoding='utf8'))   # guida TV: s = codice Sky, m = codice Mediaset
wc=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'webcam.json'),encoding='utf8'))   # webcam: solo dirette YouTube (y), a = canale; r = radio di sottofondo
json.dump({'v':v,'c':out,'x':en,'e':ge,'w':wc},open(sys.argv[5],'w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))   # va sul sito: aggiorna i canali senza una nuova versione
open(sys.argv[4],'w',encoding='utf8').write('var CHANNELS_V=%d;\nvar CHANNELS=[\n'%v+',\n'.join(json.dumps(c,ensure_ascii=False,separators=(',',':')) for c in out)+'\n];\nvar CHANNELS_X='+json.dumps(en,ensure_ascii=False,separators=(',',':'))+';\nvar GUIDE_IDS='+json.dumps(ge,ensure_ascii=False,separators=(',',':'))+';\nvar WEBCAMS='+json.dumps(wc,ensure_ascii=False,separators=(',',':'))+';\n')
import collections;print(len(out),collections.Counter(c['g'] for c in out))
