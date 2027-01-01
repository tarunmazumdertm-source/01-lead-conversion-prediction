"""Optional Streamlit web interface using the identical exported neural network."""
import streamlit as st
from predict import MODEL,predict,priority
st.set_page_config(page_title="Lead Conversion Intelligence",layout="wide")
st.title("Lead Conversion Intelligence")
st.caption("B2B CRM | Deep learning | Synthetic-data demonstration")
st.warning("Portfolio demonstration only. The model was trained on fictional records, not Living Colors Studio customer data. Scores are not validated for real sales decisions.")
st.header("Score a lead")
cols=st.columns(3)
values=[]
for i,f in enumerate(MODEL["features"]):
    with cols[i%3]:
        values.append(int(st.checkbox(f["label"],bool(f["default"]))) if f["max"]==1 else st.slider(f["label"],f["min"],f["max"],f["default"]))
score=predict(values)
st.metric("Estimated conversion score",f"{score:.1%}")
st.progress(score)
st.subheader(priority(score))
st.write("Prioritize qualified leads for human follow-up; nurture other leads. This is a simulated score, not a real-world probability.")
m=MODEL["metrics"]
st.header("Held-out synthetic test")
a,b,c,d=st.columns(4)
a.metric("ROC AUC",f"{m['roc_auc']:.3f}")
b.metric("Precision",f"{m['precision']:.1%}")
c.metric("Recall",f"{m['recall']:.1%}")
d.metric("Test records",f"{m['test_rows']:,}")
st.json(m,expanded=False)
st.markdown("**Architecture:** 9 inputs → 32 ReLU neurons → 16 ReLU neurons → sigmoid output")
