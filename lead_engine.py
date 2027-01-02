"""Evidence-based business lead qualification. All bundled examples are fictional."""
import re, unicodedata, random
from dataclasses import dataclass, field, asdict
from urllib.parse import urlparse
import pandas as pd
LABELS={"product":"Product / service fit","industry":"Industry fit","customer":"Customer type","location":"Target market","signal":"Commercial signal"}
WEIGHTS={"product":40,"industry":20,"customer":15,"location":15,"signal":10}
POINTS={"match":1,"partial":.5,"mismatch":0,"unknown":0}
COLS=["company","industry","products","customer_type","country","city","description","signals","website","source_url"]
ALIASES={"company":["company","company_name","business_name","name","vendor","firma"],"industry":["industry","sector","category","branche"],"products":["products","product","services","offering","products_services","service"],"customer_type":["customer_type","business_type","company_type","channel","type"],"country":["country","land","market"],"city":["city","town","region","location","stadt"],"description":["description","company_description","about","summary","notes","evidence"],"signals":["signals","signal","buying_signals","opportunity"],"website":["website","url","domain"],"source_url":["source_url","source","evidence_url"]}
@dataclass
class Profile:
    seller:str="Example electronics exporter"
    offering:str="Car audio systems, head units, speakers, amplifiers and replacement components"
    product_terms:str="car audio, car stereo, car speakers, head unit, automotive infotainment, autoradio, car hifi, auto hifi, fahrzeuglautsprecher"
    industries:str="automotive, vehicle accessories, electronics, car audio, fahrzeugzubehör, fahrzeugelektronik, car hifi"
    customer_types:str="distributor, wholesaler, retailer, specialist installer, dealer, großhandel, händler, fachhändler, einbau"
    country:str="Germany"
    cities:str=""
    buying_signals:str="imports, wholesale, aftermarket, distribution, dealer network, expansion, supplier partners, b2b, großhandel, vertrieb"
    exclusions:str="car rental, vehicle rental, driving school, car wash, fahrschule, autovermietung"
    weights:dict=field(default_factory=lambda:WEIGHTS.copy())
def norm(s):return re.sub(r"[^\w]+"," ",unicodedata.normalize("NFKC",str(s or "")).casefold()).strip()
def terms(s):return [v.strip() for v in re.split(r"[,;\n]+",str(s or "")) if v.strip()]
def hits(s,words):return [v for v in words if norm(v) and (" "+norm(v)+" ") in " "+norm(s)+" "]
def url(s):
    try:
        s=str(s or "").strip();p=urlparse(s)
        return s if p.scheme in ("https","http") and p.netloc and not p.username and not p.password else ""
    except ValueError:return ""
def validate(p):
    for k in ["offering","product_terms","industries","customer_types","country"]:
        if not str(getattr(p,k)).strip():raise ValueError("Complete product, industry, customer type and target country.")
    if any(not isinstance(p.weights.get(k),int) or p.weights[k]<0 for k in LABELS) or sum(p.weights[k] for k in LABELS)!=100 or p.weights["product"]<30:
        raise ValueError("Weights must add to 100 and product fit must be at least 30 points.")
    return p
def mapping_for(df):
    hdr={norm(k).replace(" ","_"):k for k in df.columns}
    return {k:next((hdr[x] for x in aliases if x in hdr),None) for k,aliases in ALIASES.items()}
