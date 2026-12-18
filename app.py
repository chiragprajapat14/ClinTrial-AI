import os, re
import pandas as pd
import streamlit as st
from fpdf import FPDF
from dotenv import load_dotenv
from ncbi_fetcher import analyze_patient_variants

load_dotenv(override=True)
st.set_page_config(page_title="ClinTrial-AI India", page_icon="🧬", layout="wide")
st.title("🧬 ClinTrial-AI: Clinical Genomics & Indian Trial Triage Agent")
st.caption("Real-time ClinVar/PubMed Evidence + Indian (CTRI) & Global Clinical Trial Matcher")

def get_vectorstore():
    from langchain_core.documents import Document
    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import FAISS

    emb = HuggingFaceEmbeddings(model_name="BAAI/bge-small-en-v1.5")
    if os.path.exists("faiss_index"):
        return FAISS.load_local("faiss_index", emb, allow_dangerous_deserialization=True)
    
    df = pd.read_csv("clinical_trials.csv").fillna("Not Specified")
    docs = []
    for _, r in df.iterrows():
        txt = re.sub(r"<[^>]+>", " ", f"ID: {r['TrialID']} | Title: {r['Public_title']} | Condition: {r['Condition']} | Drug: {r['Intervention']} | Criteria: {str(r['Inclusion_Criteria'])[:700]} | Countries: {r['Countries']}")
        docs.append(Document(
            page_content=" ".join(txt.split()),
            metadata={"trial_id": r["TrialID"], "title": r["Public_title"], "countries": r["Countries"], "status": r["Recruitment_Status"], "url": r["web_address"]}
        ))
    vs = FAISS.from_documents(docs, emb)
    vs.save_local("faiss_index")
    return vs

def match_trials(cancer, genes, india_only=False, k=4):
    vs = get_vectorstore()
    res = vs.similarity_search(f"{cancer} {' '.join(genes)} targeted therapy", k=15)
    ind, glb = [], []
    for d in res:
        item = d.metadata | {"details": d.page_content}
        if "India" in str(d.metadata.get("countries", "")):
            item["tag"] = "Available in India"
            ind.append(item)
        else:
            item["tag"] = "Global Trial (Outside India)"
            glb.append(item)
    return ind[:k] if india_only else (ind + glb)[:k]

def make_pdf(text):
    clean = (
        text.replace("—", "-").replace("–", "-").replace("‑", "-")
            .replace("’", "'").replace("“", '"').replace("”", '"')
            .replace("•", "-").replace("**", "").replace("### ", "").replace("## ", "")
    )
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, "ClinTrial-AI: Clinical Genomics & Trial Triage Report", ln=True)
    pdf.ln(4)
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(0, 6, clean.encode("latin-1", "replace").decode("latin-1"))
    pdf.output("clinical_report.pdf")
    return "clinical_report.pdf"


SAMPLES = {
    "Sample 1: HR+/HER2- Breast Cancer (ESR1, PIK3CA, BRCA2, TP53)": pd.DataFrame([
        {"Patient_ID": "PT_IND_101", "Cancer_Type": "HR+/HER2- Metastatic Breast Cancer", "Gene": "ESR1", "Variant": "D538G"},
        {"Patient_ID": "PT_IND_101", "Cancer_Type": "HR+/HER2- Metastatic Breast Cancer", "Gene": "PIK3CA", "Variant": "H1047R"},
        {"Patient_ID": "PT_IND_101", "Cancer_Type": "HR+/HER2- Metastatic Breast Cancer", "Gene": "BRCA2", "Variant": "c.5946delT"},
        {"Patient_ID": "PT_IND_101", "Cancer_Type": "HR+/HER2- Metastatic Breast Cancer", "Gene": "TP53", "Variant": "R175H"},
    ]),
    "Sample 2: Triple-Negative Breast Cancer (BRCA1, PALB2, PTEN)": pd.DataFrame([
        {"Patient_ID": "PT_IND_102", "Cancer_Type": "Triple-Negative Breast Cancer (TNBC)", "Gene": "BRCA1", "Variant": "c.68_69delAG"},
        {"Patient_ID": "PT_IND_102", "Cancer_Type": "Triple-Negative Breast Cancer (TNBC)", "Gene": "PALB2", "Variant": "c.3113G>A"},
        {"Patient_ID": "PT_IND_102", "Cancer_Type": "Triple-Negative Breast Cancer (TNBC)", "Gene": "PTEN", "Variant": "R130*"},
    ]),
    "Sample 3: HER2+ Breast Cancer (ERBB2, PIK3CA)": pd.DataFrame([
        {"Patient_ID": "PT_IND_103", "Cancer_Type": "HER2-Positive Breast Cancer", "Gene": "ERBB2", "Variant": "S310F"},
        {"Patient_ID": "PT_IND_103", "Cancer_Type": "HER2-Positive Breast Cancer", "Gene": "PIK3CA", "Variant": "E545K"},
    ]),
}


