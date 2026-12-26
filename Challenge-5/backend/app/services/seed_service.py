from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.models.challenge import ChallengeStage
from app.models.customer import Customer, Lead
from app.models.user import Role, User


def seed_database(db: Session) -> None:
    """Idempotently seed fictional roles, users, customers, leads, and CTF stages."""
    # 1. Roles
    role_specs = [
        ("ADMIN", "Full CRM administration, settings, and challenge oversight."),
        ("SALES_MANAGER", "Manage sales team pipeline, reports, and customer accounts."),
        ("SALES_REPRESENTATIVE", "Manage assigned customers and perform customer searches."),
        ("CTF_PARTICIPANT", "Competition participant with access to sequential CTF challenges only."),
    ]
    roles_by_name: dict[str, Role] = {}
    for name, desc in role_specs:
        role = db.query(Role).filter(Role.name == name).first()
        if not role:
            role = Role(name=name, description=desc)
            db.add(role)
            db.flush()
        roles_by_name[name] = role

    # 2. Fictional Users
    user_specs = [
        ("admin@example.com", "Elena Rostova", "AdminPass!2026", "ADMIN"),
        ("manager@example.com", "Marcus Vance", "ManagerPass!2026", "SALES_MANAGER"),
        ("rep@example.com", "Jordan Hayes", "RepPass!2026", "SALES_REPRESENTATIVE"),
    ]
    users_by_email: dict[str, User] = {}
    for email, full_name, password, role_name in user_specs:
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                email=email,
                full_name=full_name,
                hashed_password=get_password_hash(password),
                is_active=True,
                role_id=roles_by_name[role_name].id,
            )
            db.add(user)
            db.flush()
        users_by_email[email] = user

    rep_id = users_by_email["rep@example.com"].id
    mgr_id = users_by_email["manager@example.com"].id

    # 3. Fictional Customers (12 standard + 1 hidden Stage 1 target)
    customer_specs = [
        ("Liam Thornton", "l.thornton@northstar-logistics.local", "Northstar Logistics", "+1-555-0101", "Active", "Enterprise", "Q4 fleet renewal scheduled.", False, rep_id),
        ("Maya Lin", "m.lin@bluepeak-mfg.local", "BluePeak Manufacturing", "+1-555-0102", "Active", "Enterprise", "Annual SLA review completed.", False, rep_id),
        ("Noah Castellano", "n.castellano@harborline-med.local", "Harborline Medical", "+1-555-0103", "Active", "Growth", "Interested in multi-site licensing.", False, rep_id),
        ("Chloe Bennett", "c.bennett@cedarridge-retail.local", "CedarRidge Retail", "+1-555-0104", "Onboarding", "Standard", "POS integration in progress.", False, rep_id),
        ("Ethan Kowalski", "e.kowalski@suncrest-energy.local", "Suncrest Energy", "+1-555-0105", "Active", "Enterprise", "Expanding regional analytics seats.", False, mgr_id),
        ("Sophia Patel", "s.patel@metrogrid-transit.local", "MetroGrid Transit", "+1-555-0106", "Active", "Growth", "Procurement sign-off received.", False, rep_id),
        ("Lucas Moreau", "l.moreau@silverleaf-foods.local", "SilverLeaf Foods", "+1-555-0107", "Inactive", "Standard", "Paused until next fiscal quarter.", False, mgr_id),
        ("Hannah Abbott", "h.abbott@ironclad-sec.local", "Ironclad Security", "+1-555-0108", "Active", "Enterprise", "Security compliance questionnaire approved.", False, rep_id),
        ("Oliver Grant", "o.grant@apexia-bio.local", "Apexia Bio", "+1-555-0109", "Active", "Growth", " Lab inventory module trial active.", False, mgr_id),
        ("Zoe Nakamura", "z.nakamura@clearwave-tel.local", "ClearWave Telecom", "+1-555-0110", "Active", "Enterprise", "Executive sponsor call next Tuesday.", False, rep_id),
        ("Daniel Brooks", "d.brooks@oakwood-fin.local", "Oakwood Financial", "+1-555-0111", "Onboarding", "Growth", "SSO configuration pending.", False, mgr_id),
        ("Amelia Foster", "a.foster@beaconpoint-media.local", "BeaconPoint Media", "+1-555-0112", "Active", "Standard", "Renewal quote sent.", False, rep_id),
        # Hidden Stage 1 Target Record (assigned to rep_id so rep can solve Stage 1 within scope)
        (
            "Evelyn Vance (Classified)",
            "e.vance@blackvault-holdings.local",
            "BlackVault Holdings",
            "+1-555-0199",
            "Restricted",
            "Executive",
            "Confidential M&A account. BlackVault Holdings executive dossier linked to Lead Portal acquisition pipeline.",
            True,
            rep_id,
        ),
    ]
    for full_name, email, company, phone, status, tier, notes, is_hidden, assigned_id in customer_specs:
        existing = db.query(Customer).filter(Customer.email == email).first()
        if not existing:
            db.add(
                Customer(
                    full_name=full_name,
                    email=email,
                    company=company,
                    phone=phone,
                    status=status,
                    account_tier=tier,
                    notes=notes,
                    is_hidden=is_hidden,
                    assigned_rep_id=assigned_id,
                )
            )
        elif is_hidden:
            if existing.assigned_rep_id != assigned_id:
                existing.assigned_rep_id = assigned_id
            if existing.notes != notes:
                existing.notes = notes

    # 4. Fictional Leads (visible leads + 1 hidden Stage 2 target)
    lead_specs = [
        ("Victor Hale", "v.hale@kestrel-aero.local", "Kestrel Aerospace", "Partner Referral", "Proposal", 85000.00, "Awaiting technical security review.", False),
        ("Nora Lindqvist", "n.lindqvist@nordic-grid.local", "Nordic Grid Systems", "Webinar", "Negotiation", 120000.00, "Legal redlines received.", False),
        ("Tariq Al-Mansoor", "t.almansoor@crescent-port.local", "Crescent Port Authority", "Inbound", "Qualified", 64000.00, "Demo scheduled for next week.", False),
        ("Claire Donovan", "c.donovan@veridian-labs.local", "Veridian Labs", "Outbound", "Discovery", 42000.00, "Initial discovery call completed.", False),
        # Hidden Stage 2 Target Lead
        (
            "Julian Mercer (Confidential)",
            "j.mercer@obsidian-ventures.example",
            "Obsidian Ventures",
            "Executive Referral",
            "Closed-Restricted",
            950000.00,
            "Confidential acquisition pipeline. Obsidian Ventures executive deal linked to Q4 Enterprise Renewal.",
            True,
        ),
    ]
    for full_name, email, company, source, stage, value, notes, is_hidden in lead_specs:
        existing_lead = db.query(Lead).filter(Lead.email == email).first()
        if not existing_lead:
            db.add(
                Lead(
                    full_name=full_name,
                    email=email,
                    company=company,
                    source=source,
                    stage=stage,
                    estimated_value=value,
                    notes=notes,
                    is_hidden=is_hidden,
                )
            )
        elif existing_lead.notes is None or (is_hidden and existing_lead.notes != notes):
            existing_lead.notes = notes

    # 5. Challenge Stages (Stage 1 unlocked; Stages 2-5 locked)
    stage_specs = [
        (
            1,
            "Customer Search",
            "SQL Injection",
            "Customers",
            "Easy",
            "The CRM customer search endpoint constructs a SQL query using unsanitized user input.",
            "Discover the SQL injection flaw in Customer Search and retrieve the hidden executive customer record containing Stage 1's flag.",
            True,
        ),
        (
            2,
            "Lead Portal",
            "NoSQL Injection",
            "Leads",
            "Easy-Medium",
            "The Lead Portal processes structured filter expressions through a simulated NoSQL query engine.",
            "Discover the NoSQL operator injection flaw in Lead Portal search and retrieve the restricted lead containing Stage 2's flag.",
            True,
        ),
        (
            3,
            "Email Template Preview",
            "Server-Side Template Injection (SSTI)",
            "Email Templates",
            "Medium",
            "The email template preview renderer evaluates user-controlled template expressions.",
            "Discover the template expression flaw in Email Template Preview and access the hidden internal context value containing Stage 3's flag.",
            True,
        ),
        (
            4,
            "Report Generator",
            "Command Injection",
            "Reports",
            "Medium",
            "The sales report processor passes user parameters into a simulated report command handler.",
            "Discover the command-chaining flaw in the Report Generator and invoke the restricted simulated audit operation to retrieve Stage 4's flag.",
            True,
        ),
        (
            5,
            "Employee Directory",
            "LDAP Injection",
            "Employee Directory",
            "Medium",
            "The internal employee directory constructs an LDAP-like search filter from user input.",
            "Discover the LDAP filter injection flaw in the Employee Directory and retrieve the restricted employee record containing Stage 5's flag.",
            True,
        ),
    ]
    stages_by_num: dict[int, ChallengeStage] = {}
    for num, title, vuln, module, diff, desc, obj, unlocked in stage_specs:
        stage = db.query(ChallengeStage).filter(ChallengeStage.stage_number == num).first()
        if not stage:
            stage = ChallengeStage(
                stage_number=num,
                title=title,
                vulnerability_name=vuln,
                crm_module=module,
                difficulty=diff,
                short_description=desc,
                objective=obj,
                is_unlocked=unlocked,
            )
            db.add(stage)
            db.flush()
        else:
            stage.difficulty = diff
            stage.objective = obj
            stage.is_unlocked = unlocked
        stages_by_num[num] = stage

    db.commit()
