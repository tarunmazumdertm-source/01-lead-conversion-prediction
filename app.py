"""B2B Lead Finder. Launch: streamlit run app.py"""
import io,json,os,math
from dataclasses import asdict
from urllib.parse import urlencode
import pandas as pd
import streamlit as st
from lead_engine import Profile,LABELS,WEIGHTS,POINTS,COLS,validate,mapping_for,normalize_df,rank,demo,example_profile,export_csv,sanitize_ai
from ai_client import AIError,extract_profile,assess_batch,discover

st.set_page_config(page_title="B2B Lead Finder",page_icon="🔎",layout="wide")
st.markdown("""<style>
:root{--ink:#172F46;--teal:#007C78;--line:#D9E5EB;--paper:#F3F7FA}
[data-testid="stAppViewContainer"]{background:var(--paper)}
[data-testid="stHeader"]{background:var(--paper)}
[data-testid="stSidebar"]{background:#E7EFF4;border-right:1px solid #D4E1E9}
[data-testid="stSidebar"] h1,[data-testid="stSidebar"] h2{color:#172F46}
.block-container{max-width:1450px;padding-top:2rem;padding-bottom:3rem}
.hero{background:linear-gradient(112deg,#142D46 0%,#1B4357 65%,#086A72 100%);border-radius:16px;padding:26px 30px;margin-bottom:22px;color:#fff;box-shadow:0 6px 20px #16344815}
.hero h1{color:#fff;margin:0;padding:0;line-height:1.2;font-size:2.35rem;letter-spacing:-.04em}
.hero p{color:#D8E9EF;margin:.7rem 0 0;font-size:1.03rem}
[data-testid="stTabs"] [role="tablist"]{gap:16px;border-bottom:1px solid var(--line)}
[data-testid="stTabs"] button[role="tab"]{font-weight:600;color:#466076;padding-top:12px;padding-bottom:12px}
[data-testid="stTabs"] button[aria-selected="true"]{color:var(--teal)}
[data-baseweb="tab-highlight"]{background:var(--teal)!important}
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:12px;padding:12px 16px}
[data-testid="stMetricValue"]{color:#087A76}
[data-testid="stForm"]{background:#fff;border:1px solid var(--line);border-radius:14px;padding:22px;box-shadow:0 3px 12px #16344809}
[data-testid="stFileUploaderDropzone"]{background:#fff;border:1px dashed #9CB5C4}
[data-testid="stExpander"]{border:1px solid var(--line);border-radius:10px;background:#fff}
.stButton button[kind="primary"],.stFormSubmitButton button[kind="primary"]{background:var(--teal);border-color:var(--teal);color:white;font-weight:600}
.stButton button[kind="primary"]:hover,.stFormSubmitButton button[kind="primary"]:hover{background:#006662;border-color:#006662;color:white}
.stButton button[kind="secondary"],.stDownloadButton button{border-color:#A9C0CC;color:#173E54;background:#fff}
</style><div class="hero"><h1>B2B Lead Finder</h1><p>Discover and qualify potential business customers in any industry, in any market.</p></div>""",unsafe_allow_html=True)

def secret(k):
    if os.getenv(k):return os.getenv(k)
    try:return str(st.secrets.get(k,""))
    except Exception:return ""
def document_text(upload):
    raw=upload.getvalue()
    if len(raw)>15*1024*1024:raise ValueError("Maximum document size: 15 MB.")
    if upload.name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages[:30])[:25000]
    if upload.name.lower().endswith(".docx"):
        from docx import Document
        return "\n".join(p.text for p in Document(io.BytesIO(raw)).paragraphs)[:25000]
    return raw.decode("utf-8-sig",errors="replace")[:25000]
def read_table(f):
    if f.size>35*1024*1024:raise ValueError("Maximum file size: 35 MB.")
    if f.name.lower().endswith(".xlsx"):return pd.read_excel(io.BytesIO(f.getvalue()),dtype=str)
    for enc in ["utf-8-sig","cp1252"]:
        try:return pd.read_csv(io.BytesIO(f.getvalue()),dtype=str,encoding=enc,sep=None,engine="python")
        except UnicodeDecodeError:continue
    raise ValueError("Please use CSV or XLSX.")
