#!/usr/bin/env python3
"""Aggiornamento notturno dell'elenco canali di Rimbalzo TV (lo lancia GitHub, vedi .github/workflows/notte.yml).
Scarica le due fonti, rigenera l'elenco con canali.py e lo confronta con quello pubblicato:
- indirizzo cambiato: accettato, se il nuovo non risulta morto;
- canale sparito dalle fonti: resta ancora 7 notti, poi esce;
- canale o indirizzo su un server mai visto: NON entra da solo, finisce in da_approvare.md;
- canali in inglese (canali_en.json): elenco scelto a mano; se uno risulta morto per 3 notti si toglie finche' non torna;
- troppe differenze o canali principali mancanti: ci si ferma e l'elenco di ieri resta com'e'."""
import json,re,subprocess,sys,urllib.request,urllib.error,socket,datetime,os
from urllib.parse import urlparse
FONTI={'italy.md':'https://raw.githubusercontent.com/Free-TV/IPTV/master/lists/italy.md','it.m3u':'https://raw.githubusercontent.com/iptv-org/iptv/master/streams/it.m3u'}
PRINCIPALI={'Rai 1','Rai 2','Rai 3','Rete 4','Canale 5','Italia 1','La7','TV8','Nove'}
COMUNI=('cloudfront.net','akamaized.net','amagi.tv','azureedge.net','b-cdn.net','fastly.net','workers.dev','pages.dev','github.io','herokuapp.com')  # CDN di tutti: conta il nome completo
NOTTI=7
UA={'User-Agent':'Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'}
def esci(m): print('FERMO:',m); sys.exit(1)
def scarica():
    os.makedirs('fonti',exist_ok=True)
    for f,u in FONTI.items():
        d=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=60).read()
        if len(d)<20000: esci('fonte %s troppo corta (%d byte)'%(f,len(d)))
        open('fonti/'+f,'wb').write(d)
def prova(u):
    """ok = risponde, no = morto, boh = non si puo' dire (per esempio visibile solo dall'Italia)"""
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=12) as r: return 'ok' if b'#EXTM3U' in r.read(4096) else 'boh'
    except urllib.error.HTTPError as e: return 'no' if e.code in(404,410) else 'boh'
    except urllib.error.URLError as e: return 'no' if isinstance(e.reason,(socket.gaierror,ConnectionRefusedError)) else 'boh'
    except Exception: return 'boh'
def viva(c):
    """webcam: no = diretta YouTube chiusa, o tolta dal proprietario dai siti esterni"""
    u='https://www.youtube.com/oembed?format=json&url=https://www.youtube.com/watch?v='+c['y']
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=12) as r: r.read(64); return 'ok'
    except urllib.error.HTTPError as e: return 'no' if e.code in(404,410) or e.code in(400,401,403) else 'boh'
    except Exception: return 'boh'
def webcam(w,conta,viva=viva):
    out=[];c2={}
    for c in w['c']:
        n=conta.get(c['t'],0)+1 if viva(c)=='no' else 0
        if n: c2[c['t']]=n
        if n<3: out.append(c)
    return {'c':out,'r':w['r']},c2
host=lambda u:(urlparse(u or '').hostname or '').lower()
base=lambda h:'.'.join(h.split('.')[-2:])
def fidato(u,hosts,basi):
    h=host(u)
    if h in hosts: return True
    return not re.fullmatch(r'[\d.]+',h) and not h.endswith(COMUNI) and base(h) in basi
def unisci(prima,nuovi,fonte2,nostri,stato,prova=prova):
    P={c['t']:c for c in prima}; N={c['t']:c for c in nuovi}; via={c['t'] for c in nostri if c.get('togli')}; miei={c['t'] for c in nostri if not c.get('togli')}
    hosts={host(c.get('u')) for c in prima}-{''}; basi={base(h) for h in hosts}; manca=stato.get('manca',{}); m2={}; out=[]; att=[]; log=[]
    for t,c in N.items():
        if t in via: continue
        v=P.get(t); u=c.get('u'); h=host(u)
        if t in miei or not u or (v and v.get('u')==u): out.append(c); continue
        ip=bool(re.fullmatch(r'[\d.]+',h)); noto=fidato(u,hosts,basi)
        ok=noto or (v is not None and t not in fonte2 and not ip and not h.endswith(COMUNI))
        if not ok:
            att.append((t,u,'indirizzo cambiato, server mai visto' if v else 'canale nuovo, server mai visto'))
            if v: out.append(v)
            continue
        if prova(u)=='no':
            if v: out.append(v); log.append('tenuto il vecchio indirizzo: '+t)
            continue
        out.append(c); log.append(('indirizzo cambiato: ' if v else 'nuovo: ')+t)
    pres={c['t'] for c in out}; att_t={a[0] for a in att}
    for t,c in P.items():
        if t in pres or t in via: continue
        n=manca.get(t,0)+1
        if n<NOTTI: out.append(c); m2[t]=n
        else: log.append('tolto dopo %d notti: %s'%(NOTTI,t))
    return out,m2,att,log
