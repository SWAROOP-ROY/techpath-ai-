import asyncio
from datetime import datetime, timezone
from pathlib import Path
import shutil
from bson import ObjectId
from .auth import hash_password
from .config import settings
from .db import db, ensure_indexes
from .services.ingest import get_collection, ingest

RIASEC_QUESTIONS = [
    {
        "id": 1,
        "prompt": "Which of these daily activities sounds most enjoyable to you?",
        "options": [
            {"label": "Setting up hardware, networks, or Linux servers", "riasec_code": "R"},
            {"label": "Analysing datasets to uncover hidden patterns", "riasec_code": "I"},
            {"label": "Designing intuitive interfaces and visual layouts", "riasec_code": "A"},
            {"label": "Helping classmates troubleshoot and learn new tools", "riasec_code": "S"},
        ],
    },
    {
        "id": 2,
        "prompt": "When starting a new software project, what role do you naturally pick?",
        "options": [
            {"label": "Researching algorithms and testing how things work under the hood", "riasec_code": "I"},
            {"label": "Crafting the user experience, typography, and screen flow", "riasec_code": "A"},
            {"label": "Leading team coordination, pitch, and project timeline", "riasec_code": "E"},
            {"label": "Writing clean checklists, schemas, and documentation", "riasec_code": "C"},
        ],
    },
    {
        "id": 3,
        "prompt": "Which college lab session would excite you the most?",
        "options": [
            {"label": "Configuring routers, cloud VMs, and deployment pipelines", "riasec_code": "R"},
            {"label": "Training a machine learning model on real-world data", "riasec_code": "I"},
            {"label": "Prototyping an interactive mobile app screen", "riasec_code": "A"},
            {"label": "Auditing system logs against compliance rules", "riasec_code": "C"},
        ],
    },
    {
        "id": 4,
        "prompt": "Which of these IT problems would you enjoy solving most?",
        "options": [
            {"label": "Fixing a broken server or automating a deployment script", "riasec_code": "R"},
            {"label": "Investigating why a prediction model is inaccurate", "riasec_code": "I"},
            {"label": "Explaining a complex technical concept simply to beginners", "riasec_code": "S"},
            {"label": "Turning a rough technical idea into a product launch plan", "riasec_code": "E"},
        ],
    },
    {
        "id": 5,
        "prompt": "How do you prefer to spend a free weekend learning tech?",
        "options": [
            {"label": "Experimenting with Raspberry Pi, Docker, or home servers", "riasec_code": "R"},
            {"label": "Solving coding puzzles or reading AI/security write-ups", "riasec_code": "I"},
            {"label": "Building a portfolio website with animations and clean UI", "riasec_code": "A"},
            {"label": "Organising a study group or hackathon team", "riasec_code": "S"},
        ],
    },
    {
        "id": 6,
        "prompt": "Which type of tool or software do you admire most?",
        "options": [
            {"label": "Command-line utilities and cloud automation engines", "riasec_code": "R"},
            {"label": "Search engines, analytics dashboards, and AI assistants", "riasec_code": "I"},
            {"label": "Design systems like Figma and creative web experiences", "riasec_code": "A"},
            {"label": "Structured databases, spreadsheets, and security trackers", "riasec_code": "C"},
        ],
    },
    {
        "id": 7,
        "prompt": "What kind of feedback from a mentor motivates you most?",
        "options": [
            {"label": "Your system is rock-solid, fast, and handles failures well", "riasec_code": "R"},
            {"label": "Your analysis uncovered a root cause nobody else spotted", "riasec_code": "I"},
            {"label": "Your design feels effortless and delightful to use", "riasec_code": "A"},
            {"label": "Your presentation convinced everyone on the project vision", "riasec_code": "E"},
        ],
    },
    {
        "id": 8,
        "prompt": "In a team hackathon, which task would you volunteer for?",
        "options": [
            {"label": "Debugging APIs and setting up cloud hosting", "riasec_code": "R"},
            {"label": "Designing the core logic or data pipeline", "riasec_code": "I"},
            {"label": "Mentoring teammates and coordinating user feedback", "riasec_code": "S"},
            {"label": "Structuring test cases and verifying every edge case", "riasec_code": "C"},
        ],
    },
    {
        "id": 9,
        "prompt": "Which subject area feels closest to your strengths?",
        "options": [
            {"label": "Mathematics, statistics, and logical reasoning", "riasec_code": "I"},
            {"label": "Visual arts, storytelling, and creative expression", "riasec_code": "A"},
            {"label": "Communication, teaching, and teamwork", "riasec_code": "S"},
            {"label": "Business strategy, leadership, and decision-making", "riasec_code": "E"},
        ],
    },
    {
        "id": 10,
        "prompt": "If a web application crashes, what is your first instinct?",
        "options": [
            {"label": "Check server ports, containers, and network connectivity", "riasec_code": "R"},
            {"label": "Trace the stack trace and form a hypothesis about the bug", "riasec_code": "I"},
            {"label": "Coordinate with the team and update affected users clearly", "riasec_code": "S"},
            {"label": "Follow an incident checklist and log every step carefully", "riasec_code": "C"},
        ],
    },
    {
        "id": 11,
        "prompt": "Which work environment appeals to you most?",
        "options": [
            {"label": "Hands-on infrastructure lab or engineering operations", "riasec_code": "R"},
            {"label": "Research and development team solving deep technical problems", "riasec_code": "I"},
            {"label": "Product studio focused on user-friendly apps and design", "riasec_code": "A"},
            {"label": "Fast-moving startup where you wear product & strategy hats", "riasec_code": "E"},
        ],
    },
    {
        "id": 12,
        "prompt": "What outcome gives you the biggest sense of achievement?",
        "options": [
            {"label": "Building a working app or automated pipeline from scratch", "riasec_code": "R"},
            {"label": "Discovering insights or securing a system against threats", "riasec_code": "I"},
            {"label": "Creating something original that looks and feels great", "riasec_code": "A"},
            {"label": "Seeing people benefit directly from a tool you helped deliver", "riasec_code": "S"},
        ],
    },
    {
        "id": 13,
        "prompt": "Which elective topic would you pick first?",
        "options": [
            {"label": "Cloud Infrastructure & Container Orchestration", "riasec_code": "R"},
            {"label": "Applied Machine Learning & Statistical Modelling", "riasec_code": "I"},
            {"label": "Human-Computer Interaction & Frontend Architecture", "riasec_code": "A"},
            {"label": "IT Governance, Security Auditing & Risk Management", "riasec_code": "C"},
        ],
    },
    {
        "id": 14,
        "prompt": "How do you usually organise your study or project notes?",
        "options": [
            {"label": "Code snippets and terminal commands in scripts", "riasec_code": "R"},
            {"label": "Mind maps, diagrams, and visual sketches", "riasec_code": "A"},
            {"label": "Shared docs discussed openly with friends", "riasec_code": "S"},
            {"label": "Neat folders, numbered checklists, and schedules", "riasec_code": "C"},
        ],
    },
    {
        "id": 15,
        "prompt": "Where do you see yourself 3 years into your IT career?",
        "options": [
            {"label": "Architecting scalable backend or cloud systems", "riasec_code": "R"},
            {"label": "Leading data science or security research investigations", "riasec_code": "I"},
            {"label": "Driving product direction and leading an engineering squad", "riasec_code": "E"},
            {"label": "Ensuring reliability, standards, and zero-defect releases", "riasec_code": "C"},
        ],
    },
]