def sync_profile(data):
    for k,v in data.items():
        if k!="weights":st.session_state["lf_p_"+k]=v
    if "weights" in data:
        for k in LABELS:st.session_state["lf_w_"+k]=int(data["weights"][k])
def clear_results():
    st.session_state.results=[];st.session_state.source="";st.session_state.initial=0;st.session_state.reviewed=0;st.session_state.citations=[]
if "lf_saved_profile_v2" not in st.session_state:
    st.session_state.lf_saved_profile_v2=asdict(Profile());st.session_state.lf_profile_saved_v2=False;sync_profile(st.session_state.lf_saved_profile_v2);clear_results()
st.sidebar.title("Lead Finder")
st.sidebar.caption("Business development workspace")
provider=st.sidebar.selectbox("AI review provider",["OpenAI","Gemini"])
model=st.sidebar.text_input("Analysis model",value="gpt-4.1-mini" if provider=="OpenAI" else "gemini-2.5-flash",key="model_"+provider)
key=st.sidebar.text_input(provider+" API key",type="password",value=secret("OPENAI_API_KEY" if provider=="OpenAI" else "GEMINI_API_KEY"),key="key_"+provider)
search_model=st.sidebar.text_input("Web search model","gpt-5-mini")
search_key=key if provider=="OpenAI" else st.sidebar.text_input("OpenAI key for web search",type="password",value=secret("OPENAI_API_KEY"))
consent=st.sidebar.checkbox("I authorize sending selected data to the configured AI provider",False,help="Use only authorized information. API usage may be billed.")
st.sidebar.caption("Demo and local screening need no API key. Live web research requires an OpenAI key. Keys remain in this session or private secrets.")
if st.sidebar.button("Clear result history"):
    clear_results();st.rerun()

profiletab,findtab,resulttab=st.tabs(["1 · Target customer","2 · Find companies","3 · Qualified leads"])
with profiletab:
    st.subheader("Define your ideal customer")
    left,right=st.columns([1.3,1])
    with left:
        brief=st.file_uploader("Upload business brief / saved profile",type=["pdf","docx","txt","md","json"],help="Text-based PDF, Word, text or saved profile JSON. Review extracted information.")
        if brief:
            if brief.name.lower().endswith(".json"):
                if st.button("Load saved profile"):
                    try:sync_profile(asdict(validate(Profile(**json.loads(brief.getvalue())))));st.success("Profile loaded. Review and save.")
                    except Exception:st.error("Invalid profile JSON.")
            elif st.button("Extract requirements"):
                if not consent or not key:st.warning("Enable AI data sharing and enter an API key first.")
                else:
                    try:
                        txt=document_text(brief)
                        if not txt.strip():raise ValueError("No readable text in the document.")
                        with st.spinner("Reading business requirements…"):sync_profile(extract_profile(provider,key,model,txt))
                        st.success("Requirements extracted. Review and save.")
                    except (AIError,ValueError) as e:st.error(str(e))
                    except Exception:st.error("Unable to read this document.")
    with right:
        st.markdown("**Create a customer profile**")
        st.write("Enter the products or services you offer, the types of companies you want to reach, and your target market. Suitable for any industry.")
        if st.button("Load sample business profile"):sync_profile(asdict(example_profile()))
    with st.form("lf_customer_profile_form_v2"):
        a,b=st.columns(2)
        with a:
            seller=st.text_input("Your company / supplier",key="lf_p_seller",placeholder="Company name")
            offering=st.text_area("What do you sell?",key="lf_p_offering",placeholder="Describe your products or services")
            products=st.text_area("Target product / service keywords",key="lf_p_product_terms",placeholder="Specific products, services or activities of the ideal customer",help="Comma-separated phrases, specific product names and local-language synonyms.")
            industries=st.text_area("Target industries",key="lf_p_industries",placeholder="Industries or market segments")
            customers=st.text_area("Ideal customer types",key="lf_p_customer_types",placeholder="Distributors, service providers, enterprise buyers…")
        with b:
            country=st.text_input("Target country or countries",key="lf_p_country",placeholder="Country or comma-separated countries")
            cities=st.text_input("Target cities / regions (optional)",key="lf_p_cities",placeholder="Cities or regions")
            signals=st.text_area("Desired commercial signals (optional)",key="lf_p_buying_signals",placeholder="Growing business, partner network, distribution…")
            exclusions=st.text_area("Excluded segments / product types (optional)",key="lf_p_exclusions",placeholder="Companies or activities to rule out")
            st.info("A company is only a high-fit lead when its business activities match your specific requirements.")
        st.markdown("#### Qualification KPIs")
        cols=st.columns(5);weights={}
        for i,k in enumerate(LABELS):
            with cols[i]:weights[k]=int(st.number_input(LABELS[k],min_value=0,max_value=100,step=5,key="lf_w_"+k))
        st.caption("Weights total 100 points. Product fit must be at least 30 points. Scores measure fit, not purchase probability.")
        if st.form_submit_button("Save target profile",type="primary",use_container_width=True):
            try:
                p=validate(Profile(seller,offering,products,industries,customers,country,cities,signals,exclusions,weights))
                if asdict(p)!=st.session_state.lf_saved_profile_v2:clear_results()
                st.session_state.lf_saved_profile_v2=asdict(p);st.session_state.lf_profile_saved_v2=True;st.success("Profile saved. Open Find companies.")
            except ValueError as e:st.error(str(e))
    if st.session_state.lf_profile_saved_v2:
        st.download_button("Download saved profile",json.dumps(st.session_state.lf_saved_profile_v2,ensure_ascii=False,indent=2),"target_profile.json","application/json")
