# Third-party modules
import streamlit as st
from PIL import Image

# Local modules
from api_handler import (
    DEFAULT_VERIFIER_MODEL,
    format_assistant_display_markdown,
    send_query_get_response,
    verify_tutor_response,
)
from chat_gen import generate_html
from file_upload import check_and_upload_files, delete_all_knowledge_files

logo = Image.open("logo.png")

# Model ids enabled for this deployment (must exist on your OpenRouter account).
DEFAULT_MODEL = "openai/gpt-5.4-mini"
MODEL_CHOICES = [
    "openai/gpt-5.4-mini",
    "openai/gpt-4o",
    "openai/gpt-4o-mini",
    "anthropic/claude-opus-4.6-fast",
    "google/gemma-4-26b-a4b-it:free",
    "x-ai/grok-4.20-multi-agent",
    "x-ai/grok-4.20",
]

c1, c2 = st.columns([0.9, 3.2])

with c1:
    st.caption("")
    st.caption("")
    st.image(logo, width=120)

with c2:
    st.title("EduMentor : An AI-Enhanced Tutoring System")

st.markdown("## AI Tutor Description")
st.markdown(
    """
EduMentor uses **[OpenRouter](https://openrouter.ai)** (OpenAI-compatible API) with your **uploaded PDFs**.
For each question, **retrieved excerpts (RAG)** from your PDFs are sent to the tutor model so context stays focused and scalable.
Optional **dual verification** runs two separate checks on every reply: one against your **uploaded PDF text**, and one against **web snippets** (search + Wikipedia fallback), each with its own **confidence badge**.
"""
)

api_key = st.text_input(
    label="OpenRouter API key",
    type="password",
    help="Create a key at https://openrouter.ai/keys",
)

if api_key:
    st.sidebar.header("EduMentor: AI-Tutor")
    st.sidebar.image(logo, width=120)
    st.sidebar.caption("Made by D")
    st.sidebar.caption(
        "[OpenRouter models](https://openrouter.ai/models) — use ids your key can access (404 = no provider / wrong slug)."
    )
    model_name = st.sidebar.selectbox(
        "OpenRouter model id",
        options=MODEL_CHOICES,
        index=MODEL_CHOICES.index(DEFAULT_MODEL)
        if DEFAULT_MODEL in MODEL_CHOICES
        else 0,
    )
    custom = st.sidebar.text_input(
        "Or enter any OpenRouter model id",
        placeholder="e.g. openai/gpt-5.4-mini",
    )
    effective_model = custom.strip() or model_name

    st.sidebar.divider()
    enable_verify = st.sidebar.checkbox(
        "Verify answers (dual: PDF + web)",
        value=True,
        help="Runs two verifier calls in parallel: course PDFs vs. draft, and web evidence vs. draft.",
    )
    _verifier_options = [
        "openai/gpt-5.4-mini",
        "openai/gpt-4o",
        "openai/gpt-4o-mini",
        "anthropic/claude-opus-4.6-fast",
        "x-ai/grok-4.20",
    ]
    _verifier_index = (
        _verifier_options.index(DEFAULT_VERIFIER_MODEL)
        if DEFAULT_VERIFIER_MODEL in _verifier_options
        else 0
    )
    verifier_model = st.sidebar.selectbox(
        "Verifier model (OpenRouter)",
        options=_verifier_options,
        index=_verifier_index,
    )

    kb_docs = check_and_upload_files()
    st.markdown(f"**Materials in this session:** :blue[{len(kb_docs)}] PDF(s)")
    st.divider()

    if st.sidebar.button("Delete all uploaded PDFs (this session)"):
        removed = delete_all_knowledge_files()
        if removed:
            st.sidebar.success(f"Cleared {removed} document(s).")
        else:
            st.sidebar.info("No documents in this session.")
        st.rerun()

    if st.sidebar.button("Generate Chat History"):
        html_data = generate_html(st.session_state.messages)
        st.sidebar.download_button(
            label="Download Chat History as HTML",
            data=html_data,
            file_name="chat_history.html",
            mime="text/html",
        )

    st.subheader("Q&A record with AI-Tutor 📜")
    st.caption(
        "HTML export is in the sidebar. PDF text lives in this session until you clear it or refresh the page."
    )
    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "assistant":
                shown = format_assistant_display_markdown(
                    message["content"],
                    message.get("verification"),
                )
                st.markdown(shown, unsafe_allow_html=True)
            else:
                st.markdown(message["content"], unsafe_allow_html=True)

    if prompt := st.chat_input("Ask the AI tutor a question"):
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="👨🏻‍🏫"):
            message_placeholder = st.empty()
            with st.spinner("Thinking..."):
                response = send_query_get_response(
                    api_key,
                    st.session_state.messages,
                    kb_docs,
                    effective_model,
                )
            verification = None
            if enable_verify:
                with st.spinner("Verifying (course PDFs + web)…"):
                    verification = verify_tutor_response(
                        api_key,
                        prompt,
                        response,
                        kb_docs,
                        verifier_model=verifier_model,
                    )
            display = format_assistant_display_markdown(response, verification)
            message_placeholder.markdown(display, unsafe_allow_html=True)
            msg = {"role": "assistant", "content": response}
            if verification is not None:
                msg["verification"] = verification
            st.session_state.messages.append(msg)

else:
    st.warning(
        "Add your **OpenRouter API key** above. Get one at "
        "[openrouter.ai/keys](https://openrouter.ai/keys)."
    )