CAREER_SEED = [
    {
        "category": "Software",
        "category_desc": "Application engineering, backend services, and full-stack development.",
        "path_name": "Software Development Engineer",
        "description": "Designs, builds, tests, and maintains scalable software applications, APIs, and distributed backend systems.",
        "difficulty": "Intermediate",
        "riasec_tags": {"R": 0.25, "I": 0.35, "A": 0.1, "S": 0.05, "E": 0.1, "C": 0.15},
        "salary_range": "INR 4.5 - 12.0 LPA (Fresher)",
        "typical_entry": "B.Tech / BCA / MCA / B.Sc CS",
        "certifications": "NPTEL DSA, AWS Developer Associate",
        "skills": [
            ("Python / Java / JavaScript", "beginner"),
            ("Data Structures & Algorithms", "intermediate"),
            ("Git & GitHub", "beginner"),
            ("SQL & NoSQL Databases", "intermediate"),
            ("REST APIs & System Design", "advanced"),
        ],
        "milestones": [
            ("Programming Language & Git Basics", "4 weeks", []),
            ("Data Structures & Algorithms", "8 weeks", ["Python / Java / JavaScript"]),
            ("Databases & Backend REST APIs", "6 weeks", ["Git & GitHub"]),
            ("Full-Stack Capstone Projects", "6 weeks", ["Databases & Backend REST APIs"]),
            ("System Design & Interview Preparation", "4 weeks", ["Data Structures & Algorithms"]),
        ],
        "resources": [
            ("NPTEL: Programming, Data Structures & Algorithms", "course", "https://nptel.ac.in"),
            ("MDN Web Docs & FastAPI Official Tutorial", "documentation", "https://fastapi.tiangolo.com"),
            ("NeetCode / LeetCode DSA Practice Track", "practice", "https://leetcode.com"),
        ],
        "exams": [
            ("GATE (CS & IT)", "B.Tech / M.Sc / MCA graduates for M.Tech & PSUs", "Usually February (apply Aug-Sep)"),
            ("NIMCET", "BCA / B.Sc graduates with Maths for NIT MCA", "Usually June (check official portal)"),
        ],
    },
    {
        "category": "Data and AI",
        "category_desc": "Analytics, machine learning, and generative AI engineering.",
        "path_name": "Data Scientist / ML Engineer",
        "description": "Analyses structured and unstructured data, trains predictive models, and deploys AI & RAG pipelines.",
        "difficulty": "Advanced",
        "riasec_tags": {"R": 0.1, "I": 0.5, "A": 0.05, "S": 0.05, "E": 0.1, "C": 0.2},
        "salary_range": "INR 5.5 - 14.0 LPA (Fresher)",
        "typical_entry": "B.Tech / MCA / B.Sc (CS/Stats/Maths)",
        "certifications": "TensorFlow Developer, DeepLearning.AI",
        "skills": [
            ("Python & Pandas / NumPy", "beginner"),
            ("SQL & Data Wrangling", "beginner"),
            ("Probability, Statistics & Linear Algebra", "intermediate"),
            ("Machine Learning (scikit-learn)", "intermediate"),
            ("Deep Learning & LLM / RAG Pipelines", "advanced"),
        ],
        "milestones": [
            ("Python, SQL & Data Analysis", "5 weeks", []),
            ("Mathematics & Statistics for ML", "6 weeks", ["Python & Pandas / NumPy"]),
            ("Classical Machine Learning", "6 weeks", ["Probability, Statistics & Linear Algebra"]),
            ("Deep Learning & NLP / RAG Projects", "6 weeks", ["Machine Learning (scikit-learn)"]),
            ("Model Deployment & Portfolio", "4 weeks", ["Deep Learning & NLP / RAG Projects"]),
        ],
        "resources": [
            ("Kaggle Learn: Python, Pandas & Intro to ML", "practice", "https://www.kaggle.com/learn"),
            ("fast.ai Practical Deep Learning", "course", "https://course.fast.ai"),
            ("Scikit-Learn Official User Guide", "documentation", "https://scikit-learn.org"),
        ],
        "exams": [
            ("GATE (Data Science & AI - DA)", "Engineering/Science graduates for IIT M.Tech DA", "Usually February (check IIT GATE portal)"),
        ],
    },
    {
        "category": "Security",
        "category_desc": "Network defence, SOC analysis, and ethical hacking.",
        "path_name": "Cybersecurity Analyst",
        "description": "Monitors networks and systems for threats, investigates security incidents, and hardens cloud and web infrastructure.",
        "difficulty": "Intermediate",
        "riasec_tags": {"R": 0.25, "I": 0.4, "A": 0.0, "S": 0.05, "E": 0.05, "C": 0.25},
        "salary_range": "INR 4.0 - 9.0 LPA (Fresher)",
        "typical_entry": "B.Sc / BCA / B.Tech / MCA",
        "certifications": "CompTIA Security+, ISC2 CC",
        "skills": [
            ("Computer Networking (TCP/IP, DNS)", "beginner"),
            ("Linux Command Line", "beginner"),
            ("Python & Bash Scripting", "intermediate"),
            ("Web Security (OWASP Top 10)", "intermediate"),
            ("Threat Analysis & SIEM Monitoring", "advanced"),
        ],
        "milestones": [
            ("Networking & Linux Fundamentals", "5 weeks", []),
            ("Scripting & System Hardening", "4 weeks", ["Linux Command Line"]),
            ("Web Application Security & OWASP", "5 weeks", ["Computer Networking (TCP/IP, DNS)"]),
            ("SOC Monitoring & Incident Response Labs", "6 weeks", ["Web Security (OWASP Top 10)"]),
            ("Security+ Prep & CTF Portfolio", "4 weeks", ["Threat Analysis & SIEM Monitoring"]),
        ],
        "resources": [
            ("TryHackMe Pre-Security & SOC Level 1", "practice", "https://tryhackme.com"),
            ("OWASP Top Ten Documentation", "documentation", "https://owasp.org/www-project-top-ten/"),
        ],
        "exams": [
            ("CompTIA Security+ (SY0-701)", "Open to all candidates; practical security knowledge", "Year-round online/centre testing"),
            ("GATE (CS & IT)", "For M.Tech Cybersecurity specialisation at NITs/IITs", "Usually February"),
        ],
    },
    {
        "category": "Cloud",
        "category_desc": "Cloud architecture, containers, CI/CD, and site reliability.",
        "path_name": "Cloud and DevOps Engineer",
        "description": "Designs cloud infrastructure, containerises applications with Docker/Kubernetes, and automates CI/CD delivery pipelines.",
        "difficulty": "Intermediate",
        "riasec_tags": {"R": 0.4, "I": 0.25, "A": 0.05, "S": 0.05, "E": 0.05, "C": 0.2},
        "salary_range": "INR 4.0 - 10.0 LPA (Fresher)",
        "typical_entry": "BCA / B.Sc IT / B.Tech / MCA",
        "certifications": "AWS Cloud Practitioner, AZ-900",
        "skills": [
            ("Linux & Shell Scripting", "beginner"),
            ("Networking & HTTP Basics", "beginner"),
            ("Docker & Containers", "intermediate"),
            ("GitHub Actions CI/CD", "intermediate"),
            ("AWS / Azure & Terraform", "advanced"),
        ],
        "milestones": [
            ("Linux, Networking & Git", "4 weeks", []),
            ("Containerisation with Docker", "4 weeks", ["Linux & Shell Scripting"]),
            ("Cloud Core Services (AWS / Azure)", "6 weeks", ["Networking & HTTP Basics"]),
            ("CI/CD Automation & Infrastructure as Code", "5 weeks", ["Docker & Containers"]),
            ("Cloud Practitioner Certification & Deployed Project", "3 weeks", ["AWS / Azure & Terraform"]),
        ],
        "resources": [
            ("AWS Skill Builder Cloud Quest", "course", "https://explore.skillbuilder.aws"),
            ("Docker Official Getting Started Guide", "documentation", "https://docs.docker.com"),
        ],
        "exams": [
            ("AWS Certified Cloud Practitioner", "No formal prerequisite; ideal entry cloud credential", "Year-round"),
            ("Microsoft Azure Fundamentals (AZ-900)", "Open to students and beginners", "Year-round"),
        ],
    },
    {
        "category": "Design",
        "category_desc": "User experience design, accessibility, and modern frontend apps.",
        "path_name": "UI/UX and Frontend Developer",
        "description": "Designs accessible user interfaces in Figma and implements responsive, interactive web applications in React.",
        "difficulty": "Beginner",
        "riasec_tags": {"R": 0.1, "I": 0.15, "A": 0.45, "S": 0.15, "E": 0.1, "C": 0.05},
        "salary_range": "INR 3.5 - 8.5 LPA (Fresher)",
        "typical_entry": "Any Graduate / BCA / B.Tech / B.Des",
        "certifications": "Google UX Design Certificate",
        "skills": [
            ("HTML5 & Modern CSS3", "beginner"),
            ("JavaScript (ES6+) & TypeScript", "intermediate"),
            ("Figma Wireframing & Design Systems", "beginner"),
            ("React.js & State Management", "intermediate"),
            ("Web Accessibility & Performance", "advanced"),
        ],
        "milestones": [
            ("HTML5, CSS3 & Responsive Layouts", "4 weeks", []),
            ("UI/UX Principles & Figma Prototyping", "4 weeks", []),
            ("Modern JavaScript (ES6+)", "5 weeks", ["HTML5 & Modern CSS3"]),
            ("React.js Single-Page Applications", "6 weeks", ["JavaScript (ES6+) & TypeScript"]),
            ("Portfolio Case Studies & Accessibility", "3 weeks", ["React.js & State Management"]),
        ],
        "resources": [
            ("React Official Documentation", "documentation", "https://react.dev"),
            ("Google UX Design Professional Certificate", "course", "https://www.coursera.org"),
        ],
        "exams": [
            ("CEED / UCEED (Optional for Design)", "For formal M.Des / B.Des programmes at IITs", "Usually January"),
        ],
    },
    {
        "category": "Software",
        "category_desc": "Application engineering, backend services, and full-stack development.",
        "path_name": "Mobile App Developer",
        "description": "Builds cross-platform Android and iOS mobile applications using Flutter or React Native backed by cloud APIs.",
        "difficulty": "Intermediate",
        "riasec_tags": {"R": 0.25, "I": 0.2, "A": 0.3, "S": 0.1, "E": 0.1, "C": 0.05},
        "salary_range": "INR 4.0 - 9.5 LPA (Fresher)",
        "typical_entry": "BCA / B.Tech / MCA / B.Sc IT",
        "certifications": "Associate Android Developer",
        "skills": [
            ("Dart / Kotlin / JavaScript", "beginner"),
            ("Flutter or React Native UI", "intermediate"),
            ("REST APIs & Local Storage", "intermediate"),
            ("State Management & Navigation", "intermediate"),
            ("App Store / Play Store Deployment", "advanced"),
        ],
        "milestones": [
            ("Programming & OOP Foundations", "4 weeks", []),
            ("Mobile UI Layouts & Navigation", "5 weeks", ["Dart / Kotlin / JavaScript"]),
            ("API Integration & Offline Persistence", "5 weeks", ["Flutter or React Native UI"]),
            ("Published Capstone Mobile App", "5 weeks", ["State Management & Navigation"]),
        ],
        "resources": [
            ("Flutter Official Codelabs", "documentation", "https://docs.flutter.dev"),
            ("Android Developers Training", "course", "https://developer.android.com/courses"),
        ],
        "exams": [
            ("NIMCET / MCA Entrance", "For postgraduate computer applications degree", "Usually June"),
        ],
    },
]