p=Profile(**st.session_state.lf_saved_profile_v2)
def run_screen(df,source,initial,do_ai=False,limit=32,citations=None):
    if df.empty:raise ValueError("No valid company records.")
    with st.spinner("Screening companies…"):rows=rank(df,p)
    reviews=0;ai={}
    if do_ai and key and consent:
        selected=[r for r in rows if r["tier"]!="Excluded" and r["assessment"]["location"]["status"]!="mismatch"][:limit]
        bar=st.progress(0,text="AI review of shortlisted records…")
        for i in range(0,len(selected),8):
            batch=selected[i:i+8]
            try:
                assessed=assess_batch(provider,key,model,p,batch)
                for r in batch:
                    if r["id"] in assessed:ai[r["id"]]=sanitize_ai(r,p,assessed[r["id"]]);reviews+=1
                bar.progress(min(1,(i+len(batch))/max(1,len(selected))))
            except AIError as e:st.warning(str(e)+" Remaining records retain local scores.");break
        bar.empty()
        if ai:rows=rank(df,p,ai)
    elif do_ai:st.warning("AI review unavailable; local evidence scores shown.")
    st.session_state.results=rows;st.session_state.source=source;st.session_state.initial=initial;st.session_state.reviewed=reviews;st.session_state.citations=citations or []
    st.success(f"Screened {len(rows):,} unique company records. Review Qualified leads.")
