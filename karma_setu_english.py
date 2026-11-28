from datetime import datetime, timedelta, date
import os
from urllib.parse import quote
from flask import Flask, flash, redirect, render_template_string, request, session, url_for
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import inspect, text

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "kormosetu_english_portal_2026")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASS", "admin123")

# Supports PostgreSQL via DATABASE_URL (e.g. Supabase/Render) or local SQLite fallback
db_url = os.environ.get("DATABASE_URL", "sqlite:///kormosetu_en.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)

app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

CATEGORY_SUBCATEGORIES = {
    "Office Assistant": ["Office Assistant"],
    "Clerk": ["Clerk"],
    "Data Entry Operator": ["Data Entry Operator"],
    "Accountant": ["Accountant"],
    "Cashier": ["Cashier"],
    "Accounts Assistant": ["Accounts Assistant"],
    "Sales Executive": ["Sales Executive"],
    "Marketing Assistant": ["Marketing Assistant"],
    "Customer Care Executive": ["Customer Care Executive"],
    "Call Center Agent": ["Call Center Agent"],
    "Teacher": ["Teacher"],
    "Tutor": ["Tutor"],
    "Teaching Assistant": ["Teaching Assistant"],
    "Nurse": ["Nurse"],
    "Hospital Assistant": ["Hospital Assistant"],
    "Lab Technician": ["Lab Technician"],
    "Computer Operator": ["Computer Operator"],
    "IT Support": ["IT Support"],
    "Software Developer": ["Software Developer"],
    "Retail & Shopping": ["Retail & Shopping"],
    "Shop Assistant": ["Shop Assistant"],
    "Storekeeper": ["Storekeeper"],
    "Salesperson": ["Salesperson"],
    "Hotel Staff": ["Hotel Staff"],
    "Receptionist": ["Receptionist"],
    "Travel Assistant": ["Travel Assistant"],
    "Machine Operator": ["Machine Operator"],
    "Production Assistant": ["Production Assistant"],
    "Electrician": ["Electrician"],
    "Plumber": ["Plumber"],
    "Carpenter": ["Carpenter"],
    "Mason": ["Mason"],
    "Driver": ["Driver"],
    "Delivery Executive": ["Delivery Executive"],
    "Warehouse Worker": ["Warehouse Worker"],
    "Security Guard": ["Security Guard"],
    "Safety Assistant": ["Safety Assistant"],
    "Farmer": ["Farmer"],
    "Farm Worker": ["Farm Worker"],
    "Gardening Assistant": ["Gardening Assistant"],
    "Government Employee": ["Government Employee"],
    "Public Service Worker": ["Public Service Worker"],
    "Recruitment Executive": ["Recruitment Executive"],
    "Content Writer": ["Content Writer"],
    "Graphic Designer": ["Graphic Designer"],
    "Journalist": ["Journalist"],
    "Housekeeper": ["Housekeeper"],
    "Cook": ["Cook"],
    "Caregiver": ["Caregiver"],
    "Lawyer": ["Lawyer"],
    "Legal Assistant": ["Legal Assistant"],
    "Helper": ["Helper"],
    "General Worker": ["General Worker"],
    "Unskilled Labourer": ["Unskilled Labourer"],
}

DEFAULT_CATEGORIES = list(CATEGORY_SUBCATEGORIES.keys())
JOB_TYPES = ["Full-Time", "Part-Time", "Daily Wage", "Contract"]
SHOW_FULL_JOB_DETAILS_ON_FIND_JOBS = True


# ---------------- DATABASE MODELS ---------------- #
class JobCategory(db.Model):
    __tablename__ = "kormosetu_en_categories"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)


class UserAccount(db.Model):
    __tablename__ = "kormosetu_en_users"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(30), unique=True, nullable=False)
    password = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    company_name = db.Column(db.String(150), default="")
    business_type = db.Column(db.String(100), default="Office / Company")
    plan_label = db.Column(db.String(120), default="Company & Business Plan (FREE)")
    plan_expires_at = db.Column(db.String(40), default="")
    approval_status = db.Column(db.String(30), default="pending")
    created_at = db.Column(db.String(50))


class JobPost(db.Model):
    __tablename__ = "kormosetu_en_jobs"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    company_name = db.Column(db.String(150), nullable=False)
    business_type = db.Column(db.String(100), default="Office / Company")
    category = db.Column(db.String(100), nullable=False)
    subcategory = db.Column(db.String(120), default="")
    job_type = db.Column(db.String(50), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    salary = db.Column(db.String(100), nullable=False)
    vacancies = db.Column(db.String(50), default="2 Openings")
    description = db.Column(db.Text, default="")
    contact_phone = db.Column(db.String(30), default="")
    posted_by_id = db.Column(db.Integer, nullable=True)
    created_at = db.Column(db.String(50))


class JobApplication(db.Model):
    __tablename__ = "kormosetu_en_applications"
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, nullable=False)
    job_title = db.Column(db.String(200), nullable=False)
    company_name = db.Column(db.String(150), nullable=False)
    employer_id = db.Column(db.Integer, nullable=True)
    applicant_id = db.Column(db.Integer, nullable=True)
    applicant_name = db.Column(db.String(150), nullable=False)
    applicant_phone = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(40), default="Applied")
    applied_at = db.Column(db.String(50))


class WorkerProfile(db.Model):
    __tablename__ = "kormosetu_en_workers"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    gender_role = db.Column(db.String(120), nullable=False)
    skill_badge = db.Column(db.String(120), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(150), nullable=False)
    experience = db.Column(db.String(100), nullable=False)
    expected_salary = db.Column(db.String(120), nullable=False)
    availability = db.Column(db.String(80), default="Immediate Joining")
    phone = db.Column(db.String(30), nullable=False)
    shortlisted = db.Column(db.Boolean, default=False)


# ---------------- PHONE / WHATSAPP URL HELPERS (APK READY) ---------------- #
def format_indian_digits(phone_str):
    digits = "".join(filter(str.isdigit, str(phone_str or "")))
    if len(digits) == 10:
        return "91" + digits
    return digits


def build_wa_url(phone_str, message_text):
    digits = format_indian_digits(phone_str)
    if not digits:
        return ""
    return f"https://wa.me/{digits}?text={quote(message_text)}"


def build_tel_url(phone_str):
    digits = "".join(filter(str.isdigit, str(phone_str or "")))
    if not digits:
        return ""
    if len(digits) == 10:
        return f"tel:+91{digits}"
    return f"tel:+{digits}"


def get_categories():
    return list(DEFAULT_CATEGORIES)


def get_category_subcategories_map():
    mapping = {k: list(v) for k, v in CATEGORY_SUBCATEGORIES.items()}
    for cat in get_categories():
        if cat not in mapping:
            mapping[cat] = [cat]
    return mapping


def ensure_schema_columns():
    try:
        inspector = inspect(db.engine)
        tables = inspector.get_table_names()
        if "kormosetu_en_users" in tables:
            cols = [c["name"] for c in inspector.get_columns("kormosetu_en_users")]
            if "approval_status" not in cols:
                with db.engine.begin() as conn:
                    conn.execute(
                        text(
                            "ALTER TABLE kormosetu_en_users ADD COLUMN approval_status VARCHAR(30) DEFAULT 'approved'"
                        )
                    )
        if "kormosetu_en_jobs" in tables:
            jcols = [c["name"] for c in inspector.get_columns("kormosetu_en_jobs")]
            if "subcategory" not in jcols:
                with db.engine.begin() as conn:
                    conn.execute(
                        text(
                            "ALTER TABLE kormosetu_en_jobs ADD COLUMN subcategory VARCHAR(120) DEFAULT ''"
                        )
                    )
    except Exception:
        pass