def inglese(en,conta,prova=prova):
    out=[];c2={}
    for c in en:
        n=conta.get(c['t'],0)+1 if prova(c['u'])=='no' else 0
        if n: c2[c['t']]=n
        if n<3: out.append(c)
    return out,c2
def main():
    prima=json.load(open('canali.json',encoding='utf8')); stato=json.load(open('stato.json',encoding='utf8')) if os.path.exists('stato.json') else {}
    if '--senza-rete' not in sys.argv: scarica()
    r=subprocess.run([sys.executable,'canali.py','fonti/italy.md','fonti/it.m3u','canali_extra.json','/tmp/channels.js','/tmp/nuovo.json','/tmp/fonte2.json'],capture_output=True,text=True)
    if r.returncode: esci('canali.py non riuscito\n'+r.stderr)
    nuovi=json.load(open('/tmp/nuovo.json',encoding='utf8'))['c']; fonte2=set(json.load(open('/tmp/fonte2.json',encoding='utf8'))); nostri=json.load(open('canali_extra.json',encoding='utf8'))
    P=prima['c']; NT={c['t'] for c in nuovi}
    if PRINCIPALI-NT: esci('mancano canali principali: '+', '.join(sorted(PRINCIPALI-NT)))
    if len(nuovi)<len(P)*.85: esci('la fonte ha perso troppi canali: %d contro %d'%(len(nuovi),len(P)))
    U={c['t']:c.get('u') for c in P}; camb=sum(1 for c in nuovi if c['t'] in U and U[c['t']]!=c.get('u'))
    if camb>len(P)*.35: esci('troppi indirizzi cambiati in una notte: %d'%camb)
    out,manca,att,log=unisci(P,nuovi,fonte2,nostri,stato)
    o={'rai':0,'med':1,'wbd':2,'naz':3,'mus':4,'loc':5}; out.sort(key=lambda c:(o[c['g']],c['n'] or 9999,c['t'].lower()))
    ge=json.load(open('guida_id.json',encoding='utf8'))
    ora=datetime.datetime.now(datetime.timezone.utc); en,c2=inglese(json.load(open('canali_en.json',encoding='utf8')),stato.get('inglese',{})); nuovo=out!=P or en!=prima.get('x') or ge!=prima.get('e')
    wc,w2=webcam(json.load(open('webcam.json',encoding='utf8')),stato.get('webcam',{})); nuovo=nuovo or wc!=prima.get('w')
    if nuovo: json.dump({'v':max(prima['v']+1,int(ora.strftime('%Y%m%d%H%M'))),'c':out,'x':en,'e':ge,'w':wc},open('canali.json','w',encoding='utf8'),ensure_ascii=False,separators=(',',':'))
    vecchio=stato.get('controllo','2000-01-01'); giorni=(ora.date()-datetime.date.fromisoformat(vecchio)).days
    if nuovo or manca!=stato.get('manca',{}) or c2!=stato.get('inglese',{}) or w2!=stato.get('webcam',{}) or giorni>=20:   # un segno di vita ogni 20 giorni: GitHub spegne le attivita' degli archivi fermi da 60
        json.dump({'controllo':ora.date().isoformat(),'manca':manca,'inglese':c2,'webcam':w2},open('stato.json','w',encoding='utf8'),ensure_ascii=False,indent=1)
    md='# Da approvare\n\nCanali trovati di notte ma non pubblicati: il server non e\' ancora conosciuto e va controllato che sia dell\'emittente.\nPer accettarne uno, aggiungilo a `canali_extra.json`.\n\n'+(''.join('- **%s** (%s)\n  `%s`\n'%a for a in sorted(att)) or 'Niente in attesa.\n')
    open('da_approvare.md','w',encoding='utf8').write(md)
    rep='Webcam: %d attive.\n'%len(wc['c'])+'In inglese: %d su %d attivi.\n'%(len(en),len(json.load(open('canali_en.json',encoding='utf8'))))+'Canali: %d (prima %d). In attesa di approvazione: %d. Assenti dalle fonti ma ancora tenuti: %d.\n'%(len(out),len(P),len(att),len(manca))+''.join('- '+x+'\n' for x in log)
    print(rep)
    if os.environ.get('GITHUB_STEP_SUMMARY'): open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf8').write(rep)
if __name__=='__main__': main()