with findtab:
    st.subheader("Find companies")
    if not st.session_state.lf_profile_saved_v2:st.warning("Save your target customer profile first.")
    else:st.write(f"**Market:** {p.country} · **Offering:** {p.offering[:220]}")
    mode=st.radio("Company source",["Live web search","Upload company list","Synthetic demo"],horizontal=True)
    if mode=="Live web search":
        st.markdown("#### Search public company evidence")
        a,b=st.columns([1,1])
        with a:limit=st.slider("Maximum companies to request",5,30,15,step=5)
        query=", ".join([p.product_terms.split(",")[0],p.customer_types.split(",")[0],p.cities or p.country])
        with b:
            st.link_button("Open Google Search","https://www.google.com/search?"+urlencode({"q":query}),disabled=not st.session_state.lf_profile_saved_v2)
            st.link_button("Open Google Maps","https://www.google.com/maps/search/?"+urlencode({"api":1,"query":query}),disabled=not st.session_state.lf_profile_saved_v2)
        st.caption("The live search researches public websites with source links through OpenAI. Google buttons are separate manual searches; the app does not scrape or export Google Maps results.")
        if st.button("Search & qualify companies",type="primary",use_container_width=True,disabled=not st.session_state.lf_profile_saved_v2):
            if not search_key or not consent:st.warning("Enter an OpenAI key and authorize AI data sharing.")
            else:
                try:
                    with st.spinner("Researching relevant company websites…"):found,cites=discover(search_key,search_model,p,limit)
                    run_screen(normalize_df(pd.DataFrame(found)),"Live web search",len(found),citations=cites)
                except (AIError,ValueError) as e:st.error(str(e))
    elif mode=="Upload company list":
        st.markdown("#### Upload a vendor database")
        st.download_button("Download example CSV",demo(100,profile=p if st.session_state.lf_profile_saved_v2 else None).to_csv(index=False).encode("utf-8-sig"),"company_list_example.csv","text/csv")
        upload=st.file_uploader("CSV or Excel (.xlsx)",type=["csv","xlsx"],key="company_upload")
        if upload:
            try:
                raw=read_table(upload)
                st.caption(f"{len(raw):,} records · {len(raw.columns)} columns")
                st.dataframe(raw.head(5),hide_index=True,use_container_width=True)
                guesses=mapping_for(raw);opts=[None]+list(raw.columns);mapping={}
                with st.expander("Map your company columns",expanded=True):
                    cols=st.columns(3)
                    for i,k in enumerate(COLS):
                        with cols[i]:mapping[k]=st.selectbox(k.replace("_"," ").title(),opts,index=opts.index(guesses[k]),format_func=lambda x:"Not supplied" if x is None else str(x),key=f"col_{upload.name}_{k}")
                review=st.checkbox("Use AI to review shortlisted company evidence",False)
                max_review=st.slider("Maximum AI-reviewed records",8,96,32,8,disabled=not review)
                st.caption("Every record is screened. Optional AI review is capped to control cost; unreviewed records keep local scores.")
                if st.button("Analyze company list",type="primary",use_container_width=True,disabled=not st.session_state.lf_profile_saved_v2):
                    run_screen(normalize_df(raw,mapping),"Uploaded list",len(raw),review,max_review)
            except ValueError as e:st.error(str(e))
            except Exception:st.error("Unable to read or map the file. Check file format and columns.")
    else:
        st.markdown("#### Evaluate a fictional vendor market")
        st.write("Generate a fictional company database based on your saved customer profile. All names and business details are invented.")
        size=st.select_slider("Synthetic company count",options=[100,1000,10000],value=10000)
        if st.button("Run demo qualification",type="primary",use_container_width=True,disabled=not st.session_state.lf_profile_saved_v2):run_screen(normalize_df(demo(size,profile=p)),"Synthetic demo",size)
