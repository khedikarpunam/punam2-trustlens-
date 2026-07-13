import os
import streamlit as st
import pdfplumber

from resume_analyzer import calculate_ats_score, get_resume_suggestions, extract_skills
from job_matcher import calculate_match_score, get_skill_compatibility
from career_recommender import recommend_careers
from skill_gap import analyze_skill_gap
from company_trust import calculate_trust_score

# ─────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="TrustLens — AI Resume Analyzer & Job Platform",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Predefined database of career roles and required skills
ROLE_SKILLS_DB = {
    "Data Scientist": {
        "required": ["python", "sql", "pandas", "numpy", "scikit-learn", "statistics", "data analysis"],
        "advanced": ["machine learning", "deep learning", "nlp", "tableau", "spark"],
        "roadmap": [
            "Learn Python & basic libraries (Pandas, Numpy)",
            "Understand Statistics & Probability concepts",
            "Learn Machine Learning algorithms with Scikit-Learn",
            "Master SQL for data extraction",
            "Build Data Science projects and deploy them"
        ],
        "projects": [
            "Predictive Modeling on Housing Prices using Regression",
            "Customer Segmentation using K-Means Clustering",
            "Sentiment Analysis on Product Reviews using NLP"
        ],
        "resources": {
            "Courses": "Coursera Data Science Specialization, Kaggle Learn",
            "Books": "Introduction to Statistical Learning (ISLR)"
        }
    },
    "Machine Learning Engineer": {
        "required": ["python", "machine learning", "deep learning", "numpy", "tensorflow", "pytorch", "git"],
        "advanced": ["nlp", "computer vision", "docker", "kubernetes", "aws", "mlflow"],
        "roadmap": [
            "Master Python & Software Engineering principles",
            "Learn Machine Learning theory and frameworks (Scikit-Learn)",
            "Deep Dive into Deep Learning (TensorFlow or PyTorch)",
            "Learn MLOps practices (Docker, MLflow, CI/CD)",
            "Build end-to-end ML pipelines"
        ],
        "projects": [
            "Image Classification Web App using PyTorch and FastAPI",
            "End-to-End MLOps Pipeline using MLflow and Docker",
            "Fine-Tuning Transformer Models for Text Summarization"
        ],
        "resources": {
            "Courses": "DeepLearning.AI ML/DL Specialization",
            "Books": "Hands-On Machine Learning with Scikit-Learn, Keras, and TensorFlow"
        }
    },
    "Frontend Developer": {
        "required": ["html", "css", "javascript", "react", "git", "bootstrap"],
        "advanced": ["typescript", "next.js", "tailwind css", "webpack", "redux"],
        "roadmap": [
            "Learn HTML & CSS basics and layout systems (Flexbox, Grid)",
            "Master JavaScript (ES6+ features, Async/Await)",
            "Learn Git & Version Control",
            "Learn a modern frontend framework (React, Vue, or Angular)",
            "Understand State Management and API Integration"
        ],
        "projects": [
            "Responsive Portfolio Website using HTML, CSS, and JS",
            "E-commerce Product Dashboard using React and Tailwind",
            "Collaborative Task Manager App with Realtime Sync"
        ],
        "resources": {
            "Courses": "freeCodeCamp Frontend Path, Jonas Schmedtmann's JS Course",
            "Books": "You Don't Know JS (Book Series)"
        }
    },
    "Backend Developer": {
        "required": ["python", "sql", "django", "flask", "postgresql", "rest api", "git"],
        "advanced": ["fastapi", "docker", "redis", "mongodb", "system design", "microservices"],
        "roadmap": [
            "Choose a backend language (Python, Node.js, Go) and master it",
            "Learn relational databases and SQL (PostgreSQL, MySQL)",
            "Learn a web framework (Flask, Django, Express)",
            "Master REST API design and Authentication (JWT, OAuth)",
            "Learn caching, message queues, and basic deployment"
        ],
        "projects": [
            "RESTful API for Blogging Platform with Authentication",
            "Realtime Chat Application Backend using WebSockets",
            "E-commerce API with Redis Caching and Stripe Payment Gateway"
        ],
        "resources": {
            "Courses": "The Complete Node.js/Python Developer Course",
            "Books": "Designing Data-Intensive Applications by Martin Kleppmann"
        }
    },
    "Full Stack Developer": {
        "required": ["html", "css", "javascript", "react", "node.js", "express", "mongodb", "git"],
        "advanced": ["typescript", "next.js", "docker", "aws", "postgresql", "graphql"],
        "roadmap": [
            "Learn Frontend fundamentals (HTML, CSS, JS)",
            "Master React for building UI components",
            "Learn Node.js & Express for backend services",
            "Understand databases (MongoDB, PostgreSQL)",
            "Combine Frontend and Backend to build and deploy MERN Stack apps"
        ],
        "projects": [
            "MERN Stack Social Media Web Application",
            "Job Portal Website with Resume Parsing and Apply Flow",
            "SaaS Subscription Platform with Analytics Dashboard"
        ],
        "resources": {
            "Courses": "Full Stack Open (University of Helsinki), Odin Project",
            "Books": "Eloquent JavaScript"
        }
    },
    "DevOps Engineer": {
        "required": ["bash", "shell", "docker", "git", "linux", "jenkins", "aws"],
        "advanced": ["kubernetes", "terraform", "ansible", "ci/cd", "gcp", "prometheus"],
        "roadmap": [
            "Master Linux administration & Shell scripting",
            "Learn Git & CI/CD pipeline automation (Jenkins, GitHub Actions)",
            "Learn Containerization with Docker",
            "Learn Container Orchestration with Kubernetes",
            "Understand Infrastructure as Code (Terraform) and Cloud (AWS/GCP)"
        ],
        "projects": [
            "Automated CI/CD Pipeline for a Web App using GitHub Actions and AWS S3",
            "Kubernetes Cluster Deployment of a Microservices Application",
            "Infrastructure provisioning using Terraform on AWS"
        ],
        "resources": {
            "Courses": "KodeKloud DevOps paths, AWS Solutions Architect certifications",
            "Books": "The Phoenix Project, Site Reliability Engineering (SRE) Book"
        }
    },
    "Data Analyst": {
        "required": ["sql", "excel", "python", "pandas", "tableau", "communication"],
        "advanced": ["power bi", "looker", "statistics", "data warehousing", "r"],
        "roadmap": [
            "Master advanced Excel features (Pivot tables, VLOOKUP)",
            "Deep dive into SQL for database querying",
            "Learn data visualization tools (Tableau or Power BI)",
            "Learn basic Python for data manipulation (Pandas, Numpy)",
            "Build analytics dashboards and business reports"
        ],
        "projects": [
            "Interactive Sales Performance Dashboard in Tableau",
            "Exploratory Data Analysis (EDA) on Covid-19 Dataset using Python",
            "SQL queries for Customer Retention and Cohort Analysis"
        ],
        "resources": {
            "Courses": "Google Data Analytics Professional Certificate",
            "Books": "Storytelling with Data by Cole Nussbaumer Knaflic"
        }
    }
}

