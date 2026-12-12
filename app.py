
import os
import json
import streamlit as st
from dotenv import load_dotenv

from utils.pdf_processor import (
    extract_pdf_content,
    validate_pdf_file
)

from utils.gemini_analyzer import (
    analyze_research_paper
)

from utils.database import (
    init_db,
    save_paper,
    get_all_papers,
    get_paper_by_id,
    delete_paper,
    get_database_statistics
)


# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="PaperAI | Research Analyzer",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

load_dotenv()

init_db()

# Initialize navigation state BEFORE creating widgets.
if "page" not in st.session_state:
    st.session_state["page"] = "Dashboard"

if "paper_data" not in st.session_state:
    st.session_state["paper_data"] = None

if "last_analysis" not in st.session_state:
    st.session_state["last_analysis"] = None

if "last_paper_id" not in st.session_state:
    st.session_state["last_paper_id"] = None

if "selected_paper_id" not in st.session_state:
    st.session_state["selected_paper_id"] = None


# ==================================================
# 2. PREMIUM DARK THEME
# ==================================================

st.markdown("""
<style>

.stApp {
    background: #0B0D14;
    color: #F1F5F9;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1450px;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(
        180deg,
        #111421 0%,
        #0D101A 100%
    );
    border-right: 1px solid #252A3A;
}

section[data-testid="stSidebar"] * {
    color: #E2E8F0;
}

h1, h2, h3 {
    color: #F8FAFC !important;
    letter-spacing: -0.5px;
}

p, label {
    color: #CBD5E1;
}

div[data-testid="stMetric"] {
    background: linear-gradient(
        135deg,
        #171B2A,
        #1D2235
    );
    border: 1px solid #30364A;
    border-radius: 15px;
    padding: 20px;
    transition: all 0.3s ease;
}

div[data-testid="stMetric"]:hover {
    transform: translateY(-4px);
    border-color: #8B5CF6;
    box-shadow: 0 8px 25px rgba(139,92,246,0.12);
}

.stButton > button {
    background: linear-gradient(
        110deg,
        #7C3AED,
        #4F46E5
    );
    color: white;
    border: none;
    border-radius: 10px;
    padding: 0.65rem 1.2rem;
    font-weight: 600;
    transition: all 0.25s ease;
}

.stButton > button:hover {
    transform: translateY(-2px);
    box-shadow: 0 5px 20px rgba(124,58,237,0.35);
    color: white;
    border: none;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: 15px;
    border-color: #30364A;
    background: #141827;
}

div[data-testid="stFileUploader"] {
    background: #151A29;
    border: 1px dashed #7656CF;
    border-radius: 15px;
    padding: 12px;
}

.stTextInput input,
.stTextArea textarea {
    background: #151A29 !important;
    color: white !important;
    border: 1px solid #343B50 !important;
    border-radius: 9px !important;
}

div[data-baseweb="select"] > div {
    background: #151A29;
    border-color: #343B50;
    border-radius: 9px;
}

hr {
    border-color: #292E40;
}

.hero {
    background:
        radial-gradient(
            circle at top right,
            rgba(124,58,237,0.25),
            transparent 40%
        ),
        linear-gradient(
            135deg,
            #17182A,
            #111827
        );
    border: 1px solid #34304F;
    border-radius: 20px;
    padding: 30px;
    margin-bottom: 25px;
    animation: fadeIn 0.7s ease;
}

.hero-title {
    font-size: 35px;
    font-weight: 800;
    background: linear-gradient(
        90deg,
        #FFFFFF,
        #B9A5FF,
        #60A5FA
    );
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}

.hero-description {
    color: #A5B4CF;
    font-size: 15px;
}

.section-label {
    color: #A78BFA;
    font-size: 12px;
    font-weight: 700;
    letter-spacing: 2px;
    text-transform: uppercase;
    margin-bottom: 8px;
}

.status-pill {
    display: inline-block;
    background: rgba(34,197,94,0.12);
    color: #4ADE80;
    border: 1px solid rgba(34,197,94,0.3);
    border-radius: 20px;
    padding: 5px 12px;
    font-size: 12px;
}

@keyframes fadeIn {
    from {
        opacity: 0;
        transform: translateY(12px);
    }
    to {
        opacity: 1;
        transform: translateY(0);
    }
}

@media (max-width: 768px) {
    .hero {
        padding: 20px;
    }

    .hero-title {
        font-size: 26px;
    }

    .block-container {
        padding-left: 1rem;
        padding-right: 1rem;
    }
}

</style>
""", unsafe_allow_html=True)


# ==================================================
# 3. HELPER FUNCTIONS
# ==================================================