with resulttab:
    st.subheader("Qualified lead pipeline")
    if not st.session_state.results:st.info("Save requirements, then search or upload a company list.")
    else:
        rows=st.session_state.results
        df=pd.DataFrame([{k:r.get(k,"") for k in ["id","company","industry","products","customer_type","country","city","score","tier","coverage","why","website","source_url"]} for r in rows])
        high=int(df.score.ge(90).sum());qualified=int(df.score.ge(75).sum());review=int((df.score.ge(60)&df.score.lt(75)).sum())
        c=st.columns(5)
        c[0].metric("Companies screened",f"{len(rows):,}");c[1].metric("High fit ≥90",f"{high:,}");c[2].metric("Qualified ≥75",f"{qualified:,}");c[3].metric("Investigate 60–74",f"{review:,}");c[4].metric("Qualified rate",f"{100*qualified/len(rows):.1f}%")
        st.caption(f"Source: {st.session_state.source} · Uploaded/found: {st.session_state.initial:,} · Unique: {len(rows):,} · AI-reviewed: {st.session_state.reviewed:,}")
        if st.session_state.source=="Synthetic demo":st.warning("Fictional data for demonstration only. No real business leads.")
        elif st.session_state.source=="Live web search":st.info("AI-extracted source-linked facts; open cited pages and verify each record before outreach.")
        else:st.info("Scores reflect the supplied evidence; missing evidence is unconfirmed.")
        with st.expander("Qualification criteria and scoring rules"):
            st.dataframe(pd.DataFrame([{"KPI":LABELS[k],"Weight":p.weights[k]} for k in LABELS]),hide_index=True,use_container_width=True)
            st.write("Match earns full points; partial earns half; mismatch and unknown earn zero. Missing product fit caps at 59; missing country at 69; wrong country at 39; excluded segments at 0.")
            st.caption("Evidence coverage is the weight of known criteria, not confidence or likelihood of conversion.")
        st.bar_chart(df.tier.value_counts().reindex(["High fit","Qualified","Investigate","Low fit","Excluded"],fill_value=0).to_frame("Companies"),horizontal=True)
        a,b,c=st.columns([1,1,1.3])
        with a:minimum=st.slider("Minimum fit score",0,100,75)
        with b:market=st.selectbox("Country",["All"]+sorted(x for x in df.country.unique() if x))
        with c:query=st.text_input("Search results",placeholder="Company or product")
        mask=df.score.ge(minimum)
        if market!="All":mask&=df.country.eq(market)
        if query.strip():mask&=(df.company.str.contains(query,case=False,regex=False)|df.products.str.contains(query,case=False,regex=False)|df.industry.str.contains(query,case=False,regex=False))
        shortlist=df[mask];st.markdown(f"#### Shortlist · {len(shortlist):,} companies")
        if shortlist.empty:st.warning("No records meet these filters. Lower the minimum score or improve the evidence.")
        else:
            pages=math.ceil(len(shortlist)/50);page=st.selectbox("Page",list(range(1,pages+1)),format_func=lambda x:f"{x} of {pages}",key=f"page_{pages}_{minimum}_{market}")
            visible=shortlist.iloc[(page-1)*50:page*50]
            st.dataframe(visible[["company","score","tier","coverage","products","customer_type","country","city","website","source_url"]],hide_index=True,use_container_width=True,column_config={"company":"Company","score":st.column_config.ProgressColumn("Fit %",min_value=0,max_value=100,format="%d%%"),"tier":"Qualification","coverage":st.column_config.NumberColumn("Evidence coverage %",format="%d%%"),"website":st.column_config.LinkColumn("Website",display_text="Open"),"source_url":st.column_config.LinkColumn("Evidence",display_text="Verify")})
            ids=set(shortlist.id);lookup={r["id"]:r for r in rows}
            st.download_button("Export filtered shortlist",export_csv([r for r in rows if r["id"] in ids]),"qualified_leads.csv","text/csv")
            st.markdown("#### Company fit report")
            selected=st.selectbox("Select company from this page",visible.id.tolist(),format_func=lambda id:f"{lookup[id]['company']} — {lookup[id]['score']}%",key=f"detail_{page}_{pages}_{minimum}_{market}_{query}")
            r=lookup[selected];d,e,f=st.columns([1,1,2])
            d.metric("Fit score",f"{r['score']}%");e.metric("Evidence coverage",f"{r['coverage']}%");f.markdown("**"+r["tier"]+"**");f.write(r["why"])
            if r.get("source_url"):st.link_button("Verify evidence source",r["source_url"])
            if r.get("website") and r["website"]!=r.get("source_url"):st.link_button("Company website",r["website"])
            detail=[]
            for k,v in LABELS.items():
                a=r["assessment"][k];detail.append({"KPI":v,"Weight":p.weights[k],"Points":p.weights[k]*POINTS[a["status"]],"Assessment":a["status"].title(),"Evidence":a["evidence"] or "Unconfirmed","Reason":a["reason"]})
            st.dataframe(pd.DataFrame(detail),hide_index=True,use_container_width=True)
            if r["caps"]:st.warning(" ".join(r["caps"]))
        if st.session_state.citations:
            with st.expander("Research sources"):
                for c in st.session_state.citations:st.link_button(c["title"] or "Source",c["url"])
    st.caption("No automatic outreach. a fit score is not purchase intent; human verification is required.")
