"""Home dashboard — landing page and module discovery."""
from __future__ import annotations

import streamlit as st

import config
from modules import progress_tracker


MODULES = [
    ("🤖", "AI Cyber Tutor", "Ask any cybersecurity question — networking, crypto, malware, phishing, authentication, and more.", "AI Cyber Tutor"),
    ("🎣", "Phishing Analyzer", "Paste a suspicious email or SMS to see warning indicators and a risk band.", "Phishing Analyzer"),
    ("🔑", "Password Safety", "Analyse password strength entirely on your device — nothing is transmitted.", "Password Safety"),
    ("🌐", "URL Safety Checker", "Heuristic + optional VirusTotal reputation for any URL — never opened.", "URL Safety Checker"),
    ("🧠", "AI Quiz Generator", "Generate cybersecurity MCQs at beginner, intermediate, or advanced levels.", "AI Quiz Generator"),
    ("📄", "PDF Learning Assistant", "Upload notes and ask questions — grounded answers with source citations.", "PDF Learning Assistant"),
]


def render() -> None:
    st.markdown(
        f"""
        <div class="hero">
            <h1>🛡️ CyberLearn AI</h1>
            <p class="hero-sub">Intelligent Cybersecurity Learning & Awareness Assistant</p>
            <p class="hero-badge">{config.active_provider_label()}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    summary = progress_tracker.summary()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Quizzes Taken", summary["quizzes_taken"])
    c2.metric("Average Score", f"{summary['average_percent']}%")
    c3.metric("Modules Explored", f"{summary['modules_used']} / 6")
    c4.metric("PDFs Indexed", summary["pdfs_indexed"])

    st.markdown("---")
    st.subheader("Explore the Modules")

    cols = st.columns(3)
    for i, (icon, title, desc, _key) in enumerate(MODULES):
        with cols[i % 3]:
            st.markdown(
                f"""
                <div class="module-card">
                    <div class="module-icon">{icon}</div>
                    <h4>{title}</h4>
                    <p>{desc}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("---")
    st.subheader("Getting Started")
    st.markdown(
        """
        1. Pick a module from the sidebar on the left.
        2. Configure your LLM key in `.env` for live AI responses — otherwise you'll see **Demo Mode** banners.
        3. Try the **Phishing Analyzer** first — it works fully without any API key.
        4. Upload any cybersecurity PDF in the **PDF Learning Assistant** to unlock grounded Q&A.
        """
    )

    if not config.llm_is_configured():
        st.warning(
            "**Demo Mode active.** No LLM API key detected. "
            "Add `GROQ_API_KEY`, `GEMINI_API_KEY`, or `OPENAI_API_KEY` to `.env` "
            "to enable live AI responses. Heuristic features still work fully.",
            icon="⚠️",
        )