def seed_initial_data():
    db.create_all()
    ensure_schema_columns()

    existing_cats = {c.name for c in JobCategory.query.all()}
    for cat_name in DEFAULT_CATEGORIES:
        if cat_name not in existing_cats:
            db.session.add(JobCategory(name=cat_name))

    employer_user = UserAccount.query.filter_by(phone="9800000001").first()
    if not employer_user:
        employer_user = UserAccount(
            name="Abhijit Roy",
            phone="9800000001",
            password="1234",
            role="employer",
            company_name="Royal Enterprise",
            business_type="Office / Company",
            plan_label="Company & Business Plan (FREE)",
            plan_expires_at="Lifetime FREE",
            approval_status="approved",
            created_at=date.today().strftime("%Y-%m-%d"),
        )
        db.session.add(employer_user)
        db.session.flush()

    if not UserAccount.query.filter_by(phone="9800000002").first():
        db.session.add(
            UserAccount(
                name="Rohan Das",
                phone="9800000002",
                password="1234",
                role="jobseeker",
                plan_label="Job Seeker Plan (₹99 / 1 Month)",
                plan_expires_at=(date.today() + timedelta(days=30)).strftime("%Y-%m-%d"),
                approval_status="approved",
                created_at=date.today().strftime("%Y-%m-%d"),
            )
        )

    if not UserAccount.query.filter_by(phone="9800000003").first():
        db.session.add(
            UserAccount(
                name="Suman Saha",
                phone="9800000003",
                password="1234",
                role="jobseeker",
                plan_label="Job Seeker Plan (₹99 / 1 Month)",
                plan_expires_at=(date.today() - timedelta(days=2)).strftime("%Y-%m-%d"),
                approval_status="approved",
                created_at=(date.today() - timedelta(days=32)).strftime("%Y-%m-%d"),
            )
        )

    if JobPost.query.count() == 0:
        db.session.add_all(
            [
                JobPost(
                    title="Accountant",
                    company_name="Royal Enterprise",
                    business_type="Office / Company",
                    category="Accountant",
                    subcategory="Accountant",
                    job_type="Full-Time",
                    location="Kolkata (Salt Lake)",
                    salary="₹18,000 - ₹25,000 / month",
                    vacancies="2 Openings",
                    description="Experience in billing, GST, and daily office accounting required.",
                    contact_phone="9800000001",
                    posted_by_id=employer_user.id,
                    created_at="2 days ago",
                ),
                JobPost(
                    title="Sales Executive",
                    company_name="Swapnil Fashion House",
                    business_type="Small Business / Showroom",
                    category="Sales Executive",
                    subcategory="Sales Executive",
                    job_type="Full-Time",
                    location="Birpara / Alipurduar",
                    salary="₹14,000 - ₹18,000 + Bonus",
                    vacancies="4 Openings",
                    description="Customer assistance, product display, and daily showroom sales.",
                    contact_phone="9800000002",
                    posted_by_id=employer_user.id,
                    created_at="1 day ago",
                ),
                JobPost(
                    title="Electrician",
                    company_name="Greenline Complex",
                    business_type="Company / Property",
                    category="Electrician",
                    subcategory="Electrician",
                    job_type="Full-Time",
                    location="Siliguri",
                    salary="₹16,000 - ₹22,000 / month",
                    vacancies="3 Openings",
                    description="Commercial wiring, AC servicing, and fault troubleshooting.",
                    contact_phone="9800000003",
                    posted_by_id=employer_user.id,
                    created_at="Today",
                ),
                JobPost(
                    title="Delivery Executive",
                    company_name="Dooars Logistics",
                    business_type="Small Business / Showroom",
                    category="Delivery Executive",
                    subcategory="Delivery Executive",
                    job_type="Full-Time",
                    location="Madarihat / Birpara",
                    salary="₹15,000 - ₹20,000 / month",
                    vacancies="3 Openings",
                    description="Valid driving license required for local delivery and transport.",
                    contact_phone="9800000004",
                    posted_by_id=employer_user.id,
                    created_at="3 days ago",
                ),
                JobPost(
                    title="Machine Operator",
                    company_name="Himalay Packaging Unit",
                    business_type="Company / Property",
                    category="Machine Operator",
                    subcategory="Machine Operator",
                    job_type="Full-Time",
                    location="Jalpaiguri",
                    salary="₹16,500 - ₹21,000 / month",
                    vacancies="5 Openings",
                    description="Production line supervision and daily stock reporting.",
                    contact_phone="9800000005",
                    posted_by_id=employer_user.id,
                    created_at="4 days ago",
                ),
                JobPost(
                    title="Warehouse Worker",
                    company_name="North Bengal Traders",
                    business_type="Small Business / Showroom",
                    category="Warehouse Worker",
                    subcategory="Warehouse Worker",
                    job_type="Daily Wage",
                    location="Birpara",
                    salary="₹650 / day",
                    vacancies="6 Openings",
                    description="Loading, unloading, and organizing goods in warehouse.",
                    contact_phone="9800000006",
                    posted_by_id=employer_user.id,
                    created_at="Today",
                ),
            ]
        )

    if WorkerProfile.query.count() == 0:
        db.session.add_all(
            [
                WorkerProfile(
                    name="Tanvir Ahmed",
                    gender_role="Male • AC Technician",
                    skill_badge="Electrician & AC Technician",
                    category="Electrician",
                    location="Siliguri",
                    experience="4 Years",
                    expected_salary="₹18,000 / month",
                    availability="Immediate Joining",
                    phone="9832000101",
                ),
                WorkerProfile(
                    name="Nusrat Jahan",
                    gender_role="Female • Computer Operator",
                    skill_badge="Office Admin & Computer Operator",
                    category="Computer Operator",
                    location="Alipurduar",
                    experience="2 Years",
                    expected_salary="₹16,000 / month",
                    availability="Immediate Joining",
                    phone="9832000102",
                ),
                WorkerProfile(
                    name="Rafiqul Islam",
                    gender_role="Male • Warehouse Worker",
                    skill_badge="Warehouse Staff & Loader",
                    category="Warehouse Worker",
                    location="Birpara / Alipurduar",
                    experience="5 Years",
                    expected_salary="₹13,000 / month or ₹650 / day",
                    availability="Immediate Joining",
                    phone="9832000103",
                ),
                WorkerProfile(
                    name="Soumen Barman",
                    gender_role="Male • Driver",
                    skill_badge="Commercial Van & Truck Driver",
                    category="Driver",
                    location="Birpara / Madarihat",
                    experience="6 Years",
                    expected_salary="₹17,000 / month",
                    availability="Immediate Joining",
                    phone="9832000104",
                ),
                WorkerProfile(
                    name="Priyanka Das",
                    gender_role="Female • Sales Executive",
                    skill_badge="Showroom Sales Associate",
                    category="Sales Executive",
                    location="Falakata / Birpara",
                    experience="3 Years",
                    expected_salary="₹14,500 / month",
                    availability="Within 1 Week",
                    phone="9832000105",
                ),
                WorkerProfile(
                    name="Dipak Oraon",
                    gender_role="Male • Machine Operator",
                    skill_badge="Machine Operator & Store Helper",
                    category="Machine Operator",
                    location="Jalpaiguri",
                    experience="3 Years",
                    expected_salary="₹15,500 / month",
                    availability="Immediate Joining",
                    phone="9832000106",
                ),
            ]
        )

    db.session.commit()


try:
    with app.app_context():
        seed_initial_data()
except Exception:
    pass


# ---------------- SUBSCRIPTION & HELPERS ---------------- #
def get_current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    try:
        return db.session.get(UserAccount, uid)
    except Exception:
        return None


def is_employer_logged_in(user=None):
    u = user if user is not None else get_current_user()
    return bool(u and u.role == "employer")


def get_subscription_info(user):
    if not user:
        return {"active": False, "status": "Guest", "days_left": 0, "badge": "secondary", "wa_url": ""}

    if user.approval_status == "pending":
        return {"active": False, "status": "Pending Approval", "days_left": 0, "badge": "warning", "wa_url": ""}

    if user.approval_status == "rejected":
        return {"active": False, "status": "Rejected", "days_left": 0, "badge": "danger", "wa_url": ""}

    exp_str = (user.plan_expires_at or "").strip()
    today = date.today()

    if exp_str == "Lifetime FREE":
        return {
            "active": True,
            "status": "Active (FREE)",
            "days_left": 9999,
            "badge": "success",
            "wa_url": "",
        }

    days_left = -1
    is_active = False
    if exp_str:
        try:
            exp_date = datetime.strptime(exp_str, "%Y-%m-%d").date()
            days_left = (exp_date - today).days
            is_active = days_left >= 0
        except ValueError:
            is_active = False

    if is_active and days_left <= 3:
        status_label = f"Expiring Soon ({days_left}d left)"
        badge = "warning"
    elif is_active:
        status_label = f"Active ({days_left}d left)"
        badge = "success"
    else:
        status_label = "Expired"
        badge = "danger"

    msg = (
        f"Hello {user.name}, your KormoSetu subscription ({user.plan_label}) "
        f"{'expired on ' + exp_str if not is_active else 'is expiring on ' + exp_str}. "
        f"Please renew to continue viewing full details."
    )
    wa_url = build_wa_url(user.phone, msg)

    return {
        "active": is_active,
        "status": status_label,
        "days_left": days_left,
        "badge": badge,
        "wa_url": wa_url,
    }


def can_unlock_details(user):
    if not SHOW_FULL_JOB_DETAILS_ON_FIND_JOBS:
        return False
    if not user:
        return False
    return get_subscription_info(user)["active"]


def get_employer_applications(employer_user):
    if not employer_user:
        return []
    posted_jobs = JobPost.query.filter_by(posted_by_id=employer_user.id).all()
    posted_job_ids = {j.id for j in posted_jobs}
    comp_name = (employer_user.company_name or "").strip().lower()
    emp_phone = "".join(filter(str.isdigit, str(employer_user.phone or "")))

    all_apps = JobApplication.query.order_by(JobApplication.id.desc()).all()
    matched = []
    for a in all_apps:
        app_comp = (a.company_name or "").strip().lower()
        job_obj = db.session.get(JobPost, a.job_id) if a.job_id else None
        job_phone = "".join(filter(str.isdigit, str(job_obj.contact_phone or ""))) if job_obj else ""
        if (
            a.employer_id == employer_user.id
            or a.job_id in posted_job_ids
            or (comp_name and app_comp == comp_name)
            or (emp_phone and job_phone and emp_phone == job_phone)
        ):
            matched.append(a)
    return matched


def employer_received_apps_count_fn():
    u = get_current_user()
    if not is_employer_logged_in(u):
        return 0
    return len(get_employer_applications(u))


app.jinja_env.globals.update(
    current_user_fn=get_current_user,
    is_employer_fn=is_employer_logged_in,
    sub_info_fn=get_subscription_info,
    categories_list_fn=get_categories,
    subcategories_map_fn=get_category_subcategories_map,
    job_types_list=JOB_TYPES,
    employer_received_apps_count_fn=employer_received_apps_count_fn,
    show_full_job_details=SHOW_FULL_JOB_DETAILS_ON_FIND_JOBS,
    build_wa_url_fn=build_wa_url,
    build_tel_url_fn=build_tel_url,
)

