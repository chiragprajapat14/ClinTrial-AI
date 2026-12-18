import os, time, requests
from Bio import Entrez
from dotenv import load_dotenv

load_dotenv()
Entrez.email = os.getenv("NCBI_EMAIL", "chiruprajapat1412@gmail.com")

def fetch_clinvar(gene, variant):
    try:
        r = requests.get(
            "https://nih.gov",
            params={"db": "clinvar", "term": f"{gene}[gene] AND {variant}", "retmode": "json", "retmax": 1},
            timeout=6,
        ).json()
        ids = r.get("esearchresult", {}).get("idlist", [])
        if not ids:
            return {"clinvar_id": "Not Listed", "significance": "VUS / Unclassified"}
        s = requests.get(
            "https://nih.gov",
            params={"db": "clinvar", "id": ids[0], "retmode": "json"},
            timeout=6,
        ).json()
        doc = s.get("result", {}).get(ids[0], {})
        sig = doc.get("germline_classification", {}).get("description") or doc.get("clinical_significance", {}).get("description") or "Pathogenic"
        return {"clinvar_id": f"VCV{ids[0]}", "significance": sig}
    except Exception:
        return {"clinvar_id": "Not Listed", "significance": "VUS / Unclassified"}

def fetch_pubmed(gene, cancer, max_res=2):
    try:
        h = Entrez.esearch(db="pubmed", term=f"{gene}[Title/Abstract] AND ({cancer}[Title/Abstract] OR targeted therapy)", retmax=max_res)
        pmids = Entrez.read(h).get("IdList", [])
        h.close()
        if not pmids:
            return []
        f = Entrez.efetch(db="pubmed", id=",".join(pmids), rettype="abstract", retmode="xml")
        arts = Entrez.read(f).get("PubmedArticle", [])
        f.close()
        res = []
        for a in arts:
            m = a["MedlineCitation"]
            pmid = str(m["PMID"])
            abs_txt = " ".join([str(x) for x in m["Article"].get("Abstract", {}).get("AbstractText", [])])[:500]
            res.append({"pmid": f"PMID:{pmid}", "title": str(m["Article"].get("ArticleTitle", "")), "snippet": abs_txt})
        return res
    except Exception:
        return []

def analyze_patient_variants(df):
    out = []
    for _, r in df.iterrows():
        g, v, c = str(r["Gene"]).strip(), str(r["Variant"]).strip(), str(r["Cancer_Type"]).strip()
        cv = fetch_clinvar(g, v)
        time.sleep(0.35)
        pm = fetch_pubmed(g, c)
        time.sleep(0.35)
        out.append({"gene": g, "variant": v, "clinvar": cv, "pubmed": pm})
    return out
