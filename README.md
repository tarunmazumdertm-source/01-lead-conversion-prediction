# B2B Lead Finder — Lead Generation & Qualification

A university-level market-entry and sales intelligence project. Find companies that match an ideal customer profile instead of treating every company in a broad industry as a potential lead.

## Business scenario
Any B2B company can define its offer, ideal customer, target industry and market. From a database of 10,000 companies, only a small share may meet the specific customer criteria. The application ranks that share and explains the evidence behind each score. The customer profile starts empty; the optional sample and fictional dataset are separate.

## How to use
1. Define your target customer. Enter offering, product keywords, industries, customer types, country/cities, commercial signals and exclusions. Upload a company brief (PDF, DOCX or text) to optionally extract requirements with AI. Review and save.
2. Find companies through live source-linked research, your authorized CSV/XLSX list or the 100–10,000 company fictional demo. Optionally request AI review of shortlisted records.
3. Filter and rank companies, verify websites, inspect the KPI score breakdown and export the shortlist.

| Qualification KPI | Default weight |
|---|---:|
| Product and service fit | 40% |
| Industry fit | 20% |
| Customer type | 15% |
| Target geography | 15% |
| Commercial signals | 10% |

Scores measure **fit**, not purchase probability. Missing evidence is unconfirmed and receives no points. Product and geography gates prevent misleading high scores. All bundled records are fictional.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Open Lead_Generation_Workbook.ipynb in Jupyter Notebook to explore the fictional company list and qualification results.

## Deploy using Streamlit Community Cloud
1. Upload all project files from this package to the GitHub repository's root on the main branch.
2. Select your repository, branch main and entry point app.py at https://share.streamlit.io.
3. Demo and local screening do not need API credentials. For live web research, configure a private OpenAI key. For document extraction and shortlist review, either OpenAI or Gemini can be configured in private Streamlit secrets, or the key can be entered in the sidebar. Model names are configurable.
```toml
OPENAI_API_KEY = "your-key"
GEMINI_API_KEY = "your-key"
```
Never commit real keys. API requests may incur usage costs. Use only company data you have permission to share. Google Search/Maps buttons open manual searches; the app does not scrape or export Google Maps data. Live web research uses a source-linked web search; check each official page before outreach. No automatic outreach.

## Test
```bash
python -m unittest -v test_lead_engine.py
```
The scoring and error-handling tests run without any keys. Live API calls require provider credentials; the live account and Streamlit host are not tested in this environment.