# Helper to extract text from files
def extract_text_from_uploaded_file(uploaded_file):
    if uploaded_file is None:
        return ""
    
    file_name = uploaded_file.name
    if file_name.endswith('.pdf'):
        try:
            with pdfplumber.open(uploaded_file) as pdf:
                text = ""
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                return text.strip()
        except Exception as e:
            st.error(f"Error reading PDF file: {e}")
            return ""
    elif file_name.endswith('.txt'):
        try:
            return str(uploaded_file.read(), "utf-8").strip()
        except Exception as e:
            st.error(f"Error reading Text file: {e}")
            return ""
    else:
        st.error("Unsupported file format! Please upload PDF or TXT.")
        return ""

# Helper to render skills tags
def render_skills_chips(skills_list, color_class="gray"):
    if not skills_list:
        st.write("*No skills identified.*")
        return
    
    colors = {
        "green": ("#e6f4ea", "#137333"),
        "red": ("#fce8e6", "#c5221f"),
        "blue": ("#e8f0fe", "#1a73e8"),
        "gray": ("#f1f3f4", "#3c4043")
    }
    bg, fg = colors.get(color_class, colors["gray"])
    
    html = '<div style="display: flex; flex-wrap: wrap; gap: 8px;">'
    for skill in skills_list:
        html += f'<span style="background-color: {bg}; color: {fg}; padding: 6px 12px; border-radius: 16px; font-size: 14px; font-weight: 500; border: 1px solid rgba(0,0,0,0.05);">{skill}</span>'
    html += '</div>'
    st.markdown(html, unsafe_allow_html=True)