def normalize_df(df,mapping=None):
    if df.empty:raise ValueError("The company file has no records.")
    if len(df)>100000:raise ValueError("Maximum 100,000 rows per upload.")
    m=mapping or mapping_for(df)
    if m.get("company") not in df.columns:raise ValueError("Choose the company-name column.")
    out=pd.DataFrame(index=df.index)
    for k in COLS:
        out[k]=df[m[k]].fillna("").astype(str).str.strip().str.slice(0,2000) if m.get(k) in df.columns else ""
    out=out[out.company.ne("")].copy()
    for k in ["website","source_url"]:out[k]=out[k].map(url)
    out["_key"]=[norm(n)+"|"+norm(c)+"|"+norm(city) for n,c,city in zip(out.company,out.country,out.city)]
    out["_complete"]=out[COLS].ne("").sum(axis=1)
    out=out.sort_values("_complete",ascending=False,kind="stable").drop_duplicates("_key").drop(columns=["_key","_complete"]).reset_index(drop=True)
    out.insert(0,"id",[f"C{i+1:06d}" for i in range(len(out))])
    return out
def fields(r,keys):return " | ".join(str(r.get(k,"")) for k in keys if str(r.get(k,"")).strip())
def result(status,evidence="",reason=""):return {"status":status,"evidence":evidence,"reason":reason}
def assess(r,keys,words):
    text=fields(r,keys);matched=hits(text,terms(words));merged=norm(text)
    neg=[x for x in matched if re.search(r"\b(?:no|not|without|does not sell|do not sell|kein|keine|ohne)\s+(?:[\w]+\s+){0,2}"+re.escape(norm(x))+r"\b",merged)]
    matched=[x for x in matched if x not in neg]
    if neg and not matched:return result("mismatch",text[:250],"Explicit negative evidence: "+", ".join(neg[:4]))
    if matched:
        for k in keys:
            if hits(r.get(k,""),matched):return result("match",k+": "+str(r.get(k,""))[:280],"Matched: "+", ".join(matched[:4]))
    return result("unknown","","No explicit evidence in the company record.")
COUNTRY_GROUPS=[["germany","deutschland","de","deu"],["austria","österreich","at","aut"],["france","frankreich","fr","fra"],["united kingdom","uk","gb"],["netherlands","niederlande","nl"],["switzerland","schweiz","ch"],["bangladesh","bd"],["united states","usa","us"]]
def country_aliases(s):
    out=[]
    for c in terms(s):
        key=norm(c);out+=next((a for a in COUNTRY_GROUPS if key in a),[key])
    return set(out)
def location(r,p):
    c=str(r.get("country","")).strip();city=str(r.get("city","")).strip()
    if not c:return result("unknown","","Company country missing.")
    if norm(c) not in country_aliases(p.country):return result("mismatch",c,"Outside target market.")
    if terms(p.cities) and not hits(city,terms(p.cities)):return result("partial",c+" / "+city,"Country matches; city differs or is unconfirmed.")
    return result("match",c+" / "+city,"Target geography matches.")
FIELDS={"product":["products","description"],"industry":["industry","description","products"],"customer":["customer_type","description","signals"],"signal":["signals","description"]}
def local_assess(r,p):
    targets={"product":p.product_terms,"industry":p.industries,"customer":p.customer_types,"signal":p.buying_signals}
    return {**{k:assess(r,FIELDS[k],v) for k,v in targets.items()},"location":location(r,p)}
def sanitize_ai(r,p,data):
    a=local_assess(r,p)
    for k,fs in FIELDS.items():
        item=data.get(k,{}) if isinstance(data,dict) else {}
        if not isinstance(item,dict):continue
        status=item.get("status");quote=str(item.get("evidence","")).strip()
        if status=="unknown":a[k]=result("unknown","","AI found no reliable evidence.")
        elif status in POINTS and len(quote)>=4 and any(norm(quote) and norm(quote) in norm(r.get(f,"")) for f in fs):
            a[k]=result(status,quote[:280],str(item.get("reason","Evidence-based assessment"))[:240])
    return a