KB_SEED_FILES = [
    ("cloud_careers.md", "Cloud and DevOps Career Guide (India)", "Cloud"),
    ("software_dev_guide.md", "Software Development Engineer Career Guide", "Software"),
    ("data_ai_careers.md", "Data Science and AI/ML Career Guide", "Data and AI"),
    ("cybersecurity_guide.md", "Cybersecurity Analyst Career Guide", "Security"),
    ("indian_it_exams_certs.md", "Indian IT Entrance Exams & Certifications", "Certifications"),
    ("communication_interview_skills.md", "Communication, English & Interview Prep", "Soft Skills"),
]


async def seed_all() -> None:
    """Populate initial users, RIASEC assessment, career catalog, and KB documents if empty."""
    await ensure_indexes()
    now = datetime.now(timezone.utc)

    # 1. Seed Admin & Demo Student if no admin exists
    admin_doc = await db.users.find_one({"email": settings.admin_email.lower()})
    if not admin_doc:
        admin_res = await db.users.insert_one(
            {
                "name": "TechPath Administrator",
                "email": settings.admin_email.lower(),
                "phone": "9999999999",
                "class_std": "Faculty",
                "password_hash": hash_password(settings.admin_password),
                "role": "admin",
                "status": "active",
                "known_skills": [],
                "completed_milestones": {},
                "created_at": now,
            }
        )
        admin_oid = admin_res.inserted_id
    else:
        admin_oid = admin_doc["_id"]

    if not await db.users.find_one({"email": "aarav@example.com"}):
        await db.users.insert_one(
            {
                "name": "Aarav Sharma",
                "email": "aarav@example.com",
                "phone": "9876543210",
                "class_std": "12th - PCM",
                "password_hash": hash_password("Student@123"),
                "role": "student",
                "status": "active",
                "known_skills": ["Git & GitHub"],
                "completed_milestones": {},
                "created_at": now,
            }
        )

    # 2. Seed 15-question RIASEC Assessment
    if await db.assessments.count_documents({}) == 0:
        await db.assessments.insert_one(
            {
                "slug": "1",
                "title": "IT Career Interest and Aptitude Assessment",
                "description": "A 15-question inventory based on Holland's RIASEC model to map your interests to IT career paths.",
                "total_questions": len(RIASEC_QUESTIONS),
                "questions": RIASEC_QUESTIONS,
            }
        )

    # 3. Seed Career Categories, Paths, Skills, Roadmaps, Resources, and Exams
    if await db.career_paths.count_documents({}) == 0:
        cat_map: dict[str, ObjectId] = {}
        for item in CAREER_SEED:
            cat_name = item["category"]
            if cat_name not in cat_map:
                existing_cat = await db.career_categories.find_one(
                    {"category_name": cat_name}
                )
                if existing_cat:
                    cat_map[cat_name] = existing_cat["_id"]
                else:
                    cat_res = await db.career_categories.insert_one(
                        {
                            "category_name": cat_name,
                            "description": item["category_desc"],
                        }
                    )
                    cat_map[cat_name] = cat_res.inserted_id

            path_res = await db.career_paths.insert_one(
                {
                    "category_id": cat_map[cat_name],
                    "path_name": item["path_name"],
                    "description": item["description"],
                    "difficulty": item["difficulty"],
                    "riasec_tags": item["riasec_tags"],
                    "salary_range": item["salary_range"],
                    "typical_entry": item["typical_entry"],
                    "certifications": item["certifications"],
                    "status": "active",
                }
            )
            pid = path_res.inserted_id

            for s_name, s_level in item["skills"]:
                await db.skills.insert_one(
                    {"path_id": pid, "skill_name": s_name, "level": s_level}
                )
            for idx, (m_title, m_dur, m_pre) in enumerate(item["milestones"], start=1):
                await db.roadmaps.insert_one(
                    {
                        "path_id": pid,
                        "milestone_title": m_title,
                        "sequence_no": idx,
                        "duration": m_dur,
                        "prerequisites": m_pre,
                    }
                )
            for r_title, r_type, r_url in item["resources"]:
                await db.resources.insert_one(
                    {"path_id": pid, "title": r_title, "type": r_type, "url": r_url}
                )
            for e_name, e_elig, e_dates in item["exams"]:
                await db.exams_colleges.insert_one(
                    {
                        "path_id": pid,
                        "exam_name": e_name,
                        "eligibility": e_elig,
                        "important_dates": e_dates,
                    }
                )

    # 4. Seed initial welcome notification
    if await db.notifications.count_documents({}) == 0:
        await db.notifications.insert_one(
            {
                "user_id": None,
                "title": "Welcome to TechPath.AI",
                "message": "Complete the 15-question RIASEC assessment to unlock personalised IT career matches and ask our AI agent grounded questions.",
                "status": "unread",
                "created_at": now,
            }
        )

    # 5. Seed starter Knowledge Base documents into ChromaDB
    # Re-ingests if ChromaDB vector store is empty (e.g., fresh container rebuild)
    kb_dir = Path(__file__).resolve().parent.parent / "kb_seed"
    uploads_dir = Path(settings.uploads_dir)
    uploads_dir.mkdir(parents=True, exist_ok=True)
    chroma_empty = get_collection().count() == 0

    for fname, title, category in KB_SEED_FILES:
        existing_doc = await db.knowledge_base_docs.find_one({"source_url": fname})
        if existing_doc and not chroma_empty:
            continue
        src = kb_dir / fname
        if not src.exists():
            continue

        doc_oid = existing_doc["_id"] if existing_doc else ObjectId()
        doc_id = str(doc_oid)
        dest = uploads_dir / f"{doc_id}_{fname}"
        shutil.copy2(src, dest)
        chunk_count = ingest(doc_id, title, category, str(dest))

        if existing_doc:
            await db.knowledge_base_docs.update_one(
                {"_id": doc_oid},
                {"$set": {"file_path": str(dest), "chunk_count": chunk_count, "status": "indexed"}},
            )
        else:
            await db.knowledge_base_docs.insert_one(
                {
                    "_id": doc_oid,
                    "title": title,
                    "source_url": fname,
                    "file_path": str(dest),
                    "category_name": category,
                    "chunk_count": chunk_count,
                    "uploaded_by": admin_oid,
                    "status": "indexed",
                    "indexed_at": now,
                }
            )


if __name__ == "__main__":
    asyncio.run(seed_all())
    print("TechPath.AI seed completed.")
