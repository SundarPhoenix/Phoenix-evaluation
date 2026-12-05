# Phoenix v8.2.6 — guest evaluation
Derived from v8.2.5, packaging workflow only. Synthetic samples only: upload controls replaced with sample selectors. All roles selectable without passwords; each browser session has its own in-memory SQLite database. Reset, refresh, disconnect or server restart may discard records. No external email, no production authentication, no regulatory validation. Source repository must remain private. Public URL can be forwarded. Do not enter confidential information. PDF comparison is advisory; preview shows first page. Master workbook download/navigation removed; MDE recommendations remain visible. 

## Deploy
Extract ZIP. Upload the extracted contents (not the ZIP) to a private GitHub repository, preserving folders. On share.streamlit.io create an app from that repository, main branch, app.py entry point. Select public sharing only after testing. Test in two independent browser sessions. Local: pip install -r requirements.txt; streamlit run app.py.