# ---------------- BASE LAYOUT ---------------- #
BASE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ title or 'KORMOSETU - Staffing & Job Portal' }}</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.2/css/all.min.css">
    <style>
        :root {
            --indigo-main: #3730a3;
            --green-main: #15803d;
            --bg-light: #f8fafc;
        }
        body {
            background-color: var(--bg-light);
            color: #0f172a;
            font-family: 'Segoe UI', system-ui, sans-serif;
        }
        .top-nav {
            background: #ffffff;
            border-bottom: 1px solid #e2e8f0;
            padding: 12px 0;
        }
        .brand-logo-img {
            height: 40px;
            width: auto;
            max-width: 130px;
            object-fit: contain;
            border-radius: 8px;
            background: #ffffff;
            padding: 2px;
        }
        .brand-highlight {
            display: inline-block;
            background: linear-gradient(120deg, #ffe066 0%, #ffc078 100%);
            color: #3b1407;
            font-weight: 800;
            padding: 2px 10px;
            border-radius: 6px;
            letter-spacing: 0.02em;
            box-shadow: 0 2px 6px rgba(0, 0, 0, 0.08);
        }
        .nav-link-item {
            color: #334155;
            font-weight: 600;
            text-decoration: none;
            padding: 6px 12px;
            border-radius: 8px;
            font-size: 0.92rem;
        }
        .nav-link-item:hover, .nav-link-item.active {
            color: var(--indigo-main);
            background: #eef2ff;
        }
        .btn-indigo {
            background-color: var(--indigo-main);
            color: #fff;
            border: none;
            font-weight: 600;
        }
        .btn-indigo:hover {
            background-color: #312e81;
            color: #fff;
        }
        .btn-emerald {
            background-color: var(--green-main);
            color: #fff;
            border: none;
            font-weight: 600;
        }
        .btn-emerald:hover {
            background-color: #166534;
            color: #fff;
        }
        .btn-wa {
            background-color: #25D366;
            color: #fff;
            border: none;
            font-weight: 600;
        }
        .btn-wa:hover {
            background-color: #1ebe5d;
            color: #fff;
        }
        .hero-box {
            background: linear-gradient(120deg, #1e1b4b 0%, #312e81 55%, #1d4ed8 100%);
            color: #fff;
            border-radius: 20px;
            padding: 38px 30px;
        }
        .card-box {
            background: #fff;
            border: 1px solid #e2e8f0;
            border-radius: 16px;
            transition: all 0.2s ease;
        }
        .card-box:hover {
            box-shadow: 0 12px 24px rgba(15, 23, 42, 0.08);
            border-color: #c7d2fe;
        }
        .free-pill {
            background: #dcfce7;
            color: #166534;
            font-weight: 700;
            padding: 4px 12px;
            border-radius: 999px;
            font-size: 0.8rem;
        }
        .locked-box {
            background: #f8fafc;
            border: 1px dashed #cbd5e1;
            border-radius: 12px;
            padding: 12px;
            text-align: center;
        }
        .avatar-badge {
            width: 44px;
            height: 44px;
            border-radius: 50%;
            background: #e0f2fe;
            color: #0369a1;
            font-weight: 700;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-size: 1.1rem;
        }
    </style>
</head>
<body>

<nav class="top-nav sticky-top shadow-xs">
    <div class="container d-flex flex-wrap justify-content-between align-items-center gap-2">
        <a href="/" class="d-flex align-items-center text-decoration-none gap-2">
            <img src="{{ url_for('static', filename='kormosetu.png') }}" alt="Kormosetu Logo" class="brand-logo-img">
            <div>
                <span class="brand-highlight" style="font-size: 1.05rem;">Kormosetu</span>
                <div class="text-muted" style="font-size: 0.72rem;">Staffing &amp; Job Portal</div>
            </div>
        </a>

        {% set u = current_user_fn() %}
        {% set is_emp = is_employer_fn(u) %}
        {% set recv_cnt = employer_received_apps_count_fn() %}

        <div class="d-flex flex-wrap align-items-center gap-1">
            <a href="/" class="nav-link-item {% if active_page == 'home' %}active{% endif %}">Home</a>
            <a href="/jobs" class="nav-link-item {% if active_page == 'jobs' %}active{% endif %}">Find Jobs</a>

            {% if is_emp %}
                <a href="/employer" class="nav-link-item {% if active_page == 'employer_home' %}active{% endif %}">
                    <i class="fa-solid fa-house-user me-1"></i>Employer Home
                    {% if recv_cnt > 0 %}
                        <span class="badge bg-success ms-1">{{ recv_cnt }}</span>
                    {% endif %}
                </a>
            {% endif %}

            <a href="/plans" class="nav-link-item {% if active_page == 'plans' %}active{% endif %}">Duration &amp; Plans</a>

            <a href="/admin" class="nav-link-item {% if active_page == 'admin' %}active{% endif %} text-primary">
                <i class="fa-solid fa-shield-halved me-1"></i>Admin Login
            </a>
        </div>

        <div class="d-flex align-items-center gap-2">
            {% if u %}
                {% set sinfo = sub_info_fn(u) %}
                <span class="badge bg-{{ sinfo.badge }}-subtle text-{{ sinfo.badge }} border border-{{ sinfo.badge }}-subtle px-2 py-2">
                    {{ u.company_name or u.name }} &bull; {{ sinfo.status }}
                </span>
                <a href="/logout" class="btn btn-outline-danger btn-sm fw-semibold">Logout</a>
            {% else %}
                <a href="/auth?mode=login&role=jobseeker" class="btn btn-outline-secondary btn-sm fw-semibold">Job Seeker Login</a>
                <a href="/auth?mode=login&role=employer" class="btn btn-indigo btn-sm px-3">Employer Login</a>
            {% endif %}
        </div>
    </div>
</nav>

{% if is_emp %}
<div class="bg-white border-bottom py-2">
    <div class="container d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div class="small fw-semibold text-primary">
            <i class="fa-solid fa-user-tie me-1"></i>Employer Home ({{ u.company_name or u.name }})
        </div>
        <div class="d-flex flex-wrap gap-2">
            <a href="/employer#received-applications" class="btn btn-outline-success btn-sm fw-semibold">
                <i class="fa-solid fa-inbox me-1"></i>Received Requests ({{ recv_cnt }})
            </a>
            <a href="/jobs/new" class="btn btn-indigo btn-sm"><i class="fa-solid fa-plus me-1"></i>Post a Job</a>
            <a href="/workers" class="btn btn-emerald btn-sm"><i class="fa-solid fa-users me-1"></i>Find Workers &amp; Staff</a>
        </div>
    </div>
</div>
{% endif %}

<div class="container my-4">
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        {% for category, message in messages %}
          <div class="alert alert-{{ category }} alert-dismissible fade show shadow-sm" role="alert">
            {{ message }}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
          </div>
        {% endfor %}
      {% endif %}
    {% endwith %}

    {{ content_html | safe }}
</div>

<script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.2/dist/js/bootstrap.bundle.min.js"></script>
</body>
</html>
"""

HOME_CONTENT = """
<div class="hero-box shadow-sm mb-4">
    <div class="row align-items-center g-4">
        <div class="col-lg-7">
            <div class="d-inline-flex align-items-center gap-2 bg-white text-dark px-3 py-2 rounded-3 shadow-sm mb-3">
                <img src="{{ url_for('static', filename='kormosetu.png') }}" alt="Kormosetu Logo" style="height: 28px; width: auto; object-fit: contain;">
                <span class="brand-highlight" style="font-size: 1rem;">Kormosetu</span>
                <span class="small fw-semibold text-muted">Trusted Staffing &amp; Job Portal</span>
            </div>
            <h3 class="fw-bold display-6 mb-3">“Work is not just a way to earn a living; it’s an opportunity to turn your dreams into reality. Love what you do, value your skills, and give your best every day. Success will surely knock on your door one day.” ✨</h3>
            <p class="text-light opacity-90 mb-4">
                Employers can post jobs and access Workers &amp; Staff after <strong>Employer Login</strong> under our <strong>100% FREE Company &amp; Business Plan</strong>.
            </p>

            <form action="/jobs" method="GET" class="bg-white p-2 rounded-3 d-flex flex-wrap gap-2 shadow">
                <input type="text" name="q" class="form-control border-0 flex-grow-1" placeholder="Search job role or category (e.g. Accountant, Driver, Electrician)">
                <button type="submit" class="btn btn-indigo px-3">Find Jobs</button>
                {% if is_employer %}
                    <a href="/employer" class="btn btn-emerald px-3">Employer Home</a>
                {% else %}
                    <a href="/auth?mode=login&role=employer" class="btn btn-emerald px-3"><i class="fa-solid fa-lock me-1"></i>Employer Login to Post Job</a>
                {% endif %}
            </form>

            <div class="mt-3 small text-light opacity-90 d-flex flex-wrap gap-3">
                <span>Quick Start:</span>
                <a href="/auth?mode=register&role=employer" class="text-white fw-semibold text-decoration-underline">Company / Business Registration (FREE)</a>
                <a href="/auth?mode=register&role=jobseeker" class="text-white fw-semibold text-decoration-underline">Job Seeker Registration</a>
                <a href="/plans" class="text-white fw-semibold text-decoration-underline">View Plans &amp; Rates</a>
            </div>
        </div>

        <div class="col-lg-5">
            <div class="bg-white text-dark rounded-4 p-4 shadow mb-3">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="badge bg-primary-subtle text-primary fw-bold">Company &amp; Business Plan</span>
                    <span class="free-pill">100% FREE</span>
                </div>
                <h5 class="fw-bold mb-2">Publish Jobs Easily as an Employer</h5>
                <p class="text-muted small mb-3">Employer Login is required to post jobs and view skilled workers &amp; staff.</p>
                <ul class="list-unstyled small mb-3">
                    <li class="mb-1"><i class="fa-solid fa-check text-success me-2"></i>Company &amp; Business Plan is completely FREE</li>
                    <li class="mb-1"><i class="fa-solid fa-check text-success me-2"></i>Direct WhatsApp &amp; Call connection on Apply</li>
                    <li><i class="fa-solid fa-check text-success me-2"></i>Access Worker Profiles &amp; Applications</li>
                </ul>
                {% if is_employer %}
                    <a href="/employer" class="btn btn-indigo w-100">Open Employer Home</a>
                {% else %}
                    <a href="/auth?mode=login&role=employer" class="btn btn-indigo w-100"><i class="fa-solid fa-lock me-1"></i>Employer Login to Post a Job</a>
                {% endif %}
            </div>

            <div class="bg-white text-dark rounded-4 p-4 shadow">
                <div class="d-flex justify-content-between align-items-center mb-2">
                    <span class="badge bg-success-subtle text-success fw-bold">Job Seeker Plans</span>
                    <span class="badge bg-dark text-white">₹99 / ₹169</span>
                </div>
                <div class="row g-2 mb-3 small">
                    <div class="col-6">
                        <div class="border rounded-3 p-2 bg-light">
                            <div class="fw-bold">1 Month (30d)</div>
                            <div class="text-primary fw-bold fs-6">₹99</div>
                            <div class="text-muted" style="font-size:0.75rem;">Till {{ exp_30 }}</div>
                        </div>
                    </div>
                    <div class="col-6">
                        <div class="border rounded-3 p-2 bg-light">
                            <div class="fw-bold">2 Months (60d)</div>
                            <div class="text-success fw-bold fs-6">₹169</div>
                            <div class="text-muted" style="font-size:0.75rem;">Till {{ exp_60 }}</div>
                        </div>
                    </div>
                </div>
                <a href="/plans" class="btn btn-emerald w-100 btn-sm py-2">Choose Job Seeker Plan</a>
            </div>
        </div>
    </div>
</div>

<!-- PLANS OVERVIEW SECTION ON HOME PAGE -->
<div class="row g-4 mb-2" id="home-plans">
    <div class="col-lg-6">
        <div class="card-box p-4 h-100 border-primary border-2">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <h4 class="fw-bold mb-0">Company &amp; Business Plan</h4>
                <span class="free-pill">100% FREE</span>
            </div>
            <p class="text-muted small mb-3">For companies, showrooms, shops, and local businesses hiring staff.</p>
            <ul class="list-unstyled small mb-4">
                <li class="mb-1"><i class="fa-solid fa-check text-success me-2"></i>Post jobs across 55+ categories</li>
                <li class="mb-1"><i class="fa-solid fa-check text-success me-2"></i>Receive applications &amp; direct Call / WhatsApp</li>
                <li><i class="fa-solid fa-check text-success me-2"></i>Search &amp; contact Workers &amp; Staff</li>
            </ul>
            <a href="/auth?mode=register&role=employer" class="btn btn-indigo w-100 py-2 fw-bold">Register Company / Business (FREE)</a>
        </div>
    </div>
    <div class="col-lg-6">
        <div class="card-box p-4 h-100 border-success border-2">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <h4 class="fw-bold mb-0">Job Seeker Subscription Plans</h4>
                <span class="badge bg-success-subtle text-success fw-bold">Active Unlock</span>
            </div>
            <p class="text-muted small mb-3">Unlock full job details, company contact, and direct Apply via Call &amp; WhatsApp.</p>
            <div class="row g-2 mb-3">
                <div class="col-sm-6">
                    <div class="border rounded-3 p-3 h-100 bg-light">
                        <div class="fw-bold">1 Month Plan</div>
                        <div class="fs-4 fw-bold text-primary">₹99</div>
                        <div class="small text-muted">30 Days validity (Till {{ exp_30 }})</div>
                    </div>
                </div>
                <div class="col-sm-6">
                    <div class="border rounded-3 p-3 h-100 bg-light">
                        <div class="fw-bold">2 Months Plan</div>
                        <div class="fs-4 fw-bold text-success">₹169</div>
                        <div class="small text-muted">60 Days validity (Till {{ exp_60 }})</div>
                    </div>
                </div>
            </div>
            <a href="/plans" class="btn btn-emerald w-100 py-2 fw-bold">View All Plans &amp; Select</a>
        </div>
    </div>
</div>
"""

APPLY_CONNECT_CONTENT = """
<div class="row justify-content-center my-4">
    <div class="col-md-7 col-lg-6">
        <div class="card-box p-4 shadow-sm border-success border-2 text-center">
            <div class="mb-3">
                <span class="badge bg-success-subtle text-success px-3 py-2 rounded-pill fs-6">
                    <i class="fa-solid fa-circle-check me-1"></i>Application Saved Successfully!
                </span>
            </div>
            <h4 class="fw-bold mb-1">{{ job.title }}</h4>
            <p class="text-muted mb-3">{{ job.company_name }} &bull; {{ job.location }}</p>

            <div class="bg-light rounded-3 p-3 mb-4 text-start small border">
                <div><strong>Applicant:</strong> {{ applicant.name }} ({{ applicant.phone }})</div>
                <div><strong>Employer Phone:</strong> {{ job.contact_phone or 'Not Provided' }}</div>
                <div class="text-success mt-1"><i class="fa-solid fa-bolt me-1"></i>Opening direct WhatsApp message to Employer...</div>
            </div>

            <div class="d-grid gap-2">
                {% if wa_url %}
                <a href="{{ wa_url }}" id="directWaBtn" target="_top" class="btn btn-wa py-2 fs-6">
                    <i class="fa-brands fa-whatsapp me-2"></i>Send Direct WhatsApp to Employer
                </a>
                {% endif %}

                {% if tel_url %}
                <a href="{{ tel_url }}" target="_top" class="btn btn-emerald py-2 fs-6">
                    <i class="fa-solid fa-phone me-2"></i>Direct Call Employer ({{ job.contact_phone }})
                </a>
                {% endif %}

                <a href="/jobs" class="btn btn-outline-secondary mt-2">Back to Find Jobs</a>
            </div>
        </div>
    </div>
</div>

{% if auto_open_wa and wa_url %}
<script>
    setTimeout(function() {
        window.location.href = {{ wa_url | tojson }};
    }, 900);
</script>
{% endif %}
"""

EMPLOYER_HOME_CONTENT = """
{% set cats = categories_list_fn() %}
{% set sub_map = subcategories_map_fn() %}

<div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
    <div>
        <span class="badge bg-primary-subtle text-primary mb-1"><i class="fa-solid fa-house-user me-1"></i>Employer Home</span>
        <h3 class="fw-bold mb-0">{{ employer.company_name or employer.name }}</h3>
        <small class="text-muted">Received job requests are displayed right at the top of your Employer Home page</small>
    </div>
    <div class="d-flex flex-wrap gap-2">
        <a href="/workers" class="btn btn-emerald btn-sm"><i class="fa-solid fa-users me-1"></i>Find Workers &amp; Staff</a>
        <a href="/jobs" class="btn btn-outline-primary btn-sm fw-semibold">Browse All Jobs</a>
    </div>
</div>

<div class="card-box p-4 mb-4 border-success border-2 shadow-xs" id="received-applications">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <h5 class="fw-bold mb-0"><i class="fa-solid fa-inbox text-success me-2"></i>Received Job Applications ({{ received_apps|length }})</h5>
        <span class="badge bg-success-subtle text-success">Direct Call &amp; WhatsApp Ready</span>
    </div>

    {% if received_apps %}
    <div class="table-responsive">
        <table class="table align-middle mb-0">
            <thead class="table-light">
                <tr>
                    <th>Job Seeker / Applicant</th>
                    <th>Phone</th>
                    <th>Job Applied For</th>
                    <th>Applied At</th>
                    <th>Direct Action</th>
                </tr>
            </thead>
            <tbody>
                {% for r_app in received_apps %}
                {% set emp_wa_msg = "Hello " ~ r_app.applicant_name ~ ", we received your job application for " ~ r_app.job_title ~ " at " ~ r_app.company_name ~ " on KormoSetu. Please let us know when you are available for an interview." %}
                {% set app_wa = build_wa_url_fn(r_app.applicant_phone, emp_wa_msg) %}
                {% set app_tel = build_tel_url_fn(r_app.applicant_phone) %}
                <tr>
                    <td class="fw-bold">{{ r_app.applicant_name }}</td>
                    <td><a href="{{ app_tel }}" target="_top" class="text-success fw-semibold text-decoration-none">{{ r_app.applicant_phone }}</a></td>
                    <td>{{ r_app.job_title }} <small class="text-muted">({{ r_app.company_name }})</small></td>
                    <td class="small text-muted">{{ r_app.applied_at }}</td>
                    <td>
                        <div class="d-flex flex-wrap gap-1">
                            <a href="{{ app_tel }}" target="_top" class="btn btn-emerald btn-sm">
                                <i class="fa-solid fa-phone me-1"></i>Call
                            </a>
                            {% if app_wa %}
                            <a href="{{ app_wa }}" target="_top" class="btn btn-wa btn-sm">
                                <i class="fa-brands fa-whatsapp me-1"></i>WhatsApp
                            </a>
                            {% endif %}
                        </div>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% else %}
    <p class="text-muted small mb-0">No job applications received yet for this employer account.</p>
    {% endif %}
</div>

<div class="card-box p-4 mb-4 shadow-xs" id="post-job-box">
    <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div>
            <h5 class="fw-bold mb-0"><i class="fa-solid fa-plus-circle text-primary me-2"></i>Post a New Job</h5>
            <small class="text-muted">Selecting a Category automatically fills the Job Heading / Title</small>
        </div>
        <span class="free-pill">FREE PLAN</span>
    </div>

    <form method="POST" action="/jobs/new">
        <input type="hidden" name="redirect_to" value="employer_home">
        <div class="row g-3">
            <div class="col-md-4">
                <label class="form-label small fw-bold">Category *</label>
                <select name="category" id="categorySelect" class="form-select" onchange="populateSubcategories(true)" required>
                    {% for cat in cats %}
                    <option value="{{ cat }}">{{ cat }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="col-md-4">
                <label class="form-label small fw-bold">Job Role *</label>
                <select name="subcategory" id="subcategorySelect" class="form-select" onchange="syncTitleFromSubcategory()" required></select>
            </div>
            <div class="col-md-4">
                <label class="form-label small fw-bold">Job Heading / Title *</label>
                <input type="text" name="title" id="jobTitleInput" class="form-control" placeholder="Auto-filled from Category" required>
            </div>

            <div class="col-md-6">
                <label class="form-label small fw-bold">Company / Business Name *</label>
                <input type="text" name="company_name" value="{{ default_company }}" class="form-control" required>
            </div>
            <div class="col-md-3">
                <label class="form-label small fw-bold">Job Type *</label>
                <select name="job_type" class="form-select" required>
                    {% for jt in job_types_list %}
                    <option value="{{ jt }}">{{ jt }}</option>
                    {% endfor %}
                </select>
            </div>
            <div class="col-md-3">
                <label class="form-label small fw-bold">Openings</label>
                <input type="text" name="vacancies" class="form-control" value="2 Openings">
            </div>

            <div class="col-md-6">
                <label class="form-label small fw-bold">Location *</label>
                <input type="text" name="location" class="form-control" placeholder="e.g. Birpara / Alipurduar" required>
            </div>
            <div class="col-md-6">
                <label class="form-label small fw-bold">Salary / Wage *</label>
                <input type="text" name="salary" class="form-control" placeholder="e.g. ₹15,000 - ₹20,000 / month" required>
            </div>
            <div class="col-md-6">
                <label class="form-label small fw-bold">Contact Phone (Call &amp; WhatsApp) *</label>
                <input type="text" name="contact_phone" value="{{ default_phone }}" class="form-control" required>
            </div>
            <div class="col-md-6">
                <label class="form-label small fw-bold">Business Type</label>
                <input type="text" name="business_type" value="{{ default_btype }}" class="form-control">
            </div>
            <div class="col-12">
                <label class="form-label small fw-bold">Job Description &amp; Requirements</label>
                <textarea name="description" class="form-control" rows="2"></textarea>
            </div>
        </div>
        <div class="d-flex justify-content-end gap-2 mt-3">
            <button type="submit" class="btn btn-indigo px-4">Publish Job Post</button>
        </div>
    </form>
</div>

<div class="card-box p-4 shadow-xs">
    <h5 class="fw-bold mb-3"><i class="fa-solid fa-briefcase text-primary me-2"></i>My Posted Jobs ({{ my_jobs|length }})</h5>
    {% if my_jobs %}
    <div class="table-responsive">
        <table class="table align-middle mb-0">
            <thead class="table-light">
                <tr>
                    <th>Job Heading</th>
                    <th>Category</th>
                    <th>Location</th>
                    <th>Salary</th>
                    <th>Posted</th>
                </tr>
            </thead>
            <tbody>
                {% for j in my_jobs %}
                <tr>
                    <td class="fw-bold">{{ j.title }}</td>
                    <td>{{ j.category }}</td>
                    <td>{{ j.location }}</td>
                    <td class="text-primary fw-semibold">{{ j.salary }}</td>
                    <td class="small text-muted">{{ j.created_at }}</td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% else %}
    <p class="text-muted small mb-0">No jobs posted under this employer account yet.</p>
    {% endif %}
</div>

<script>
const SUBCATS_MAP = {{ sub_map | tojson }};
function populateSubcategories(shouldSyncTitle = true) {
    const catSel = document.getElementById("categorySelect");
    const subSel = document.getElementById("subcategorySelect");
    if (!catSel || !subSel) return;
    const selectedCat = catSel.value;
    const options = SUBCATS_MAP[selectedCat] || [selectedCat];
    subSel.innerHTML = "";
    options.forEach(function(subName) {
        const opt = document.createElement("option");
        opt.value = subName;
        opt.textContent = subName;
        subSel.appendChild(opt);
    });
    if (shouldSyncTitle) syncTitleFromSubcategory();
}
function syncTitleFromSubcategory() {
    const subSel = document.getElementById("subcategorySelect");
    const titleInp = document.getElementById("jobTitleInput");
    if (!subSel || !titleInp) return;
    if (subSel.value) titleInp.value = subSel.value;
}
document.addEventListener("DOMContentLoaded", function() { populateSubcategories(true); });
</script>
"""

JOBS_CONTENT = """
{% set cats = categories_list_fn() %}
<div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
    <div>
        <h3 class="fw-bold mb-0">Find Jobs</h3>
        <small class="text-muted">
            {% if show_full_job_details and unlocked %}
                Active subscription verified: Apply to save &amp; connect via direct Call or WhatsApp.
            {% elif logged_in and sub_status == 'Pending Approval' %}
                Your registration request is pending Admin approval. Full details unlock once approved.
            {% elif logged_in and show_full_job_details %}
                Your subscription has expired or was rejected. Renew your plan to unlock full job details.
            {% else %}
                Public preview: Headings are visible to everyone. Login with an approved account to view full details.
            {% endif %}
        </small>
    </div>
    <div class="d-flex gap-2">
        {% if not logged_in %}
            <a href="/auth?mode=login" class="btn btn-outline-primary btn-sm fw-semibold">Login to View Details</a>
        {% elif show_full_job_details and not unlocked %}
            <a href="/plans" class="btn btn-warning btn-sm fw-bold">View Plans (₹99 / ₹169)</a>
        {% endif %}
        {% if is_employer %}
            <a href="/employer" class="btn btn-indigo btn-sm">Employer Home</a>
        {% endif %}
    </div>
</div>

<form method="GET" class="bg-white p-3 rounded-4 border mb-4 shadow-xs">
    <div class="row g-2 align-items-center">
        <div class="col-md-4">
            <input type="text" name="q" value="{{ q }}" class="form-control" placeholder="Search job title, category or keyword...">
        </div>
        <div class="col-md-3">
            <select name="category" class="form-select">
                <option value="">All Categories</option>
                {% for cat in cats %}
                <option value="{{ cat }}" {% if category == cat %}selected{% endif %}>{{ cat }}</option>
                {% endfor %}
            </select>
        </div>
        <div class="col-md-3">
            <select name="job_type" class="form-select">
                <option value="">All Job Types</option>
                {% for jt in job_types_list %}
                <option value="{{ jt }}" {% if job_type == jt %}selected{% endif %}>{{ jt }}</option>
                {% endfor %}
            </select>
        </div>
        <div class="col-md-2 d-flex gap-1">
            <button type="submit" class="btn btn-indigo w-100">Filter</button>
            <a href="/jobs" class="btn btn-outline-secondary" title="Reset Filters"><i class="fa-solid fa-rotate-left"></i></a>
        </div>
    </div>
</form>

<div class="row g-3 mb-4">
    {% for job in jobs %}
    <div class="col-md-6 col-lg-4">
        <div class="card-box p-4 h-100 d-flex flex-column">
            <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="badge bg-primary-subtle text-primary fw-semibold">{{ job.category }}</span>
                <small class="text-muted">{{ job.created_at }}</small>
            </div>
            <h5 class="fw-bold mb-1">{{ job.title }}</h5>
            <div class="small text-muted mb-3">{{ job.category }}</div>

            {% if show_full_job_details and unlocked %}
                <div class="text-muted small mb-2">{{ job.company_name }} &bull; {{ job.business_type }}</div>
                <div class="small mb-3">
                    <div class="mb-1"><i class="fa-solid fa-location-dot text-danger me-1"></i> Location: <strong>{{ job.location }}</strong></div>
                    <div class="mb-1"><i class="fa-solid fa-money-bill-wave text-success me-1"></i> Salary: <strong class="text-primary">{{ job.salary }}</strong></div>
                    <div><i class="fa-solid fa-users text-secondary me-1"></i> Openings: <strong>{{ job.vacancies }}</strong> &bull; {{ job.job_type }}</div>
                </div>
                <div class="d-flex gap-2 mt-auto pt-2 border-top">
                    <button type="button" class="btn btn-outline-secondary btn-sm w-50 fw-semibold" data-bs-toggle="modal" data-bs-target="#jobModal{{ job.id }}">
                        Details
                    </button>
                    <form action="/jobs/apply/{{ job.id }}" method="POST" class="w-50">
                        <button type="submit" class="btn btn-indigo btn-sm w-100">Apply &amp; WhatsApp</button>
                    </form>
                </div>
            {% else %}
                <div class="locked-box mt-auto">
                    <div class="small text-muted mb-2"><i class="fa-solid fa-lock me-1"></i> Full job details available after login</div>
                    <a href="/auth?mode=login" class="btn btn-indigo btn-sm w-100">Login to View Details</a>
                </div>
            {% endif %}
        </div>
    </div>

    {% if show_full_job_details and unlocked %}
    {% set js_wa_msg = "Hello " ~ job.company_name ~ ", I am interested in the " ~ job.title ~ " (" ~ job.location ~ ") position posted on KormoSetu." %}
    {% set job_wa = build_wa_url_fn(job.contact_phone, js_wa_msg) %}
    {% set job_tel = build_tel_url_fn(job.contact_phone) %}
    <div class="modal fade" id="jobModal{{ job.id }}" tabindex="-1">
        <div class="modal-dialog">
            <div class="modal-content">
                <div class="modal-header">
                    <h5 class="modal-title fw-bold">{{ job.title }}</h5>
                    <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                </div>
                <div class="modal-body">
                    <p class="mb-1"><strong>Company:</strong> {{ job.company_name }} ({{ job.business_type }})</p>
                    <p class="mb-1"><strong>Category:</strong> {{ job.category }}</p>
                    <p class="mb-1"><strong>Job Type:</strong> {{ job.job_type }}</p>
                    <p class="mb-1"><strong>Location:</strong> {{ job.location }}</p>
                    <p class="mb-1"><strong>Salary:</strong> {{ job.salary }}</p>
                    <p class="mb-2"><strong>Openings:</strong> {{ job.vacancies }}</p>
                    <hr>
                    <p class="small text-muted mb-2">{{ job.description or 'Contact or apply for full job instructions.' }}</p>
                    {% if job.contact_phone %}
                    <p class="small mb-0"><strong>Contact Phone:</strong> {{ job.contact_phone }}</p>
                    {% endif %}
                </div>
                <div class="modal-footer d-flex flex-wrap gap-1">
                    {% if job_tel %}
                    <a href="{{ job_tel }}" target="_top" class="btn btn-emerald btn-sm"><i class="fa-solid fa-phone me-1"></i>Call</a>
                    {% endif %}
                    {% if job_wa %}
                    <a href="{{ job_wa }}" target="_top" class="btn btn-wa btn-sm"><i class="fa-brands fa-whatsapp me-1"></i>WhatsApp</a>
                    {% endif %}
                    <form action="/jobs/apply/{{ job.id }}" method="POST">
                        <button type="submit" class="btn btn-indigo btn-sm">Apply Now</button>
                    </form>
                </div>
            </div>
        </div>
    </div>
    {% endif %}
    {% else %}
    <div class="col-12 text-center py-5 bg-white rounded-4 border">
        <p class="text-muted mb-0">No jobs matched your filter.</p>
    </div>
    {% endfor %}
</div>

{% if show_full_job_details and my_applications %}
<div class="card-box p-4 shadow-xs">
    <h5 class="fw-bold mb-3"><i class="fa-solid fa-paper-plane text-primary me-2"></i>My Submitted Job Applications ({{ my_applications|length }})</h5>
    <div class="table-responsive">
        <table class="table align-middle mb-0">
            <thead class="table-light">
                <tr>
                    <th>Job Role</th>
                    <th>Company</th>
                    <th>Applied At</th>
                    <th>Status</th>
                </tr>
            </thead>
            <tbody>
                {% for app_item in my_applications %}
                <tr>
                    <td class="fw-bold">{{ app_item.job_title }}</td>
                    <td>{{ app_item.company_name }}</td>
                    <td class="small text-muted">{{ app_item.applied_at }}</td>
                    <td><span class="badge bg-success-subtle text-success">{{ app_item.status }}</span></td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endif %}