def get_api_key():
    """Read Gemini API key securely."""

    api_key = os.getenv("GEMINI_API_KEY")

    try:
        api_key = st.secrets.get(
            "GEMINI_API_KEY",
            api_key
        )
    except Exception:
        pass

    return api_key


def get_gemini_model():
    """Read Gemini model configuration."""

    model = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    try:
        model = st.secrets.get(
            "GEMINI_MODEL",
            model
        )
    except Exception:
        pass

    return model


def navigate_to(page_name):
    """Safely navigate using a Streamlit callback."""

    st.session_state["page"] = page_name


def navigate_to_paper(page_name, paper_id):
    """Navigate to a particular paper's analysis."""

    st.session_state["selected_paper_id"] = paper_id
    st.session_state["page"] = page_name


def render_hero(title, description):
    """Render the page hero section."""

    hero_html = (
        '<div class="hero">'
        '<div class="section-label">'
        'PAPERAI RESEARCH WORKSPACE'
        '</div>'
        '<div class="hero-title">'
        f'{title}'
        '</div>'
        '<div class="hero-description">'
        f'{description}'
        '</div>'
        '</div>'
    )

    st.markdown(hero_html, unsafe_allow_html=True)


def render_analysis(analysis):
    """Display complete AI research analysis."""

    st.markdown("### Executive Summary")
    st.write(
        analysis.get("summary", "Not available")
    )

    st.divider()

    st.markdown("### Research Objectives")

    for item in analysis.get("objectives", []):
        st.markdown(f"- {item}")

    st.markdown("### Key Findings")

    for item in analysis.get("key_findings", []):
        st.markdown(f"- {item}")

    st.divider()

    st.markdown("### Research Methodology")

    methodology = analysis.get("methodology", {})

    if isinstance(methodology, dict):

        st.write(
            methodology.get(
                "approach",
                "Not explicitly stated"
            )
        )

        st.markdown("**Techniques**")

        for item in methodology.get("techniques", []):
            st.markdown(f"- {item}")

        st.markdown("**Tools**")

        for item in methodology.get("tools", []):
            st.markdown(f"- {item}")

    st.divider()

    st.markdown("### Experimental Results")

    for item in analysis.get("results", []):
        st.markdown(f"- {item}")

    st.markdown("### Research Limitations")

    for item in analysis.get("limitations", []):
        st.markdown(f"- {item}")

    st.markdown("### Research Gaps")

    for item in analysis.get("research_gaps", []):
        st.markdown(f"- {item}")

    st.markdown("### Future Research Directions")

    for item in analysis.get("future_directions", []):
        st.markdown(f"- {item}")

    st.divider()

    st.markdown("### Important Keywords")

    keywords = analysis.get("keywords", [])

    if keywords:
        st.write(" · ".join(keywords))

    st.markdown("### Overall Research Contribution")

    st.write(
        analysis.get(
            "contribution",
            "Not available"
        )
    )


def paper_label(paper):

    title = paper.get("title") or "Untitled Paper"

    return f"#{paper['id']} — {title[:75]}"


# ==================================================
# 4. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.markdown(
        "<h2 style='color:#A78BFA;'>📚 PAPER.AI</h2>",
        unsafe_allow_html=True
    )

    st.caption("INTELLIGENT RESEARCH WORKSPACE")

    st.divider()

    navigation_options = [
        "Dashboard",
        "Upload Paper",
        "Paper Library",
        "Research Insights"
    ]

    # The page state is initialized above.
    # Button callbacks can safely update this key.

    page = st.radio(
        "NAVIGATION",
        navigation_options,
        key="page",
        label_visibility="visible"
    )

    st.divider()

    st.markdown("### AI Engine")

    st.markdown(
        '<span class="status-pill">● Gemini Integration</span>',
        unsafe_allow_html=True
    )

    st.caption("PDF Processing · SQLite Storage")

    st.divider()

    st.caption("PAPER.AI v1.0.0")
    st.caption("Research made intelligent.")


# ==================================================
# 5. DASHBOARD PAGE
# ==================================================