st.sidebar.header("⚙️ Triage Controls")
india_only = st.sidebar.checkbox("Show India Trials Only", value=False)
selected_sample = st.sidebar.selectbox("Choose Sample Patient Profile", list(SAMPLES.keys()))

uploaded = st.file_uploader("Upload Custom Patient Genetic CSV (Optional)", type=["csv"])
patient_df = pd.read_csv(uploaded) if uploaded else SAMPLES[selected_sample]

st.subheader("1️⃣ Patient Genomic Profile")
st.dataframe(patient_df, use_container_width=True)

if st.button("🚀 Run AI Clinical Triage", type="primary"):
    from langchain_groq import ChatGroq

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key or not api_key.startswith("gsk_"):
        st.error("❌Invalid or missing GROQ_API_KEY in .env or Streamlit Secrets! Please verify that your API key starts with 'gsk_'.")
        st.stop()

    cancer = str(patient_df["Cancer_Type"].iloc[0])
    genes = patient_df["Gene"].dropna().unique().tolist()

    with st.spinner("🔍 Fetching live ClinVar & PubMed evidence..."):
        ev = analyze_patient_variants(patient_df)

    with st.spinner("🏥 Matching Indian & Global Clinical Trials..."):
        trials = match_trials(cancer, genes, india_only=india_only)

    with st.spinner("🧠 Generating Cited Report with Llama-3.3-70B..."):
        try:
            compact_trials = [
                {"id": t["trial_id"], "title": t["title"], "region": t["tag"], "countries": t["countries"]}
                for t in trials
            ]
            llm = ChatGroq(model="openai/gpt-oss-120b", temperature=0, groq_api_key=api_key)
            prompt = f"""You are a Clinical Genomics Decision Support AI. Analyze the patient's mutations, live ClinVar/PubMed evidence, and matched clinical trials.

STRICT RULES:
1. Use ONLY the provided data. Do not invent drugs, trials, or citations.
2. Cite exact ClinVar IDs, PubMed IDs (PMID), and Trial IDs (CTRI/NCT) for every claim.
3. Structure clearly into:
   - Patient & Biomarker Overview
   - Pathogenicity & Targeted Therapy Evidence (gene by gene)
   - Matched Clinical Trials (clearly separating India vs Global trials)
   - Recommended Next Steps for Oncologist Review

Patient: {cancer}, Genes: {genes}
Evidence: {ev}
Trials: {compact_trials}"""
            report = llm.invoke(prompt).content
            pdf_file = make_pdf(report)
        except Exception as e:
            st.error(f"❌ Groq API Error: {e}")
            st.stop()

    st.success("✅ Clinical Triage Complete!")
    c1, c2 = st.columns([2, 1])
    with c1:
        st.subheader("📋 AI Clinical Decision Support Report")
        st.markdown(report)
        with open(pdf_file, "rb") as f:
            st.download_button("📥 Download Clinician PDF Report", f, file_name="ClinTrial_AI_Report.pdf", mime="application/pdf")

    with c2:
        st.subheader("🏥 Top Matched Trials")
        for t in trials:
            with st.expander(f"{t['trial_id']} ({t['tag']})"):
                st.write(f"**Title:** {t['title']}")
                st.write(f"**Status:** {t['status']}")
                st.write(f"**Countries:** {t['countries']}")
                if str(t["url"]).startswith("http"):
                    st.markdown(f"[View Official Registry]({t['url']})")