"""

NEW_JOB_CONTENT = """
{% set cats = categories_list_fn() %}
{% set sub_map = subcategories_map_fn() %}

<div class="row justify-content-center mb-4">
    <div class="col-lg-9">
        <div class="card-box p-4 shadow-xs">
            <div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
                <div>
                    <span class="badge bg-primary-subtle text-primary mb-1"><i class="fa-solid fa-building me-1"></i>Employer Portal</span>
                    <h4 class="fw-bold mb-0">Post a New Job</h4>
                </div>
                <div class="d-flex align-items-center gap-2">
                    <a href="/employer" class="btn btn-outline-primary btn-sm fw-semibold">Employer Home</a>
                    <a href="/workers" class="btn btn-emerald btn-sm"><i class="fa-solid fa-users me-1"></i>Find Workers &amp; Staff</a>
                    <span class="free-pill">FREE PLAN</span>
                </div>
            </div>

            <form method="POST" action="/jobs/new">
                <div class="row g-3">
                    <div class="col-md-4">
                        <label class="form-label small fw-bold">Category *</label>
                        <select name="category" id="categorySelect" class="form-select" onchange="populateSubcategories(true)" required>
                            {% for cat in cats %}
                            <option value="{{ cat }}">{{ cat }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="col-md-4">
                        <label class="form-label small fw-bold">Job Role *</label>
                        <select name="subcategory" id="subcategorySelect" class="form-select" onchange="syncTitleFromSubcategory()" required></select>
                    </div>
                    <div class="col-md-4">
                        <label class="form-label small fw-bold">Job Heading / Title *</label>
                        <input type="text" name="title" id="jobTitleInput" class="form-control" required>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small fw-bold">Company / Business Name *</label>
                        <input type="text" name="company_name" value="{{ default_company }}" class="form-control" required>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label small fw-bold">Job Type *</label>
                        <select name="job_type" class="form-select" required>
                            {% for jt in job_types_list %}
                            <option value="{{ jt }}">{{ jt }}</option>
                            {% endfor %}
                        </select>
                    </div>
                    <div class="col-md-3">
                        <label class="form-label small fw-bold">Openings</label>
                        <input type="text" name="vacancies" class="form-control" value="2 Openings">
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small fw-bold">Location *</label>
                        <input type="text" name="location" class="form-control" required>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small fw-bold">Salary / Wage *</label>
                        <input type="text" name="salary" class="form-control" required>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small fw-bold">Contact Phone *</label>
                        <input type="text" name="contact_phone" value="{{ default_phone }}" class="form-control" required>
                    </div>
                    <div class="col-md-6">
                        <label class="form-label small fw-bold">Business Type</label>
                        <input type="text" name="business_type" value="{{ default_btype }}" class="form-control">
                    </div>
                    <div class="col-12">
                        <label class="form-label small fw-bold">Job Description &amp; Requirements</label>
                        <textarea name="description" class="form-control" rows="3"></textarea>
                    </div>
                </div>
                <div class="d-flex justify-content-end gap-2 mt-4">
                    <a href="/employer" class="btn btn-outline-secondary">Cancel</a>
                    <button type="submit" class="btn btn-indigo px-4">Publish Job Post</button>
                </div>
            </form>
        </div>
    </div>
</div>
<script>
const SUBCATS_MAP = {{ sub_map | tojson }};
function populateSubcategories(shouldSyncTitle = true) {
    const catSel = document.getElementById("categorySelect");
    const subSel = document.getElementById("subcategorySelect");
    if (!catSel || !subSel) return;
    const selectedCat = catSel.value;
    const options = SUBCATS_MAP[selectedCat] || [selectedCat];
    subSel.innerHTML = "";
    options.forEach(function(subName) {
        const opt = document.createElement("option");
        opt.value = subName;
        opt.textContent = subName;
        subSel.appendChild(opt);
    });
    if (shouldSyncTitle) syncTitleFromSubcategory();
}
function syncTitleFromSubcategory() {
    const subSel = document.getElementById("subcategorySelect");
    const titleInp = document.getElementById("jobTitleInput");
    if (!subSel || !titleInp) return;
    if (subSel.value) titleInp.value = subSel.value;
}
document.addEventListener("DOMContentLoaded", function() { populateSubcategories(true); });
</script>
"""

WORKERS_CONTENT = """
{% set cats = categories_list_fn() %}
<div class="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
    <div>
        <span class="badge bg-primary-subtle text-primary mb-1"><i class="fa-solid fa-building me-1"></i>Employer Portal</span>
        <h3 class="fw-bold mb-0">Find Workers &amp; Staff</h3>
        <small class="text-muted">Direct Call and WhatsApp enabled for approved Employers</small>
    </div>
    <div class="d-flex flex-wrap align-items-center gap-2">
        <a href="/employer" class="btn btn-outline-primary btn-sm fw-semibold">Employer Home</a>
        <a href="/jobs/new" class="btn btn-indigo btn-sm"><i class="fa-solid fa-plus me-1"></i>Post a Job</a>
        <button class="btn btn-emerald btn-sm" data-bs-toggle="modal" data-bs-target="#addWorkerModal">
            + Add Worker Profile
        </button>
    </div>
</div>

<form method="GET" class="bg-white p-3 rounded-4 border mb-4 shadow-xs">
    <div class="row g-2 align-items-center">
        <div class="col-md-5">
            <input type="text" name="q" value="{{ q }}" class="form-control" placeholder="Search worker name or skill...">
        </div>
        <div class="col-md-4">
            <select name="category" class="form-select">
                <option value="">All Categories</option>
                {% for cat in cats %}
                <option value="{{ cat }}" {% if category == cat %}selected{% endif %}>{{ cat }}</option>
                {% endfor %}
            </select>
        </div>
        <div class="col-md-3 d-flex gap-2">
            <button type="submit" class="btn btn-indigo w-100">Filter</button>
            <a href="/workers" class="btn btn-outline-secondary">Reset</a>
        </div>
    </div>
</form>

<div class="row g-3">
    {% for w in workers %}
    {% set w_msg = "Hello " ~ w.name ~ ", we saw your " ~ w.skill_badge ~ " profile on KormoSetu and have a job opportunity for you." %}
    {% set w_wa = build_wa_url_fn(w.phone, w_msg) %}
    {% set w_tel = build_tel_url_fn(w.phone) %}
    <div class="col-md-6 col-lg-4">
        <div class="card-box p-4 h-100 d-flex flex-column">
            <div class="d-flex justify-content-between align-items-start mb-3">
                <div class="d-flex align-items-center gap-2">
                    <span class="avatar-badge">{{ w.name[:1] }}</span>
                    <div>
                        <h5 class="fw-bold mb-0">{{ w.name }} <i class="fa-solid fa-circle-check text-primary small"></i></h5>
                        <span class="badge bg-info-subtle text-dark fw-semibold mt-1">{{ w.category }}</span>
                    </div>
                </div>
                {% if unlocked and w.shortlisted %}
                    <span class="badge bg-warning-subtle text-dark border">Shortlisted</span>
                {% endif %}
            </div>

            {% if unlocked %}
                <div class="small text-muted mb-2">{{ w.gender_role }} &bull; <strong>{{ w.skill_badge }}</strong></div>
                <div class="small mb-3">
                    <div class="mb-1"><i class="fa-solid fa-location-dot text-danger me-1"></i> Location: <strong>{{ w.location }}</strong></div>
                    <div class="mb-1"><i class="fa-solid fa-briefcase text-secondary me-1"></i> Experience: <strong>{{ w.experience }}</strong> &bull; <span class="text-success">{{ w.availability }}</span></div>
                    <div class="mb-1"><i class="fa-solid fa-coins text-warning me-1"></i> Expected Salary: <strong class="text-primary">{{ w.expected_salary }}</strong></div>
                    <div><i class="fa-solid fa-phone text-success me-1"></i> Phone: <a href="{{ w_tel }}" target="_top" class="fw-bold text-success text-decoration-none">{{ w.phone }}</a></div>
                </div>

                <div class="d-flex gap-2 mt-auto pt-2 border-top">
                    <a href="{{ w_tel }}" target="_top" class="btn btn-emerald btn-sm w-50">
                        <i class="fa-solid fa-phone me-1"></i>Call
                    </a>
                    {% if w_wa %}
                    <a href="{{ w_wa }}" target="_top" class="btn btn-wa btn-sm w-50">
                        <i class="fa-brands fa-whatsapp me-1"></i>WhatsApp
                    </a>
                    {% endif %}
                </div>
            {% else %}
                <div class="locked-box mt-auto border-warning">
                    <div class="small text-dark fw-semibold mb-2"><i class="fa-solid fa-clock me-1"></i> {{ sub_status }}</div>
                    <a href="/plans" class="btn btn-warning btn-sm w-100 fw-bold">Check Account Status</a>
                </div>
            {% endif %}
        </div>
    </div>
    {% endfor %}
</div>

<div class="modal fade" id="addWorkerModal" tabindex="-1">
    <div class="modal-dialog">
        <form action="/workers/add" method="POST" class="modal-content">
            <div class="modal-header">
                <h5 class="modal-title fw-bold">Add Worker / Staff Profile</h5>
                <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
            </div>
            <div class="modal-body">
                <div class="mb-2">
                    <label class="form-label small fw-bold">Full Name *</label>
                    <input type="text" name="name" class="form-control" required>
                </div>
                <div class="row g-2 mb-2">
                    <div class="col-6">
                        <label class="form-label small fw-bold">Role / Gender *</label>
                        <input type="text" name="gender_role" class="form-control" placeholder="e.g. Male • Technician" required>
                    </div>
                    <div class="col-6">
                        <label class="form-label small fw-bold">Category *</label>
                        <select name="category" class="form-select" required>
                            {% for cat in cats %}
                            <option value="{{ cat }}">{{ cat }}</option>
                            {% endfor %}
                        </select>
                    </div>
                </div>
                <div class="mb-2">
                    <label class="form-label small fw-bold">Primary Skill *</label>
                    <input type="text" name="skill_badge" class="form-control" required>
                </div>
                <div class="row g-2 mb-2">
                    <div class="col-6">
                        <label class="form-label small fw-bold">Location *</label>
                        <input type="text" name="location" class="form-control" required>
                    </div>
                    <div class="col-6">
                        <label class="form-label small fw-bold">Experience *</label>
                        <input type="text" name="experience" class="form-control" required>
                    </div>
                </div>
                <div class="row g-2 mb-2">
                    <div class="col-6">
                        <label class="form-label small fw-bold">Expected Salary *</label>
                        <input type="text" name="expected_salary" class="form-control" required>
                    </div>
                    <div class="col-6">
                        <label class="form-label small fw-bold">Phone Number *</label>
                        <input type="text" name="phone" class="form-control" required>
                    </div>
                </div>
            </div>
            <div class="modal-footer">
                <button type="button" class="btn btn-secondary btn-sm" data-bs-dismiss="modal">Cancel</button>
                <button type="submit" class="btn btn-emerald btn-sm">Save Profile</button>
            </div>
        </form>
    </div>
</div>
"""

PLANS_CONTENT = """
<div class="text-center mb-4">
    <h2 class="fw-bold">1 Month &amp; 2 Month Subscription Plans</h2>
    <p class="text-muted">Company &amp; Business Plan is <strong>100% FREE</strong>. Job Seeker plans: <strong>₹99 (30 Days)</strong> &amp; <strong>₹169 (60 Days)</strong>.</p>
</div>
<div class="row g-4">
    <div class="col-lg-6">
        <div class="card-box p-4 h-100 border-primary border-2">
            <h4 class="fw-bold mb-1">Company &amp; Business Plan — FREE</h4>
            <p class="text-muted small mb-3">Unlimited job posts + Direct Call &amp; WhatsApp with applicants</p>
            <form action="/plans/activate-free-company" method="POST">
                <button type="submit" class="btn btn-indigo w-100 py-2 fw-bold">Request / Activate Free Business Plan</button>
            </form>
        </div>
    </div>
    <div class="col-lg-6">
        <div class="card-box p-4 h-100 border-success border-2">
            <h4 class="fw-bold mb-1">Job Seeker Plan</h4>
            <div class="row g-3 mt-2">
                <div class="col-sm-6">
                    <form action="/plans/select-jobseeker" method="POST">
                        <input type="hidden" name="plan_code" value="1m_99">
                        <button type="submit" class="btn btn-dark btn-sm w-100 fw-bold">1 Month — ₹99 (Till {{ exp_30 }})</button>
                    </form>
                </div>
                <div class="col-sm-6">
                    <form action="/plans/select-jobseeker" method="POST">
                        <input type="hidden" name="plan_code" value="2m_169">
                        <button type="submit" class="btn btn-emerald btn-sm w-100 fw-bold">2 Months — ₹169 (Till {{ exp_60 }})</button>
                    </form>
                </div>
            </div>
        </div>
    </div>
</div>
"""

AUTH_CONTENT = """
<div class="row justify-content-center">
    <div class="col-md-6 col-lg-5">
        <div class="card-box p-4 shadow-sm">
            <div class="d-flex justify-content-between align-items-center mb-3">
                <h4 class="fw-bold mb-0">{% if mode == 'register' %}Register Request{% else %}{{ 'Employer Login' if role == 'employer' else 'Job Seeker Login' }}{% endif %}</h4>
                <span class="free-pill">Business Plan FREE</span>
            </div>
            <div class="btn-group w-100 mb-3">
                <a href="/auth?mode=login&role={{ role }}" class="btn btn-sm {% if mode != 'register' %}btn-indigo{% else %}btn-outline-secondary{% endif %}">Login</a>
                <a href="/auth?mode=register&role={{ role }}" class="btn btn-sm {% if mode == 'register' %}btn-indigo{% else %}btn-outline-secondary{% endif %}">Register</a>
            </div>
            <form method="POST" autocomplete="off">
                <input type="hidden" name="mode" value="{{ mode }}">
                {% if mode == 'register' %}
                <div class="mb-2">
                    <label class="form-label small fw-bold">Account Role *</label>
                    <select name="role" class="form-select" id="roleSelect" onchange="togglePlanField()">
                        <option value="employer" {% if role == 'employer' %}selected{% endif %}>Company / Business (FREE)</option>
                        <option value="jobseeker" {% if role == 'jobseeker' %}selected{% endif %}>Job Seeker (₹99 / ₹169 Plans)</option>
                    </select>
                </div>
                <div class="mb-2" id="planDurationBox" style="display: none;">
                    <label class="form-label small fw-bold">Select Subscription Duration *</label>
                    <select name="duration_plan" class="form-select">
                        <option value="1m_99">1 Month (30 Days) — ₹99</option>
                        <option value="2m_169">2 Months (60 Days) — ₹169</option>
                    </select>
                </div>
                <div class="mb-2">
                    <label class="form-label small fw-bold">Full Name *</label>
                    <input type="text" name="name" class="form-control" required>
                </div>
                <div class="mb-2">
                    <label class="form-label small fw-bold">Company / Business Name</label>
                    <input type="text" name="company_name" class="form-control">
                </div>
                {% endif %}
                <div class="mb-2">
                    <label class="form-label small fw-bold">Mobile Number *</label>
                    <input type="tel" name="phone" class="form-control" required>
                </div>
                <div class="mb-3">
                    <label class="form-label small fw-bold">Password *</label>
                    <input type="password" name="password" class="form-control" required>
                </div>
                <button type="submit" class="btn btn-indigo w-100 py-2 fw-bold">
                    {% if mode == 'register' %}Send Registration Request to Admin{% else %}Login &amp; Unlock Details{% endif %}
                </button>
            </form>
        </div>
    </div>
</div>
<script>
function togglePlanField() {
    var sel = document.getElementById('roleSelect');
    var box = document.getElementById('planDurationBox');
    if (sel && box) box.style.display = sel.value === 'jobseeker' ? 'block' : 'none';
}
togglePlanField();
</script>
"""

ADMIN_LOGIN_CONTENT = """
<div class="row justify-content-center">
    <div class="col-md-5 col-lg-4">
        <div class="card-box p-4 shadow-sm text-center">
            <h4 class="fw-bold mb-3">Admin Login</h4>
            <form method="POST">
                <input type="password" name="admin_password" class="form-control mb-3" placeholder="Admin password" required>
                <button type="submit" class="btn btn-indigo w-100 fw-bold">Unlock Admin Panel</button>
            </form>
        </div>
    </div>
</div>
"""

ADMIN_DASHBOARD_CONTENT = """
<div class="d-flex justify-content-between align-items-center mb-3">
    <h3 class="fw-bold mb-0">Admin Approvals &amp; Subscriptions ({{ today_str }})</h3>
    <a href="/admin/logout" class="btn btn-outline-danger btn-sm">Exit Admin</a>
</div>

<div class="card-box p-4 mb-4 border-warning border-2">
    <h5 class="fw-bold mb-3">Pending Requests ({{ pending_users|length }})</h5>
    {% if pending_users %}
    <div class="table-responsive">
        <table class="table align-middle mb-0">
            <thead class="table-light">
                <tr><th>Name / Company</th><th>Role</th><th>Action</th></tr>
            </thead>
            <tbody>
                {% for pu in pending_users %}
                <tr>
                    <td><strong>{{ pu.company_name or pu.name }}</strong> ({{ pu.phone }})</td>
                    <td>{{ pu.role|capitalize }} &bull; {{ pu.plan_label }}</td>
                    <td class="d-flex gap-1">
                        {% if pu.role == 'employer' %}
                        <form action="/admin/approve/{{ pu.id }}" method="POST"><input type="hidden" name="preset" value="free"><button class="btn btn-emerald btn-sm">Approve FREE</button></form>
                        {% else %}
                        <form action="/admin/approve/{{ pu.id }}" method="POST"><input type="hidden" name="preset" value="30"><button class="btn btn-primary btn-sm">+30d</button></form>
                        <form action="/admin/approve/{{ pu.id }}" method="POST"><input type="hidden" name="preset" value="60"><button class="btn btn-emerald btn-sm">+60d</button></form>
                        {% endif %}
                        <form action="/admin/reject/{{ pu.id }}" method="POST"><button class="btn btn-outline-danger btn-sm">Reject</button></form>
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
    {% else %}
    <p class="text-muted small mb-0">No pending requests.</p>
    {% endif %}
</div>

<div class="card-box p-3">
    <h5 class="fw-bold mb-3">All Accounts</h5>
    <div class="table-responsive">
        <table class="table align-middle mb-0">
            <thead class="table-light">
                <tr><th>User</th><th>Plan &amp; Expiry</th><th>Status</th><th>Contact</th></tr>
            </thead>
            <tbody>
                {% for row in user_rows %}
                {% set u = row.user %}
                {% set info = row.info %}
                <tr>
                    <td><strong>{{ u.company_name or u.name }}</strong><br><small class="text-muted">{{ u.phone }}</small></td>
                    <td>{{ u.plan_label }}<br><small>Expiry: {{ u.plan_expires_at }}</small></td>
                    <td><span class="badge bg-{{ info.badge }}">{{ info.status }}</span></td>
                    <td class="d-flex gap-1">
                        <a href="{{ build_tel_url_fn(u.phone) }}" target="_top" class="btn btn-outline-primary btn-sm"><i class="fa-solid fa-phone"></i> Call</a>
                        {% if info.wa_url %}
                        <a href="{{ info.wa_url }}" target="_top" class="btn btn-wa btn-sm"><i class="fa-brands fa-whatsapp"></i> Remind</a>
                        {% endif %}
                    </td>
                </tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
"""


def render_page(template_body, title, active_page, **ctx):
    inner = render_template_string(template_body, **ctx)
    return render_template_string(
        BASE_HTML,
        title=title,
        active_page=active_page,
        content_html=inner,
    )


# ---------------- ROUTES ---------------- #
@app.route("/")
def home():
    u = get_current_user()
    today = date.today()
    return render_page(
        HOME_CONTENT,
        title="Kormosetu - Staffing & Job Portal",
        active_page="home",
        is_employer=is_employer_logged_in(u),
        today_str=today.strftime("%Y-%m-%d"),
        exp_30=(today + timedelta(days=30)).strftime("%Y-%m-%d"),
        exp_60=(today + timedelta(days=60)).strftime("%Y-%m-%d"),
    )


@app.route("/employer")
def employer_home():
    u = get_current_user()
    if not is_employer_logged_in(u):
        flash("Employer Login is required to view Employer Home.", "warning")
        return redirect(url_for("auth_page", mode="login", role="employer"))

    received_apps = get_employer_applications(u)
    my_jobs = JobPost.query.filter_by(posted_by_id=u.id).order_by(JobPost.id.desc()).all()

    return render_page(
        EMPLOYER_HOME_CONTENT,
        title="Employer Home - Kormosetu",
        active_page="employer_home",
        employer=u,
        received_apps=received_apps,
        my_jobs=my_jobs,
        default_company=(u.company_name or "") if u else "",
        default_phone=(u.phone or "") if u else "",
        default_btype=(u.business_type or "Office / Company") if u else "Office / Company",
    )


@app.route("/jobs")
def jobs_list():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    job_type = request.args.get("job_type", "").strip()

    query = JobPost.query
    if category:
        query = query.filter(JobPost.category == category)
    if job_type:
        query = query.filter(JobPost.job_type == job_type)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            (JobPost.title.ilike(like_q))
            | (JobPost.category.ilike(like_q))
            | (JobPost.subcategory.ilike(like_q))
            | (JobPost.location.ilike(like_q))
        )

    jobs = query.order_by(JobPost.id.desc()).all()
    u = get_current_user()
    sinfo = get_subscription_info(u)

    my_applications = []
    if u and SHOW_FULL_JOB_DETAILS_ON_FIND_JOBS:
        my_applications = (
            JobApplication.query.filter_by(applicant_id=u.id)
            .order_by(JobApplication.id.desc())
            .all()
        )

    return render_page(
        JOBS_CONTENT,
        title="Find Jobs - Kormosetu",
        active_page="jobs",
        jobs=jobs,
        q=q,
        category=category,
        job_type=job_type,
        logged_in=bool(u),
        is_employer=is_employer_logged_in(u),
        unlocked=can_unlock_details(u),
        sub_status=sinfo["status"],
        my_applications=my_applications,
    )


@app.route("/jobs/new", methods=["GET", "POST"])
def new_job():
    u = get_current_user()
    if not is_employer_logged_in(u):
        flash("Employer Login is required to post a job.", "warning")
        return redirect(url_for("auth_page", mode="login", role="employer"))

    cats = get_categories()
    if request.method == "POST":
        redirect_target = request.form.get("redirect_to", "jobs_list")
        try:
            category = (request.form.get("category") or (cats[0] if cats else "Office Assistant")).strip()
            subcategory = (request.form.get("subcategory") or category).strip()
            title = (request.form.get("title") or subcategory or category).strip()
            company_name = (request.form.get("company_name") or "").strip()
            location = (request.form.get("location") or "").strip()
            salary = (request.form.get("salary") or "").strip()

            if not title or not company_name or not location or not salary:
                flash("Please fill all required fields (*).", "danger")
                return redirect(url_for("employer_home" if redirect_target == "employer_home" else "new_job"))

            job = JobPost(
                title=title,
                company_name=company_name,
                business_type=(request.form.get("business_type") or "Office / Company").strip(),
                category=category,
                subcategory=subcategory or title,
                job_type=(request.form.get("job_type") or JOB_TYPES[0]).strip(),
                location=location,
                salary=salary,
                vacancies=(request.form.get("vacancies") or "2 Openings").strip(),
                description=(request.form.get("description") or "").strip(),
                contact_phone=(request.form.get("contact_phone") or u.phone or "").strip(),
                posted_by_id=u.id if u else None,
                created_at="Just now",
            )
            db.session.add(job)
            db.session.commit()
            flash("Job posted successfully under the FREE Company & Business Plan!", "success")
            return redirect(url_for("employer_home" if redirect_target == "employer_home" else "jobs_list"))
        except Exception as e:
            db.session.rollback()
            flash(f"Error while saving job post: {str(e)}", "danger")
            return redirect(url_for("employer_home" if redirect_target == "employer_home" else "new_job"))

    return render_page(
        NEW_JOB_CONTENT,
        title="Post New Job - Kormosetu",
        active_page="post_job",
        default_company=(u.company_name or "") if u else "",
        default_phone=(u.phone or "") if u else "",
        default_btype=(u.business_type or "Office / Company") if u else "Office / Company",
    )


@app.route("/jobs/apply/<int:job_id>", methods=["POST"])
def apply_job(job_id):
    u = get_current_user()
    if not u:
        flash("Please login to view job details and apply.", "warning")
        return redirect(url_for("auth_page", mode="login"))
    if not can_unlock_details(u):
        flash("Your account is pending approval or expired.", "warning")
        return redirect(url_for("plans_page"))

    job = db.get_or_404(JobPost, job_id)
    target_employer_id = job.posted_by_id
    employer_obj = db.session.get(UserAccount, target_employer_id) if target_employer_id else None

    if not employer_obj and job.company_name:
        employer_obj = UserAccount.query.filter(
            UserAccount.role == "employer",
            UserAccount.company_name.ilike(job.company_name.strip()),
        ).first()
        if employer_obj:
            target_employer_id = employer_obj.id

    emp_phone = (job.contact_phone or "").strip() or (employer_obj.phone if employer_obj else "")

    existing = JobApplication.query.filter_by(job_id=job.id, applicant_id=u.id).first()
    if not existing:
        app_record = JobApplication(
            job_id=job.id,
            job_title=job.title,
            company_name=job.company_name,
            employer_id=target_employer_id,
            applicant_id=u.id,
            applicant_name=u.name,
            applicant_phone=u.phone,
            status="Applied",
            applied_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        )
        db.session.add(app_record)
        db.session.commit()

    wa_msg = (
        f"Hello {job.company_name}, I have applied for the post of *{job.title}* "
        f"({job.location}) on Kormosetu.\n"
        f"Name: {u.name}\n"
        f"Phone: {u.phone}"
    )
    wa_url = build_wa_url(emp_phone, wa_msg)
    tel_url = build_tel_url(emp_phone)

    return render_page(
        APPLY_CONNECT_CONTENT,
        title="Application Saved - Connect Employer",
        active_page="jobs",
        job=job,
        applicant=u,
        wa_url=wa_url,
        tel_url=tel_url,
        auto_open_wa=True,
    )


@app.route("/workers")
def workers_list():
    u = get_current_user()
    if not is_employer_logged_in(u):
        flash("Find Workers & Staff is available only inside Employer Login.", "warning")
        return redirect(url_for("auth_page", mode="login", role="employer"))

    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()

    query = WorkerProfile.query
    if category:
        query = query.filter(WorkerProfile.category == category)
    if q:
        like_q = f"%{q}%"
        query = query.filter(
            (WorkerProfile.name.ilike(like_q))
            | (WorkerProfile.category.ilike(like_q))
            | (WorkerProfile.skill_badge.ilike(like_q))
        )

    workers = query.order_by(WorkerProfile.id.asc()).all()
    sinfo = get_subscription_info(u)
    return render_page(
        WORKERS_CONTENT,
        title="Find Workers & Staff - Kormosetu",
        active_page="workers",
        workers=workers,
        q=q,
        category=category,
        logged_in=bool(u),
        unlocked=can_unlock_details(u),
        sub_status=sinfo["status"],
    )


@app.route("/workers/add", methods=["POST"])
def add_worker():
    u = get_current_user()
    if not is_employer_logged_in(u):
        flash("Only logged-in Employers can add worker profiles.", "warning")
        return redirect(url_for("auth_page", mode="login", role="employer"))

    cats = get_categories()
    try:
        worker = WorkerProfile(
            name=(request.form.get("name") or "").strip(),
            gender_role=(request.form.get("gender_role") or "").strip(),
            skill_badge=(request.form.get("skill_badge") or "").strip(),
            category=(request.form.get("category") or (cats[0] if cats else "Office Assistant")).strip(),
            location=(request.form.get("location") or "").strip(),
            experience=(request.form.get("experience") or "").strip(),
            expected_salary=(request.form.get("expected_salary") or "").strip(),
            phone=(request.form.get("phone") or "").strip(),
        )
        db.session.add(worker)
        db.session.commit()
        flash(f"Worker profile for '{worker.name}' added successfully!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error adding worker profile: {str(e)}", "danger")
    return redirect(url_for("workers_list"))


@app.route("/plans")
def plans_page():
    today = date.today()
    return render_page(
        PLANS_CONTENT,
        title="Duration & Plans - Kormosetu",
        active_page="plans",
        today_str=today.strftime("%Y-%m-%d"),
        exp_30=(today + timedelta(days=30)).strftime("%Y-%m-%d"),
        exp_60=(today + timedelta(days=60)).strftime("%Y-%m-%d"),
    )


@app.route("/plans/activate-free-company", methods=["POST"])
def activate_free_company():
    u = get_current_user()
    if not u:
        return redirect(url_for("auth_page", mode="register", role="employer"))
    u.role = "employer"
    u.plan_label = "Company & Business Plan (FREE)"
    u.plan_expires_at = "Lifetime FREE"
    u.approval_status = "pending"
    db.session.commit()
    flash("FREE Company & Business Plan request sent to Admin for approval!", "info")
    return redirect(url_for("jobs_list"))


@app.route("/plans/select-jobseeker", methods=["POST"])
def select_jobseeker_plan():
    code = request.form.get("plan_code", "1m_99")
    u = get_current_user()
    if not u:
        return redirect(url_for("auth_page", mode="register", role="jobseeker"))

    today = date.today()
    if code == "2m_169":
        u.plan_label = "Job Seeker Plan (₹169 / 2 Months)"
        u.plan_expires_at = (today + timedelta(days=60)).strftime("%Y-%m-%d")
    else:
        u.plan_label = "Job Seeker Plan (₹99 / 1 Month)"
        u.plan_expires_at = (today + timedelta(days=30)).strftime("%Y-%m-%d")

    u.role = "jobseeker"
    u.approval_status = "pending"
    db.session.commit()
    flash("Plan request sent to Admin!", "info")
    return redirect(url_for("jobs_list"))


@app.route("/auth", methods=["GET", "POST"])
def auth_page():
    mode = request.args.get("mode", "login")
    role = request.args.get("role", "employer")

    if request.method == "POST":
        post_mode = request.form.get("mode", "login")
        phone = (request.form.get("phone") or "").strip()
        password = (request.form.get("password") or "").strip()

        if post_mode == "register":
            name = (request.form.get("name") or "").strip()
            reg_role = (request.form.get("role") or "employer").strip()
            company_name = (request.form.get("company_name") or "").strip()
            duration_plan = request.form.get("duration_plan", "1m_99")

            if UserAccount.query.filter_by(phone=phone).first():
                flash("Phone number already exists. Please login.", "warning")
                return redirect(url_for("auth_page", mode="login", role=reg_role))

            today = date.today()
            if reg_role == "employer":
                plan_label = "Company & Business Plan (FREE)"
                exp_str = "Lifetime FREE"
            elif duration_plan == "2m_169":
                plan_label = "Job Seeker Plan (₹169 / 2 Months)"
                exp_str = (today + timedelta(days=60)).strftime("%Y-%m-%d")
            else:
                plan_label = "Job Seeker Plan (₹99 / 1 Month)"
                exp_str = (today + timedelta(days=30)).strftime("%Y-%m-%d")

            new_user = UserAccount(
                name=name,
                phone=phone,
                password=password,
                role=reg_role,
                company_name=company_name or (name if reg_role == "employer" else ""),
                plan_label=plan_label,
                plan_expires_at=exp_str,
                approval_status="pending",
                created_at=today.strftime("%Y-%m-%d"),
            )
            db.session.add(new_user)
            db.session.commit()
            session["user_id"] = new_user.id
            flash("Registration request sent to Admin!", "info")
            return redirect(url_for("employer_home" if reg_role == "employer" else "jobs_list"))
        else:
            user = UserAccount.query.filter_by(phone=phone, password=password).first()
            if user:
                session["user_id"] = user.id
                flash(f"Welcome back, {user.company_name or user.name}!", "success")
                return redirect(url_for("employer_home" if user.role == "employer" else "jobs_list"))
            flash("Invalid phone number or password.", "danger")

    return render_page(
        AUTH_CONTENT,
        title="Login / Register - Kormosetu",
        active_page="home",
        mode=mode,
        role=role,
    )


@app.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


# ---------------- ADMIN ROUTES ---------------- #
@app.route("/admin", methods=["GET", "POST"])
def admin_panel():
    if not session.get("kormosetu_admin"):
        if request.method == "POST":
            if request.form.get("admin_password") == ADMIN_PASSWORD:
                session["kormosetu_admin"] = True
                return redirect(url_for("admin_panel"))
            flash("Invalid Admin Password!", "danger")
        return render_page(ADMIN_LOGIN_CONTENT, title="Admin Login", active_page="admin")

    pending_users = UserAccount.query.filter_by(approval_status="pending").order_by(UserAccount.id.desc()).all()
    users = UserAccount.query.order_by(UserAccount.id.desc()).all()
    user_rows = [{"user": u, "info": get_subscription_info(u)} for u in users]

    return render_page(
        ADMIN_DASHBOARD_CONTENT,
        title="Admin Panel",
        active_page="admin",
        pending_users=pending_users,
        user_rows=user_rows,
        today_str=date.today().strftime("%Y-%m-%d"),
    )


@app.route("/admin/approve/<int:user_id>", methods=["POST"])
def admin_approve_user(user_id):
    if not session.get("kormosetu_admin"):
        return redirect(url_for("admin_panel"))
    u = db.get_or_404(UserAccount, user_id)
    preset = request.form.get("preset")
    today = date.today()
    u.approval_status = "approved"
    if u.role == "employer" or preset == "free":
        u.role = "employer"
        u.plan_label = "Company & Business Plan (FREE)"
        u.plan_expires_at = "Lifetime FREE"
    elif preset == "60":
        u.plan_label = "Job Seeker Plan (₹169 / 2 Months)"
        u.plan_expires_at = (today + timedelta(days=60)).strftime("%Y-%m-%d")
    else:
        u.plan_label = "Job Seeker Plan (₹99 / 1 Month)"
        u.plan_expires_at = (today + timedelta(days=30)).strftime("%Y-%m-%d")
    db.session.commit()
    flash(f"Approved {u.company_name or u.name}!", "success")
    return redirect(url_for("admin_panel"))


@app.route("/admin/reject/<int:user_id>", methods=["POST"])
def admin_reject_user(user_id):
    if not session.get("kormosetu_admin"):
        return redirect(url_for("admin_panel"))
    u = db.get_or_404(UserAccount, user_id)
    u.approval_status = "rejected"
    db.session.commit()
    flash("Request rejected.", "warning")
    return redirect(url_for("admin_panel"))


@app.route("/admin/logout")
def admin_logout():
    session.pop("kormosetu_admin", None)
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