if page == "Dashboard":

    render_hero(
        "Research Dashboard",
        "Your intelligent workspace for academic research and paper analysis."
    )

    stats = get_database_statistics()
    papers = get_all_papers()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Papers",
        stats["total_papers"]
    )

    col2.metric(
        "Total Pages",
        stats["total_pages"]
    )

    col3.metric(
        "Total Words",
        f'{stats["total_words"]:,}'
    )

    col4.metric(
        "AI Analyses",
        stats["total_papers"]
    )

    st.markdown("## Welcome to PaperAI")

    st.write(
        "Upload your research papers and let Gemini "
        "identify important findings, research gaps, "
        "methodologies and future directions."
    )

    col1, col2 = st.columns(2)

    with col1:

        with st.container(border=True):

            st.markdown("### 📄 Upload Research Paper")

            st.write(
                "Upload a PDF and generate a detailed AI analysis."
            )

            st.button(
                "Upload a Paper →",
                key="dashboard_upload",
                on_click=navigate_to,
                args=("Upload Paper",)
            )

    with col2:

        with st.container(border=True):

            st.markdown("### 📚 Explore Paper Library")

            st.write(
                "Access and search your previously analyzed papers."
            )

            st.button(
                "Open Library →",
                key="dashboard_library",
                on_click=navigate_to,
                args=("Paper Library",)
            )

    st.markdown("## Recently Analyzed Papers")

    if papers:

        for paper in papers[:5]:

            with st.container(border=True):

                st.markdown(f"**{paper['title']}**")

                st.caption(
                    f"Authors: {paper['authors'] or 'Unknown'}"
                    f" · Pages: {paper['page_count']}"
                    f" · Date: {paper['uploaded_at']}"
                )

    else:

        st.info(
            "Your research library is empty. "
            "Upload your first research paper to get started."
        )


# ==================================================
# 6. UPLOAD PAPER PAGE
# ==================================================

elif page == "Upload Paper":

    render_hero(
        "Analyze Research Paper",
        "Upload your academic PDF and generate intelligent research insights."
    )

    uploaded_file = st.file_uploader(
        "Upload your research paper",
        type=["pdf"],
        accept_multiple_files=False,
        help="Upload a PDF research paper.",
        key="research_pdf_uploader"
    )

    if uploaded_file:

        # Reset previous results when a different PDF is uploaded.

        upload_signature = (
            uploaded_file.name,
            uploaded_file.size
        )

        if st.session_state.get("upload_signature") != upload_signature:

            st.session_state["upload_signature"] = upload_signature
            st.session_state["paper_data"] = None
            st.session_state["last_analysis"] = None
            st.session_state["last_paper_id"] = None

        if not validate_pdf_file(uploaded_file):

            st.error("Please upload a valid PDF file.")

        else:

            st.success(
                f"Uploaded successfully: {uploaded_file.name}"
            )

            if st.button(
                "Extract Paper Information",
                key="extract_pdf",
                use_container_width=True
            ):

                try:

                    with st.spinner(
                        "Extracting PDF content and metadata..."
                    ):

                        paper_data = extract_pdf_content(
                            uploaded_file
                        )

                    st.session_state["paper_data"] = paper_data

                    st.success(
                        "PDF extraction completed successfully!"
                    )

                except Exception as error:

                    st.error(
                        f"PDF extraction failed: {error}"
                    )

            paper_data = st.session_state.get("paper_data")

            if paper_data:

                st.divider()

                st.markdown("## Extracted Paper Information")

                st.markdown(
                    f"### {paper_data['title']}"
                )

                st.write(
                    f"**Authors:** {paper_data['authors']}"
                )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Pages",
                    paper_data["page_count"]
                )

                col2.metric(
                    "Words",
                    f"{paper_data['word_count']:,}"
                )

                col3.metric(
                    "Text Length",
                    f"{len(paper_data['full_text']):,}"
                )

                with st.expander("View Abstract"):

                    st.write(
                        paper_data["abstract"]
                    )

                with st.expander("View Extracted Text"):

                    st.text(
                        paper_data["full_text"][:12000]
                    )

                st.divider()

                if st.button(
                    "✨ Generate AI Research Analysis",
                    key="generate_analysis",
                    type="primary",
                    use_container_width=True
                ):

                    api_key = get_api_key()

                    if not api_key:

                        st.error(
                            "Gemini API key is missing. "
                            "Configure GEMINI_API_KEY in "
                            ".streamlit/secrets.toml."
                        )

                    else:

                        try:

                            with st.spinner(
                                "Gemini is analyzing your research paper..."
                            ):

                                analysis = analyze_research_paper(
                                    paper_text=paper_data["full_text"],
                                    api_key=api_key,
                                    model=get_gemini_model()
                                )

                            with st.spinner(
                                "Saving paper and analysis..."
                            ):

                                paper_id = save_paper(
                                    paper_data,
                                    analysis
                                )

                            st.session_state["last_analysis"] = analysis

                            st.session_state["last_paper_id"] = paper_id

                            st.success(
                                "Research analysis completed and saved!"
                            )

                            st.balloons()

                        except Exception as error:

                            st.error(
                                f"Analysis failed: {error}"
                            )

                analysis = st.session_state.get("last_analysis")

                if analysis:

                    st.divider()

                    st.markdown("## AI Research Analysis")

                    render_analysis(analysis)

                    st.download_button(
                        "Download Analysis as JSON",
                        data=json.dumps(
                            analysis,
                            indent=4,
                            ensure_ascii=False
                        ),
                        file_name="research_analysis.json",
                        mime="application/json",
                        use_container_width=True
                    )


