from datetime import date, timedelta
from app.extensions import db
from app.models import (
    ActualExpense,
    Approval,
    AuditLog,
    Event,
    EventRequirement,
    Notification,
    Organization,
    OrganizationMember,
    TaskAssignment,
    User,
    VolunteerApplication,
    VolunteerOpportunity,
)
from app.orchestration import TrioCoordinator


def seed_demo_data() -> bool:
    """Populate realistic demo organization, users, and three events if DB is empty."""
    if Organization.query.first() is not None:
        return False

    org = Organization(
        name="Nexus Enterprise Events",
        slug="nexus-enterprise-events",
        industry="Technology & Conferences",
        description="Enterprise event operations, executive summits, and institutional festivals.",
        default_currency="USD",
        timezone="America/New_York",
    )
    db.session.add(org)
    db.session.flush()

    demo_users = [
        ("admin@nexusevents.io", "Elena Vance", "VP of Event Operations", "org_admin"),
        ("manager@nexusevents.io", "Marcus Chen", "Senior Event Director", "event_manager"),
        ("alex@nexusevents.io", "Alex Rivera", "AV & Production Lead", "team_member"),
        ("priya@nexusevents.io", "Priya Sharma", "Hospitality Coordinator", "team_member"),
        ("stakeholder@nexusevents.io", "David Sterling", "Executive Sponsor", "viewer"),
    ]
    users_by_email: dict[str, User] = {}
    for email, full_name, title, role in demo_users:
        u = User(email=email, full_name=full_name, job_title=title, is_active=True)
        u.set_password("DemoPass123!")
        db.session.add(u)
        db.session.flush()
        db.session.add(
            OrganizationMember(
                organization_id=org.id,
                user_id=u.id,
                role=role,
                is_active=True,
            )
        )
        users_by_email[email] = u

    db.session.commit()

    admin = users_by_email["admin@nexusevents.io"]
    manager = users_by_email["manager@nexusevents.io"]
    alex = users_by_email["alex@nexusevents.io"]
    priya = users_by_email["priya@nexusevents.io"]

    today = date.today()
    events_spec = [
        {
            "name": "Global FinTech & AI Leadership Summit 2026",
            "category": "Executive Summit",
            "event_type": "Conference",
            "description": "Flagship annual corporate conference uniting 450 C-suite leaders, AI architects, and institutional investors.",
            "event_date": today + timedelta(days=28),
            "start_time": "08:30",
            "end_time": "18:00",
            "location": "Moscone West Convention Center, San Francisco",
            "expected_guests": 450,
            "total_budget": 85000.00,
            "currency": "USD",
            "budget_flexibility": "moderate",
            "priority_mode": "Premium Experience",
            "target_status": "approved",
            "reqs": {
                "venue_requirements": "Main plenary hall for 450 + 3 breakout rooms + sponsor lounge",
                "catering_requirements": "Artisan breakfast, plated/buffet networking lunch, vegan & gluten-free stations",
                "av_equipment": "Dual 4K LED walls, 6 wireless lapel mics, live recording & hybrid stream",
                "transportation": "Executive airport shuttles for keynote speakers",
                "accommodation": "25 VIP hotel rooms reserved nearby",
                "security": "Badge-verified entry, VIP greenroom security, EMT standby",
                "decorations": "Illuminated stage backdrop, digital totems, branded registration counter",
                "marketing_promotions": "LinkedIn executive outreach, event app, VIP email invitations",
            },
        },
        {
            "name": "InnovateX National College TechFest 2026",
            "category": "University Festival",
            "event_type": "College Fest",
            "description": "Multi-track collegiate technical festival featuring a 24-hour hackathon, robotics showcase, and keynote panels.",
            "event_date": today + timedelta(days=16),
            "start_time": "09:00",
            "end_time": "21:00",
            "location": "Apex University Main Auditorium & Innovation Quad",
            "expected_guests": 1200,
            "total_budget": 42000.00,
            "currency": "USD",
            "budget_flexibility": "strict",
            "priority_mode": "Cost Optimization",
            "target_status": "awaiting_approval",
            "reqs": {
                "venue_requirements": "Main auditorium (1200 cap) + hackathon arena + outdoor sponsor booths",
                "catering_requirements": "High-volume box lunches, energy coffee bar, midnight hackathon snacks",
                "av_equipment": "Stage PA, DJ/closing concert sound rig, high-density campus Wi-Fi",
                "transportation": "Campus shuttle loop from rail station",
                "security": "Student ID + QR pass checkpoints, 8 crowd marshals, medical tent",
                "marketing_promotions": "Campus ambassador campaign, Instagram reels, hackathon portal",
            },
        },
        {
            "name": "Enterprise Cloud Architecture Workshop",
            "category": "Technical Training",
            "event_type": "Workshop",
            "description": "Hands-on Kubernetes, security compliance, and FinOps engineering workshop for enterprise teams.",
            "event_date": today + timedelta(days=9),
            "start_time": "09:30",
            "end_time": "16:30",
            "location": "Nexus Innovation Hub, New York",
            "expected_guests": 85,
            "total_budget": 12500.00,
            "currency": "USD",
            "budget_flexibility": "moderate",
            "priority_mode": "Balanced",
            "target_status": "in_progress",
            "reqs": {
                "venue_requirements": "Classroom pods with power strips at every seat",
                "catering_requirements": "Continuous espresso bar, working lunch, afternoon snacks",
                "av_equipment": "Dual projectors, instructor mic, 1Gbps dedicated lab Wi-Fi",
                "security": "Lobby visitor badge desk",
            },
        },
    ]

    coordinator = TrioCoordinator()
    created_events = []

    for spec in events_spec:
        ev = Event(
            organization_id=org.id,
            created_by=manager.id,
            name=spec["name"],
            category=spec["category"],
            event_type=spec["event_type"],
            description=spec["description"],
            event_date=spec["event_date"],
            start_time=spec["start_time"],
            end_time=spec["end_time"],
            location=spec["location"],
            expected_guests=spec["expected_guests"],
            total_budget=spec["total_budget"],
            currency=spec["currency"],
            budget_flexibility=spec["budget_flexibility"],
            priority_mode=spec["priority_mode"],
            status="draft",
        )
        db.session.add(ev)
        db.session.flush()
        db.session.add(EventRequirement(event_id=ev.id, **spec["reqs"]))
        db.session.commit()

        coordinator.execute_for_event(ev, triggered_by=manager.id)
        created_events.append((ev, spec["target_status"]))

    # Enhance realistic live execution state on the 3 seeded events
    summit, _ = created_events[0]
    techfest, _ = created_events[1]
    workshop, _ = created_events[2]

    # Summit: Approved + partial task completions + actual expenses
    summit.status = "approved"
    db.session.add(
        Approval(
            event_id=summit.id,
            submitted_by=manager.id,
            reviewer_id=admin.id,
            action="approved",
            comment="Budget and Devil's Advocate risk mitigations look solid. Approved for vendor execution.",
            status_before="awaiting_approval",
            status_after="approved",
        )
    )
    for idx, task in enumerate(summit.tasks):
        if idx < 5:
            task.status = "completed"
        elif idx < 8:
            task.status = "in_progress"
        assignee = alex if idx % 2 == 0 else priya
        db.session.add(TaskAssignment(task_id=task.id, user_id=assignee.id, assigned_by=manager.id))

    summit_total = len(summit.tasks)
    summit_done = sum(1 for t in summit.tasks if t.status == "completed")
    summit.completion_percentage = round((summit_done / summit_total) * 100, 1) if summit_total else 0.0

    for idx, cat in enumerate(summit.budget_categories[:3]):
        db.session.add(
            ActualExpense(
                event_id=summit.id,
                category_id=cat.id,
                recorded_by=manager.id,
                title=f"{cat.name} Deposit Payment",
                amount=round(float(cat.allocated_amount) * 0.55, 2),
                incurred_date=today - timedelta(days=4 - idx),
                vendor_name="Confirmed Primary Partner",
                notes="55% milestone deposit paid",
            )
        )

    # TechFest: Awaiting Approval
    techfest.status = "awaiting_approval"
    db.session.add(
        Approval(
            event_id=techfest.id,
            submitted_by=manager.id,
            action="submitted",
            comment="Submitted TechFest plan for executive sign-off ahead of sponsorship outreach.",
            status_before="draft",
            status_after="awaiting_approval",
        )
    )
    db.session.add(
        Notification(
            organization_id=org.id,
            user_id=admin.id,
            event_id=techfest.id,
            type="approval_pending",
            severity="info",
            title=f"Approval Required: {techfest.name}",
            message="Marcus Chen submitted the AI-verified TechFest plan for your review.",
            link=f"/events/{techfest.id}",
        )
    )

    # Workshop: In Progress with assigned tasks & actual expenses
    workshop.status = "in_progress"
    for idx, task in enumerate(workshop.tasks):
        if idx < 6:
            task.status = "completed"
        elif idx < 9:
            task.status = "in_progress"
        assignee = alex if idx % 2 == 0 else priya
        db.session.add(TaskAssignment(task_id=task.id, user_id=assignee.id, assigned_by=manager.id))

    ws_total = len(workshop.tasks)
    ws_done = sum(1 for t in workshop.tasks if t.status == "completed")
    workshop.completion_percentage = round((ws_done / ws_total) * 100, 1) if ws_total else 0.0

    for cat in workshop.budget_categories[:2]:
        db.session.add(
            ActualExpense(
                event_id=workshop.id,
                category_id=cat.id,
                recorded_by=alex.id,
                title=f"{cat.name} Invoice #104",
                amount=round(float(cat.allocated_amount) * 0.7, 2),
                incurred_date=today - timedelta(days=2),
                vendor_name="Metro Venue & Catering Co.",
            )
        )

    # Seed Paid Volunteer Shifts across the 3 events
    vol_shifts = [
        VolunteerOpportunity(
            event_id=summit.id,
            organization_id=org.id,
            created_by=manager.id,
            title="VIP Check-In & Badge Desk Lead",
            role_category="Hospitality",
            description="Manage executive badge printing, QR scanning, and VIP lounge check-ins.",
            skills_required="Communication, QR check-in tools, calm under pressure",
            shift_date=summit.event_date,
            start_time="07:30",
            end_time="16:30",
            shift_hours=9.0,
            slots_total=4,
            stipend_amount=160.00,
            currency="USD",
            is_public=True,
            status="open",
        ),
        VolunteerOpportunity(
            event_id=techfest.id,
            organization_id=org.id,
            created_by=manager.id,
            title="Hackathon Floor & Mentor Support Crew",
            role_category="Operations",
            description="Coordinate team check-in, power distribution, and mentor queue scheduling.",
            skills_required="Tech-savvy, crowd coordination, energetic",
            shift_date=techfest.event_date,
            start_time="08:30",
            end_time="18:30",
            shift_hours=10.0,
            slots_total=6,
            stipend_amount=110.00,
            currency="USD",
            is_public=True,
            status="open",
        ),
        VolunteerOpportunity(
            event_id=workshop.id,
            organization_id=org.id,
            created_by=manager.id,
            title="Lab Wi-Fi & AV Stage Assistant",
            role_category="Audio-Visual",
            description="Assist attendees with lab access and manage wireless mic handoffs.",
            skills_required="Basic networking, AV troubleshooting",
            shift_date=workshop.event_date,
            start_time="09:00",
            end_time="17:00",
            shift_hours=8.0,
            slots_total=2,
            stipend_amount=140.00,
            currency="USD",
            is_public=True,
            status="open",
        ),
    ]
    for vs in vol_shifts:
        db.session.add(vs)
    db.session.flush()

    db.session.add(
        VolunteerApplication(
            opportunity_id=vol_shifts[0].id,
            event_id=summit.id,
            user_id=priya.id,
            reviewed_by=manager.id,
            applicant_pitch="Managed 500-person registration desks at two prior fintech summits.",
            skills="Badge printing, VIP guest hospitality",
            status="accepted",
            payout_status="pending_payout",
            payout_amount=160.00,
        )
    )

    db.session.add(
        AuditLog(
            organization_id=org.id,
            user_id=admin.id,
            action="demo_environment_seeded",
            entity_type="organization",
            entity_id=org.id,
            details={"events_seeded": 3, "users_seeded": 5, "volunteer_shifts_seeded": 3},
        )
    )
    db.session.commit()
    return True