# ─────────────────────────────────────────────
# CUSTOM AESTHETIC STYLING
# ─────────────────────────────────────────────
st.markdown("""
    <style>
        .main-header {
            font-size: 2.5rem;
            font-weight: 800;
            color: #1E293B;
            margin-bottom: 0.5rem;
        }
        .subheader {
            font-size: 1.1rem;
            color: #64748B;
            margin-bottom: 2rem;
        }
        .card {
            background-color: #FFFFFF;
            border-radius: 12px;
            padding: 24px;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05), 0 2px 4px -1px rgba(0, 0, 0, 0.03);
            border: 1px solid #E2E8F0;
            margin-bottom: 20px;
        }
    </style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────
# SIDEBAR NAVIGATION
# ─────────────────────────────────────────────
st.sidebar.markdown("<h2 style='color:#1E3A8A;margin-bottom:0;'>🔍 TrustLens</h2>", unsafe_allow_html=True)
st.sidebar.caption("AI Resume Intelligence Platform")
st.sidebar.divider()

page = st.sidebar.radio(
    "Go To:",
    [
        "📄 Resume Analyzer & ATS",
        "🎯 Job Matcher",
        "🧭 Career Recommender",
        "🏢 Company Trust Checker"
    ]
)

st.sidebar.divider()
st.sidebar.caption("TrustLens Student Project © 2026")

# ─────────────────────────────────────────────
# PAGE 1: RESUME ANALYZER & ATS SCORE
# ─────────────────────────────────────────────
if page == "📄 Resume Analyzer & ATS":
    st.markdown('<div class="main-header">📄 Resume Analyzer & ATS Score</div>', unsafe_allow_html=True)
    st.markdown('<div class="subheader">Upload your resume and select a target role to calculate your compatibility score and get tailored resume suggestions.</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col1:
        st.markdown("### 📥 Step 1: Upload Resume")
        uploaded_file = st.file_uploader("Upload Resume (PDF or TXT)", type=["pdf", "txt"])
        
        st.markdown("### 💼 Step 2: Target Role")
        target_role = st.selectbox("Select Target Role:", list(ROLE_SKILLS_DB.keys()))
        
        analyze_btn = st.button("Start AI Analysis", type="primary", use_container_width=True)
        
    with col2:
        if analyze_btn and uploaded_file is not None:
            with st.spinner("Extracting text and analyzing skills..."):
                resume_text = extract_text_from_uploaded_file(uploaded_file)
                
                if resume_text:
                    result = calculate_ats_score(resume_text, target_role, ROLE_SKILLS_DB)
                    score = result["ats_score"]
                    
                    st.markdown("### 📊 Analysis Results")
                    
                    # Score Card
                    with st.container(border=True):
                        st.markdown(f"<h3 style='margin:0; text-align:center;'>ATS Score: {score}%</h3>", unsafe_allow_html=True)
                        st.progress(score / 100.0)
                        
                        if score >= 75:
                            st.success("🎉 Excellent Match! Your resume is highly optimized for this role.")
                        elif score >= 50:
                            st.warning("⚡ Fair Match. Adding some missing skills can significantly improve your rating.")
                        else:
                            st.error("🚨 Weak Match. Your resume needs substantial updates to clear automated screens.")
                    
                    st.write("")
                    
                    # Tabs for details
                    tab1, tab2, tab3, tab4 = st.tabs([
                        "✅ Matched Skills", 
                        "❌ Missing Skills", 
                        "➕ Extra Skills", 
                        "💡 Suggestions"
                    ])
                    
                    with tab1:
                        st.write("Skills found in your resume matching the role requirements:")
                        render_skills_chips(result["matched_skills"], "green")
                        
                    with tab2:
                        st.write("Important skills you should consider adding:")
                        render_skills_chips(result["missing_skills"], "red")
                        
                    with tab3:
                        st.write("Other professional skills detected:")
                        render_skills_chips(result["extra_skills"], "blue")
                        
                    with tab4:
                        st.write("Actionable ways to improve your resume score:")
                        suggestions = get_resume_suggestions(result["missing_skills"])
                        for sug in suggestions:
                            st.markdown(f"- {sug}")
        elif analyze_btn and uploaded_file is None:
            st.error("Please upload a resume file first!")
        else:
            st.info("Upload your resume and click 'Start AI Analysis' to see the metrics.")

# ─────────────────────────────────────────────
# PAGE 2: JOB MATCHER
# ─────────────────────────────────────────────
elif page == "🎯 Job Matcher":
    st.markdown('<div class="main-header">🎯 Job Description Matcher</div>', unsafe_allow_html=True)
    st.markdown('<div class="subheader">Verify how well your resume matches a specific job description. We compare vocabulary overlap and exact skills.</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col1:
        st.markdown("### 📄 Upload Resume")
        uploaded_resume = st.file_uploader("Upload Resume (PDF or TXT)", type=["pdf", "txt"], key="jd_resume")
        
        st.markdown("### 📋 Paste Job Description")
        jd_text = st.text_area("Paste Job Description / Requirements here:", height=250, placeholder="We are looking for a Software Engineer with experience in Python, Django...")
        
        match_btn = st.button("Calculate Match Score", type="primary", use_container_width=True)
        
    with col2:
        if match_btn and uploaded_resume is not None and jd_text.strip():
            with st.spinner("Calculating semantic and skill compatibility..."):
                resume_text = extract_text_from_uploaded_file(uploaded_resume)
                
                if resume_text:
                    match_score = calculate_match_score(resume_text, jd_text)
                    comp = get_skill_compatibility(resume_text, jd_text)
                    
                    st.markdown("### 📊 Compatibility Report")
                    
                    # Match score gauge
                    with st.container(border=True):
                        st.markdown(f"<h3 style='margin:0; text-align:center;'>Job Match Score: {match_score}%</h3>", unsafe_allow_html=True)
                        st.progress(match_score / 100.0)
                        
                        if match_score >= 70:
                            st.success("🔥 High Compatibility! Your profile is a strong fit for this description.")
                        elif match_score >= 40:
                            st.warning("⚠️ Moderate Compatibility. Tailor your resume key phrases to match this JD.")
                        else:
                            st.error("📉 Low Compatibility. Major skill gap identified between resume and JD.")
                            
                    st.write("")
                    
                    # Skills details
                    st.markdown("#### Skill Compatibility Breakdown")
                    st.markdown(f"**Matched Skills ({comp['matched_count']}/{comp['total_jd_skills']}):**")
                    render_skills_chips(comp["matched"], "green")
                    
                    st.markdown(f"**Missing Skills Needed:**")
                    render_skills_chips(comp["missing"], "red")
                    
                    st.markdown(f"**Additional Skills Found:**")
                    render_skills_chips(comp["extra"], "blue")
        elif match_btn:
            if uploaded_resume is None:
                st.error("Please upload a resume file!")
            if not jd_text.strip():
                st.error("Please paste a job description!")
        else:
            st.info("Provide your resume and a job description to calculate compatibility.")

# ─────────────────────────────────────────────
# PAGE 3: CAREER RECOMMENDER
# ─────────────────────────────────────────────
elif page == "🧭 Career Recommender":
    st.markdown('<div class="main-header">🧭 Career Path Recommender</div>', unsafe_allow_html=True)
    st.markdown('<div class="subheader">Input your current skills (or let us parse them from your resume) to see matching career paths and detailed gap analyses.</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col1:
        st.markdown("### 📥 Step 1: Input Your Skills")
        
        # Option to load from resume
        uploaded_resume_for_skills = st.file_uploader(
            "Optional: Upload Resume to auto-extract skills", 
            type=["pdf", "txt"], 
            key="recommender_resume"
        )
        
        auto_skills = []
        if uploaded_resume_for_skills is not None:
            r_text = extract_text_from_uploaded_file(uploaded_resume_for_skills)
            auto_skills = extract_skills(r_text)
            st.success(f"Extracted {len(auto_skills)} skills from resume!")
            
        skills_input = st.text_area(
            "Or enter skills manually (comma-separated):",
            value=", ".join(auto_skills) if auto_skills else "python, sql, git, communication",
            placeholder="python, javascript, html, css..."
        )
        
        find_btn = st.button("Find Matching Career Paths", type="primary", use_container_width=True)
        
    with col2:
        if find_btn and skills_input.strip():
            user_skills = [s.strip().lower() for s in skills_input.split(",") if s.strip()]
            recommendations = recommend_careers(user_skills, ROLE_SKILLS_DB)
            
            st.markdown("### 🧭 Recommended Roles")
            
            for rec in recommendations:
                role_name = rec["role"]
                match = rec["match_pct"]
                timeline = rec["timeline"]
                
                with st.expander(f"**{role_name}** — Match Score: **{match}%** ({timeline})"):
                    # Gap analysis
                    gap_data = analyze_skill_gap(user_skills, role_name, ROLE_SKILLS_DB)
                    
                    col_l, col_r = st.columns(2)
                    with col_l:
                        st.markdown("**Matched Skills:**")
                        render_skills_chips(gap_data["current_matching"], "green")
                    with col_r:
                        st.markdown("**Skills to Learn:**")
                        render_skills_chips(gap_data["missing_skills"], "red")
                    
                    st.divider()
                    
                    st.markdown("#### 🗺️ Study Roadmap")
                    for step in gap_data["roadmap"]:
                        st.markdown(f"- {step}")
                        
                    st.markdown("#### 🛠️ Recommended Projects")
                    for project in gap_data["projects"]:
                        st.markdown(f"- {project}")
                        
                    st.markdown("#### 📚 Learning Resources")
                    res = gap_data["resources"]
                    for k, v in res.items():
                        st.markdown(f"**{k}:** {v}")
        elif find_btn:
            st.error("Please enter some skills first!")
        else:
            st.info("Input your skills and click 'Find Matching Career Paths' to view analysis.")

# ─────────────────────────────────────────────
# PAGE 4: COMPANY TRUST CHECKER
# ─────────────────────────────────────────────
elif page == "🏢 Company Trust Checker":
    st.markdown('<div class="main-header">🏢 Company Trust Checker</div>', unsafe_allow_html=True)
    st.markdown('<div class="subheader">Verify the trustworthiness of a company before applying. We perform multi-factor trust verification based on web availability, SSL protection, and domain emails.</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1], gap="large")
    
    with col1:
        st.markdown("### 🏢 Employer Details")
        company_name = st.text_input("Company Name:", placeholder="e.g. Google, TechCorp")
        website = st.text_input("Company Website URL:", placeholder="e.g. techcorp.com, fakejobs.xyz")
        email = st.text_input("Recruiter / Contact Email:", placeholder="e.g. careers@techcorp.com, jobs-techcorp@gmail.com")
        
        verify_btn = st.button("Verify Company Legitimacy", type="primary", use_container_width=True)
        
    with col2:
        if verify_btn:
            if not company_name.strip():
                st.error("Please enter a Company Name!")
            else:
                with st.spinner("Analyzing domain and contact info..."):
                    res = calculate_trust_score(company_name, website, email)
                    score = res["trust_score"]
                    risk = res["risk_level"]
                    
                    st.markdown("### 📊 Security & Trust Analysis")
                    
                    # Trust Score Metric Card
                    with st.container(border=True):
                        st.markdown(f"<h3 style='margin:0; text-align:center;'>Trust Score: {score}/100</h3>", unsafe_allow_html=True)
                        st.progress(score / 100.0)
                        
                        if risk == "Low Risk":
                            st.success("🟢 Low Risk: This employer passes key verification tests.")
                        elif risk == "Medium Risk":
                            st.warning("🟡 Medium Risk: Minor inconsistencies. Exercise standard caution.")
                        else:
                            st.error("🔴 High Risk: Several warning signs detected. Beware of potential scams.")
                    
                    st.write("")
                    
                    # Display individual checks
                    st.markdown("#### Verification Check details:")
                    for check in res["checks"]:
                        icon = "✅" if check["passed"] else "❌"
                        points = check["points"]
                        pts_str = f"(+{points} pts)" if points > 0 else f"({points} pts)" if points < 0 else ""
                        st.markdown(f"**{icon} {check['name']}** {pts_str}")
                        st.caption(check["detail"])
                        
                    st.write("")
                    st.markdown("#### Verdict Summary")
                    for reason in res["reasons"]:
                        st.markdown(f"- {reason}")
        else:
            st.info("Input the company name and optional website/email details, then click 'Verify'.")
