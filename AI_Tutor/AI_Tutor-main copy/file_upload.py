import io

import streamlit as st
from pypdf import PdfReader

MAX_CHARS_PER_FILE = 80_000


def extract_pdf_text(uploaded_file) -> str:
    reader = PdfReader(io.BytesIO(uploaded_file.getvalue()))
    parts = []
    for page in reader.pages:
        t = page.extract_text()
        if t:
            parts.append(t)
    return "\n".join(parts).strip()


def check_and_upload_files():
    if "kb_docs" not in st.session_state:
        st.session_state.kb_docs = []

    docs = st.session_state.kb_docs
    if not docs:
        st.warning("No course materials yet. Upload PDFs so answers can use your documents.")
    else:
        st.info(f"{len(docs)} document(s) loaded in this session. You can add more below.")

    uploaded_files = st.file_uploader(
        "Choose PDF files", type="pdf", accept_multiple_files=True
    )
    if st.button("Upload and attach PDFs"):
        if not uploaded_files:
            st.warning("Select at least one PDF.")
        else:
            try:
                added = 0
                for uf in uploaded_files:
                    if uf is None:
                        continue
                    text = extract_pdf_text(uf)
                    if not text:
                        st.warning(f"No extractable text in **{uf.name}** (scanned PDFs may be empty).")
                    if len(text) > MAX_CHARS_PER_FILE:
                        text = text[:MAX_CHARS_PER_FILE] + "\n\n[...truncated for length...]"
                    st.session_state.kb_docs.append({"name": uf.name, "text": text})
                    added += 1
                if added:
                    st.success(f"Added {added} PDF(s).")
                    st.rerun()
            except Exception as e:
                st.error(f"Upload failed: {e}")

    return list(st.session_state.kb_docs)


def delete_all_knowledge_files():
    n = len(st.session_state.get("kb_docs", []))
    st.session_state.kb_docs = []
    return n
