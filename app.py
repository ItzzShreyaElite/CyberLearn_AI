"""CyberLearn AI — application entry point.

Run with:  streamlit run app.py
"""
from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

import config
from modules import (
    cyber_tutor,
    home_dashboard,
    password_analyzer,
    pdf_assistant,
    phishing_analyzer,
    progress_tracker,
    quiz_generator,
    url_checker,
)

# ── Page config ────────────────────────────────────────────
st.set_page_config(
    page_title="CyberLearn AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _load_css() -> None:
    css_path = Path(__file__).parent / "assets" / "styles.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


_load_css()

# ── Sidebar navigation ─────────────────────────────────────
PAGES = [
    "Home",
    "AI Cyber Tutor",
    "Phishing Analyzer",
    "Password Safety",
    "URL Safety Checker",
    "AI Quiz Generator",
    "PDF Learning Assistant",
    "Learning Progress",
    "About Project",
]

with st.sidebar:
    st.markdown("## 🛡️ CyberLearn AI")
    st.caption(config.active_provider_label())
    page = st.radio("Navigate", PAGES, label_visibility="collapsed")

    st.markdown("---")
    if st.button("🔄 Reset Progress", use_container_width=True):
        progress_tracker.reset()
        st.success("Progress cleared.")
        st.rerun()

    st.markdown("---")
    st.caption("College AI Tools Demonstration • CyberLearn AI v1.0")


# ── Page renderers ─────────────────────────────────────────
def _page_tutor() -> None:
    st.header("🤖 AI Cybersecurity Tutor")
    st.caption(
        "Ask anything about cybersecurity. Answers are educational only — "
        "never offensive or exploit-oriented."
    )
    progress_tracker.record_module_use("tutor")

    if "tutor_history" not in st.session_state:
        st.session_state.tutor_history = []

    if not st.session_state.tutor_history:
        st.markdown("**Try one of these starters:**")
        cols = st.columns(2)
        for i, s in enumerate(cyber_tutor.SUGGESTED_STARTERS):
            with cols[i % 2]:
                if st.button(s, key=f"starter_{i}", use_container_width=True):
                    st.session_state.tutor_history.append(
                        {"role": "user", "content": s}
                    )
                    st.rerun()

    for msg in st.session_state.tutor_history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask a cybersecurity question…")
    if user_input:
        st.session_state.tutor_history.append(
            {"role": "user", "content": user_input}
        )
        with st.chat_message("user"):
            st.markdown(user_input)
        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                answer = cyber_tutor.ask_tutor(
                    user_input, st.session_state.tutor_history[:-1]
                )
            st.markdown(answer)
        st.session_state.tutor_history.append(
            {"role": "assistant", "content": answer}
        )

    if st.session_state.tutor_history:
        if st.button("🗑️ Clear Chat", key="clear_tutor"):
            st.session_state.tutor_history = []
            st.rerun()


def _page_phishing() -> None:
    st.header("🎣 AI Phishing Awareness Analyzer")
    st.caption(
        "Paste a suspicious email, SMS, or message. Analysis is heuristic + AI. "
        "We never claim a message is 100% safe."
    )
    progress_tracker.record_module_use("phishing")

    sample = (
        "Dear Customer, URGENT! Your account will be suspended in 24 hours. "
        "Verify your identity now: http://secure-paypal-login.tk/verify "
        "Enter your password and OTP to confirm."
    )
    col_a, col_b = st.columns([3, 1])
    with col_b:
        if st.button("Load sample", use_container_width=True):
            st.session_state["phishing_input"] = sample

    text = st.text_area(
        "Suspicious message",
        key="phishing_input",
        height=180,
        placeholder="Paste the full email/SMS text here…",
    )

    if st.button("🔍 Analyse Message", type="primary"):
        if not text.strip():
            st.error("Please paste some text first.")
            return
        with st.spinner("Analysing…"):
            report = phishing_analyzer.analyze_message(text)

        badge_cls = {
            "Low": "risk-low", "Medium": "risk-medium", "High": "risk-high"
        }[report.risk]
        st.markdown(
            f'<span class="risk-badge {badge_cls}">'
            f'RISK: {report.risk.upper()} ({report.risk_score}/100)'
            f'</span>',
            unsafe_allow_html=True,
        )
        st.info(report.heuristic_summary)

        if report.indicators:
            st.subheader("⚠️ Warning Indicators")
            for i in report.indicators:
                st.markdown(f"- {i}")

        if report.urls_found:
            st.subheader("🔗 URLs Detected")
            for u in report.urls_found:
                st.code(u, language=None)

        if report.ai_explanation:
            st.subheader("🤖 AI Explanation")
            st.markdown(report.ai_explanation)

        st.caption(
            "Reminder: this is a heuristic assessment for learning. "
            "It cannot guarantee a message is safe."
        )


def _page_password() -> None:
    st.header("🔑 Password Safety Analyzer")
    st.caption(
        "Analysis is 100% local. Your password is never transmitted, "
        "stored, or logged."
    )
    progress_tracker.record_module_use("password")

    pw = st.text_input("Enter a password to test", type="password")
    if pw:
        r = password_analyzer.analyze_password(pw)
        color = password_analyzer.score_color(r.score)

        st.markdown(
            f"""
            <div style="padding:1em;border-radius:12px;
                        background:{color}22;border:1px solid {color};
                        text-align:center;margin-bottom:1em;">
                <div style="font-size:2em;font-weight:800;color:{color};">
                    {r.score}/100
                </div>
                <div style="color:{color};font-weight:600;">{r.label}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.progress(r.score / 100)

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Length", r.length)
        c2.metric("Entropy", f"{r.entropy_bits} bits")
        c3.metric("Charset", "".join([
            "a" if r.has_lower else "",
            "A" if r.has_upper else "",
            "0" if r.has_digit else "",
            "!" if r.has_symbol else "",
        ]) or "—")
        c4.metric("Common?", "Yes" if r.is_common else "No")

        if r.warnings:
            st.subheader("⚠️ Weaknesses")
            for w in r.warnings:
                st.warning(w, icon="⚠️")

        if r.suggestions:
            st.subheader("💡 Suggestions")
            for s in r.suggestions:
                st.info(s, icon="💡")

    st.markdown("---")
    st.markdown("### 🔒 Secure Password Practices")
    st.markdown(
        """
        - Use **12+ characters** or a 4-word passphrase.
        - Never reuse passwords across sites.
        - Use a **password manager** (Bitwarden, 1Password, KeePass).
        - Enable **multi-factor authentication** everywhere possible.
        - Avoid keyboard patterns (qwerty, asdf), personal info, and common words.
        """
    )


def _page_url() -> None:
    st.header("🌐 AI URL Safety Checker")
    st.caption(
        "Heuristic structure analysis plus optional VirusTotal reputation. "
        "Submitted URLs are never opened by this app."
    )
    progress_tracker.record_module_use("url")

    url = st.text_input(
        "URL to check",
        placeholder="https://example.com",
    )
    if st.button("🔍 Check URL", type="primary"):
        if not url.strip():
            st.error("Please enter a URL.")
            return
        with st.spinner("Checking…"):
            report = url_checker.check_url(url)

        badge_cls = {
            "Low": "risk-low", "Medium": "risk-medium", "High": "risk-high"
        }[report.heuristic_band]
        st.markdown(
            f'<span class="risk-badge {badge_cls}">'
            f'HEURISTIC RISK: {report.heuristic_band.upper()} '
            f'({report.heuristic_score}/100)'
            f'</span>',
            unsafe_allow_html=True,
        )

        if report.flags:
            st.subheader("⚠️ Indicators")
            for f in report.flags:
                st.markdown(f"- {f}")
        else:
            st.success("No structural red flags detected by heuristics.")

        st.subheader("🦠 VirusTotal Reputation")
        if not report.vt_checked:
            st.info(
                f"{report.vt_message or 'Not configured.'} "
                "Add `VIRUSTOTAL_API_KEY` to `.env` to enable reputation checks."
            )
        else:
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Malicious", report.vt_malicious)
            c2.metric("Suspicious", report.vt_suspicious)
            c3.metric("Harmless", report.vt_harmless)
            c4.metric("Undetected", report.vt_undetected)
            if report.vt_malicious > 0:
                st.error("VirusTotal reports this URL as malicious.")
            elif report.vt_suspicious > 0:
                st.warning("VirusTotal reports suspicious activity.")
            else:
                st.success("VirusTotal reports no malicious detections.")

        st.caption(
            "Heuristics ≠ confirmed malicious. A 'Low' band does not "
            "guarantee safety. Never open a URL you don't trust."
        )


def _page_quiz() -> None:
    st.header("🧠 AI Cybersecurity Quiz Generator")
    progress_tracker.record_module_use("quiz")

    with st.form("quiz_form"):
        topic = st.selectbox("Topic", quiz_generator.VALID_TOPICS)
        difficulty = st.selectbox(
            "Difficulty", quiz_generator.VALID_DIFFICULTIES, index=0
        )
        count = st.slider("Number of questions", 3, 10, 5)
        submitted = st.form_submit_button("🎯 Generate Quiz", type="primary")

    if submitted:
        with st.spinner("Generating questions…"):
            try:
                quiz = quiz_generator.generate_quiz(topic, difficulty, count)
                st.session_state["quiz"] = quiz
                st.session_state["quiz_answers"] = {}
                st.session_state["quiz_graded"] = False
            except ValueError as e:
                st.error(str(e))

    quiz = st.session_state.get("quiz")
    if not quiz:
        return

    st.markdown(
        f"**Topic:** {quiz.topic} · **Difficulty:** {quiz.difficulty} · "
        f"**Questions:** {len(quiz.questions)}"
    )

    graded = st.session_state.get("quiz_graded", False)
    answers = st.session_state.setdefault("quiz_answers", {})

    for i, q in enumerate(quiz.questions):
        st.markdown(f"**Q{i + 1}. {q.question}**")
        chosen = st.radio(
            f"q_{i}", q.options, key=f"q_radio_{i}",
            index=None, label_visibility="collapsed",
        )
        if chosen is not None:
            answers[i] = q.options.index(chosen)
        st.markdown("")

    if not graded:
        if st.button("✅ Submit Quiz", type="primary"):
            if len(answers) < len(quiz.questions):
                st.warning("Please answer all questions before submitting.")
            else:
                result = quiz_generator.grade_quiz(quiz, answers)
                st.session_state["quiz_graded"] = True
                st.session_state["quiz_result"] = result
                progress_tracker.record_quiz(
                    quiz.topic, quiz.difficulty,
                    result["correct"], result["total"], result["percent"],
                )
                st.rerun()
    else:
        result = st.session_state["quiz_result"]
        st.markdown("---")
        st.subheader("📊 Results")
        c1, c2, c3 = st.columns(3)
        c1.metric("Correct", f"{result['correct']} / {result['total']}")
        c2.metric("Score", f"{result['percent']}%")
        c3.metric("Feedback", result["feedback"].split(".")[0])
        st.info(result["feedback"])

        with st.expander("Review answers"):
            for d in result["detail"]:
                q = quiz.questions[d["index"]]
                icon = "✅" if d["correct"] else "❌"
                st.markdown(f"{icon} **Q{d['index'] + 1}. {q.question}**")
                st.markdown(
                    f"Correct answer: **{q.options[q.correct_index]}**"
                )
                if q.explanation:
                    st.caption(q.explanation)


def _page_pdf() -> None:
    st.header("📄 AI PDF Learning Assistant (RAG)")
    st.caption(
        f"Upload cybersecurity PDFs (max {config.MAX_PDF_MB} MB). "
        "Questions are answered using only the uploaded content."
    )
    progress_tracker.record_module_use("pdf")

    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])
    col1, col2 = st.columns(2)
    with col1:
        if uploaded and st.button("📥 Index PDF", type="primary"):
            with st.spinner("Extracting and indexing…"):
                try:
                    stats = pdf_assistant.ingest_pdf(
                        uploaded.getvalue(), uploaded.name
                    )
                    progress_tracker.record_pdf(uploaded.name)
                    st.success(
                        f"Indexed **{stats['filename']}** — "
                        f"{stats['pages']} pages, {stats['chunks']} chunks."
                    )
                except ValueError as e:
                    st.error(str(e))
                except Exception as e:
                    st.error(f"Unexpected error: {e}")
    with col2:
        if st.button("🗑️ Clear Index"):
            pdf_assistant.clear_index()
            st.success("Vector index cleared.")

    docs = pdf_assistant.list_documents()
    if docs:
        st.markdown("**Indexed documents:**")
        for d in docs:
            st.markdown(f"- 📄 {d}")
    else:
        st.info("No documents indexed yet.")

    st.markdown("---")
    question = st.text_input(
        "Ask a question about your documents",
        placeholder="e.g., What does the document say about symmetric encryption?",
    )
    if st.button("💬 Ask", type="primary") and question.strip():
        with st.spinner("Retrieving and generating…"):
            result = pdf_assistant.ask_pdf(question)
        st.markdown("### Answer")
        st.markdown(result["answer"])
        if result["sources"]:
            with st.expander(f"📚 Sources ({len(result['sources'])})"):
                for s in result["sources"]:
                    st.markdown(
                        f"**{s['source']} — page {s['page']}** "
                        f"(distance {s['distance']})"
                    )
                    st.caption(s["snippet"] + "…")


def _page_progress() -> None:
    st.header("📈 Learning Progress")
    summary = progress_tracker.summary()
    snap = progress_tracker.snapshot()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Quizzes Taken", summary["quizzes_taken"])
    c2.metric("Total Questions", summary["total_questions"])
    c3.metric("Average Score", f"{summary['average_percent']}%")
    c4.metric("PDFs Indexed", summary["pdfs_indexed"])

    st.markdown("---")
    if summary["topic_averages"]:
        st.subheader("📊 Average by Topic")
        for topic, avg in summary["topic_averages"].items():
            st.markdown(f"**{topic}** — {avg}%")
            st.progress(min(avg / 100, 1.0))
        if summary["weakest_topic"]:
            st.warning(
                f"📌 Recommended revision: **{summary['weakest_topic']}** — "
                "this is your lowest-scoring topic."
            )
    else:
        st.info("Take a quiz to see topic-level performance.")

    st.markdown("---")
    st.subheader("🕘 Quiz History")
    if snap["quizzes"]:
        for q in reversed(snap["quizzes"]):
            st.markdown(
                f"- **{q['topic']}** ({q['difficulty']}) — "
                f"{q['score']}/{q['total']} ({q['percent']}%) "
                f"· {q['when'].replace('T', ' ')}"
            )
    else:
        st.caption("No quizzes attempted yet.")

    st.markdown("---")
    st.subheader("🧭 Modules Explored")
    all_modules = ["tutor", "phishing", "password", "url", "quiz", "pdf"]
    for m in all_modules:
        status = "✅" if m in snap["modules_used"] else "⬜"
        st.markdown(f"{status} {m.title()}")


def _page_about() -> None:
    st.header("ℹ️ About CyberLearn AI")
    st.markdown(
        """
        **CyberLearn AI** is an educational platform demonstrating how
        artificial intelligence can be applied to cybersecurity awareness
        and training.

        ### Modules
        - **AI Cyber Tutor** — conversational learning with a safety-first LLM prompt.
        - **Phishing Analyzer** — regex heuristics + optional LLM explanation.
        - **Password Safety** — fully local scoring, entropy estimation, and guidance.
        - **URL Checker** — structural heuristics + optional VirusTotal reputation.
        - **Quiz Generator** — LLM-authored MCQs with strict JSON validation.
        - **PDF Assistant** — RAG pipeline with Hugging Face embeddings and ChromaDB.

        ### Technology Stack
        `Python` · `Streamlit` · `Groq / Gemini / OpenAI` ·
        `LangChain text-splitters` · `Hugging Face embeddings` ·
        `ChromaDB` · `pypdf` · `VirusTotal v3`

        ### Security Posture
        - API keys stored only in `.env` (never in code).
        - Passwords analysed locally, never transmitted or logged.
        - Uploaded PDFs validated by MIME type and size limit.
        - Retrieved document text treated as untrusted (prompt-injection hardened).
        - Submitted URLs are never opened by the application.

        ### Limitations
        - Heuristic phishing/URL analysis cannot guarantee safety.
        - RAG answers are only as good as the uploaded document.
        - Demo mode (no LLM key) uses clearly labelled fallbacks.
        """
    )


# ── Route ──────────────────────────────────────────────────
ROUTES = {
    "Home": home_dashboard.render,
    "AI Cyber Tutor": _page_tutor,
    "Phishing Analyzer": _page_phishing,
    "Password Safety": _page_password,
    "URL Safety Checker": _page_url,
    "AI Quiz Generator": _page_quiz,
    "PDF Learning Assistant": _page_pdf,
    "Learning Progress": _page_progress,
    "About Project": _page_about,
}

ROUTES[page]()