def score(r,p,a=None):
    a=a or local_assess(r,p);raw=sum(p.weights[k]*POINTS[a[k]["status"]] for k in LABELS);v=raw;caps=[]
    ex=hits(fields(r,["industry","products","customer_type","description"]),terms(p.exclusions))
    if a["product"]["status"]!="match":v=min(v,59);caps.append("No confirmed product fit; maximum 59.")
    if a["location"]["status"]=="unknown":v=min(v,69);caps.append("Market unconfirmed; maximum 69.")
    if a["location"]["status"]=="mismatch":v=min(v,39);caps.append("Outside the target country; maximum 39.")
    if ex:v=0;caps.append("Excluded: "+", ".join(ex))
    v=round(v);tier="Excluded" if ex else "High fit" if v>=90 else "Qualified" if v>=75 else "Investigate" if v>=60 else "Low fit"
    coverage=sum(p.weights[k] for k in LABELS if a[k]["status"]!="unknown")
    good=[LABELS[k] for k in LABELS if a[k]["status"]=="match"];gaps=[LABELS[k] for k in LABELS if a[k]["status"]!="match"]
    why=("Matches: "+", ".join(good) if good else "No confirmed match")+". Check: "+(", ".join(gaps) if gaps else "None")+". "+" ".join(caps)
    return {**r,"score":v,"tier":tier,"coverage":coverage,"why":why,"caps":caps,"assessment":a}
def rank(df,p,ai=None):
    validate(p);ai=ai or {}
    return sorted([score(r,p,ai.get(r["id"])) for r in df.to_dict("records")],key=lambda r:(-r["score"],-r["coverage"],r["company"].casefold()))
def demo(n=10000,seed=42):
    rng=random.Random(seed);cities=["Berlin","Hamburg","Munich","Cologne","Frankfurt","Stuttgart","Düsseldorf","Leipzig"];rows=[]
    generic=[("Automotive","Vehicle repair, oil change, brake service","repair garage","General maintenance",""),("Automotive","New and used cars","dealer","Passenger car dealer","dealer network"),("Automotive","Tyres and wheels","retailer","Specialist tyre retailer","aftermarket"),("Automotive","Car rental","rental operator","Short-term car rental",""),("Automotive","Paint and body parts","wholesaler","Bodywork supplies","wholesale"),("Industrial electronics","Industrial sensors and controls","distributor","Factory equipment","distribution"),("Automotive","Parking cameras and wiring","installer","Electrical vehicle accessories; audio unconfirmed","")]
    for i in range(n):
        city=rng.choice(cities)
        if i<max(1,n//100):
            typ=rng.choice(["distributor","wholesaler","retailer","specialist installer"])
            p=rng.choice(["car audio, car stereo, head unit","car hifi, autoradio, car speakers","automotive infotainment, car speakers, amplifier","fahrzeuglautsprecher, auto hifi"])
            signal=rng.choice(["wholesale, imports","aftermarket, supplier partners","distribution, b2b",""]);country="Austria" if i%20==0 else "Germany";industry="Automotive, car audio"
            if i%20==1:industry="Specialty repair services";typ="Unconfirmed";signal="aftermarket"
            elif i%10==2:typ="Unconfirmed";signal=""
            rows.append([f"Demo Audio Partner {i+1:04d}",industry,p,typ,country,city,"Fictional specialist selling "+p,signal,"",""])
        else:
            industry,product,customer,description,signal=rng.choice(generic)
            rows.append([f"Demo Business {i+1:05d}",industry,product,customer,"Germany",city,description,signal,"",""])
    rng.shuffle(rows);return pd.DataFrame(rows,columns=COLS)
def export_csv(rows):
    def safe(v):return "'"+v if isinstance(v,str) and v.lstrip().startswith(("=","+","-","@","\t","\r")) else v
    out=[]
    for r in rows:
        rec={k:safe(r.get(k,"")) for k in ["company","industry","products","customer_type","country","city","website","source_url","score","tier","coverage","why"]}
        for k,a in r["assessment"].items():
            for field in ("status","evidence","reason"):rec[k+"_"+field]=safe(a[field])
        out.append(rec)
    return pd.DataFrame(out).to_csv(index=False).encode("utf-8-sig")