# ==================================================
# 7. PAPER LIBRARY PAGE
# ==================================================

elif page == "Paper Library":

    render_hero(
        "Research Library",
        "Search, explore and manage your analyzed research papers."
    )

    search_query = st.text_input(
        "🔍 Search research papers",
        placeholder="Search by title, author or abstract..."
    )

    papers = get_all_papers(search_query)

    st.caption(f"{len(papers)} paper(s) found")

    if papers:

        for paper in papers:

            with st.container(border=True):

                st.markdown(
                    f"### {paper['title']}"
                )

                st.caption(
                    f"Authors: {paper['authors'] or 'Unknown'}"
                )

                col1, col2, col3 = st.columns(3)

                col1.write(
                    f"📄 {paper['page_count']} pages"
                )

                col2.write(
                    f"📝 {paper['word_count']:,} words"
                )

                col3.write(
                    f"📅 {paper['uploaded_at']}"
                )

                st.button(
                    "View Full Analysis",
                    key=f"view_{paper['id']}",
                    on_click=navigate_to_paper,
                    args=(
                        "Research Insights",
                        paper["id"]
                    )
                )

    else:

        st.info(
            "No matching research papers found."
        )


# ==================================================
# 8. RESEARCH INSIGHTS PAGE
# ==================================================

elif page == "Research Insights":

    render_hero(
        "Research Insights",
        "Explore detailed AI-generated findings and research opportunities."
    )

    papers = get_all_papers()

    if not papers:

        st.info(
            "No analyzed papers are available yet. "
            "Upload a research paper first."
        )

    else:

        selected_id = st.session_state.get(
            "selected_paper_id"
        )

        paper_options = {
            paper_label(paper): paper["id"]
            for paper in papers
        }

        option_labels = list(paper_options.keys())

        default_index = 0

        if selected_id in paper_options.values():

            default_index = list(
                paper_options.values()
            ).index(selected_id)

        selected_label = st.selectbox(
            "Select a research paper",
            option_labels,
            index=default_index,
            key="insights_paper_selector"
        )

        selected_paper_id = paper_options[selected_label]

        paper = get_paper_by_id(selected_paper_id)

        if paper:

            st.markdown(
                f"## {paper['title']}"
            )

            st.write(
                f"**Authors:** {paper['authors']}"
            )

            st.caption(
                f"Uploaded: {paper['uploaded_at']}"
            )

            st.divider()

            analysis = paper.get("analysis", {})

            if analysis:

                render_analysis(analysis)

                st.download_button(
                    "Download Analysis JSON",
                    data=json.dumps(
                        analysis,
                        indent=4,
                        ensure_ascii=False
                    ),
                    file_name=f"paper_{paper['id']}_analysis.json",
                    mime="application/json"
                )

            else:

                st.warning(
                    "No AI analysis is saved for this paper."
                )

            st.divider()

            with st.expander("View Original Abstract"):

                st.write(paper["abstract"])

            with st.expander("View Full Extracted Text"):

                st.text(paper["full_text"])

            st.divider()

            st.markdown("### Manage Paper")

            confirm_delete = st.checkbox(
                "I understand that deleting this paper is permanent.",
                key=f"confirm_delete_{paper['id']}"
            )

            if st.button(
                "🗑️ Delete Research Paper",
                disabled=not confirm_delete,
                key=f"delete_{paper['id']}"
            ):

                if delete_paper(paper["id"]):

                    st.session_state.pop(
                        "selected_paper_id",
                        None
                    )

                    st.session_state.pop(
                        "insights_paper_selector",
                        None
                    )

                    st.success(
                        "Paper deleted successfully."
                    )

                    st.rerun()

                else:

                    st.error(
                        "Unable to delete this paper."
                    )


# ==================================================
# 9. FOOTER
# ==================================================

st.divider()

st.markdown(
    """
    <div style="
        text-align:center;
        color:#64748B;
        font-size:12px;
        padding:15px;
    ">
        PAPER.AI · LLM RESEARCH PAPER ANALYZER<br>
        Built with Python · Streamlit · Gemini · SQLite
    </div>
    """,
    unsafe_allow_html=True
)
