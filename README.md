🧬 ClinTrial-AI: Clinical Genomics & Indian Trial Triage Agent

An end-to-end Clinical Genomics Decision-Support & RAG Agent that ingests patient somatic/germline mutation profiles, fetches real-time pathogenicity and literature evidence from NCBI (ClinVar & PubMed), matches Indian (CTRI / WHO ICTRP) & Global Clinical Trials, and generates a cited clinician PDF report in under 30 seconds.

🚀 Key Features

• Real-Time Biomedical Evidence (Biopython): Automatically queries NCBI Entrez APIs for live ClinVar classifications and PubMed abstracts with exact PMID citations.
• India-Priority Clinical Trial RAG (FAISS + BGE Embeddings): Uses semantic vector search over WHO ICTRP / CTRI oncology trial data with Priority Fallback Retrieval—prioritizing open trials in India before surfacing global research trials.
• Zero-Hallucination Clinical Synthesis (Groq + LangChain): Generates structured oncology action summaries strictly grounded in retrieved evidence (temperature=0).
• 1-Click Clinician PDF Export (FPDF2): Converts AI triage insights and citations into a downloadable clinical report.

🛠️ Tech Stack

• Language & Data: Python, Pandas, Biopython (Bio.Entrez)
• GenAI & Vector Search: LangChain, FAISS, Hugging Face (BAAI/bge-small-en-v1.5), Groq API (openai/gpt-oss-120b)
• Frontend & Export: Streamlit, FPDF2

⚙️ Local Setup & Run

1. Clone the repository:bash
git clone https://github.com/chiragprajapat14/ClinTrial-AI.git
cd ClinTrial-AI
Use code with caution.
2. Install dependencies:bash
pip install -r requirements.txt
Use code with caution.
3. Add API Keys in .env:text
GROQ_API_KEY=your_groq_api_key
NCBI_EMAIL=your_email@example.com
Use code with caution.
4. Run the Streamlit App:bash
streamlit run app.py
Use code with caution.
