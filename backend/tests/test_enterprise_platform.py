from datetime import date, timedelta
from app.models import AIAgentRun, Approval, AuditLog, Event, Notification, Organization, User
from app.orchestration import TrioCoordinator
from app.services.seed_service import seed_demo_data


def _register(client, email, full_name="Admin User", org_name="Alpha Corp"):
    return client.post(
        "/api/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "Password123!",
            "job_title": "Director",
            "organization_name": org_name,
            "industry": "Technology",
        },
    )


def _auth_header(token, org_id=None):
    headers = {"Authorization": f"Bearer {token}"}
    if org_id is not None:
        headers["X-Organization-Id"] = str(org_id)
    return headers


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_registration_login_and_profile(client):
    reg = _register(client, "alice@alphacorp.io", "Alice Admin", "Alpha Corp")
    assert reg.status_code == 201
    reg_data = reg.get_json()
    assert reg_data["role"] == "org_admin"
    assert reg_data["organization"]["name"] == "Alpha Corp"
    token = reg_data["access_token"]

    # Bad login fails
    bad = client.post("/api/auth/login", json={"email": "alice@alphacorp.io", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login succeeds
    login = client.post(
        "/api/auth/login", json={"email": "alice@alphacorp.io", "password": "Password123!"}
    )
    assert login.status_code == 200
    assert login.get_json()["user"]["email"] == "alice@alphacorp.io"

    # Profile read & update
    me = client.get("/api/auth/me", headers=_auth_header(token))
    assert me.status_code == 200
    upd = client.put(
        "/api/auth/me",
        headers=_auth_header(token),
        json={"full_name": "Alice Updated", "phone": "+1-555-0100"},
    )
    assert upd.status_code == 200
    assert upd.get_json()["user"]["full_name"] == "Alice Updated"


def test_event_creation_ai_plan_and_agent_review_loop(client, app):
    reg = _register(client, "mgr@eventco.io", "Morgan Manager", "EventCo")
    token = reg.get_json()["access_token"]
    headers = _auth_header(token)

    ev_res = client.post(
        "/api/events",
        headers=headers,
        json={
            "name": "Enterprise AI Forum 2026",
            "category": "Conference",
            "event_type": "Conference",
            "description": "Executive leadership summit",
            "event_date": (date.today() + timedelta(days=30)).isoformat(),
            "start_time": "09:00",
            "end_time": "17:00",
            "location": "San Francisco Civic Hub",
            "expected_guests": 300,
            "total_budget": 50000,
            "currency": "USD",
            "budget_flexibility": "moderate",
            "priority_mode": "Balanced",
            "requirements": {
                "venue_requirements": "Plenary hall + 2 breakouts",
                "catering_requirements": "Breakfast and lunch",
                "av_equipment": "LED wall and wireless mics",
            },
        },
    )
    assert ev_res.status_code == 201
    event_id = ev_res.get_json()["event"]["id"]

    # Generate AI Plan
    gen_res = client.post(f"/api/events/{event_id}/generate-plan", headers=headers, json={})
    assert gen_res.status_code == 200
    run = gen_res.get_json()["run"]
    assert run["status"] in ("completed", "completed_with_warnings")
    assert run["iterations_used"] >= 1
    agent_names = {r["agent_name"] for r in run["reviews"]}
    assert agent_names == {"mastermind", "workhorse", "devils_advocate"}

    # Verify full plan persisted in PostgreSQL
    plan_res = client.get(f"/api/events/{event_id}/plan", headers=headers)
    assert plan_res.status_code == 200
    plan = plan_res.get_json()
    assert len(plan["schedules"]) >= 5
    assert len(plan["tasks"]) >= 8
    assert len(plan["budget"]["categories"]) >= 5
    assert len(plan["budget"]["items"]) >= 5
    assert len(plan["vendors"]) >= 3
    assert len(plan["resources"]) >= 3


def test_agent_correction_loop_triggers_revision(app):
    """Verify Devil's Advocate rejects flawed initial output and triggers Mastermind/Workhorse correction."""
    with app.app_context():
        org = Organization(name="Correction Org", slug="correction-org")
        from app.extensions import db

        db.session.add(org)
        db.session.flush()
        ev = Event(
            organization_id=org.id,
            name="High-Volume Tech Expo",
            category="Expo",
            event_type="Conference",
            event_date=date.today() + timedelta(days=20),
            start_time="09:00",
            end_time="17:00",
            location="Convention Hall",
            expected_guests=300,
            total_budget=30000,
            currency="USD",
        )
        db.session.add(ev)
        db.session.commit()

        coordinator = TrioCoordinator()
        # Inject an initial Mastermind output missing safety & containing overlapping schedule,
        # and an over-budget Workhorse output so Devil's Advocate requests revision on Iteration 1.
        orig_mm_gen = coordinator.mastermind.generate
        orig_wh_gen = coordinator.workhorse.generate

        def flawed_mm(_ctx):
            plan, mode, ms = orig_mm_gen(_ctx)
            # Remove safety tasks & create a schedule overlap
            plan["tasks"] = [t for t in plan["tasks"] if "security" not in t["title"].lower() and "safety" not in t["title"].lower()]
            if len(plan["schedule"]) >= 2:
                plan["schedule"][1]["start_time"] = plan["schedule"][0]["start_time"]
            return plan, mode, ms

        def flawed_wh(_ctx, mm):
            plan, mode, ms = orig_wh_gen(_ctx, mm)
            # Force a budget overrun on iteration 1
            plan["budget_items"][0]["estimated_cost"] = 50000.0
            return plan, mode, ms

        coordinator.mastermind.generate = flawed_mm
        coordinator.workhorse.generate = flawed_wh

        run = coordinator.execute_for_event(ev, max_iterations=3)
        assert run.iterations_used == 2
        assert run.final_verdict == "approved"
        decisions = [
            (r.iteration_number, r.agent_name, r.decision)
            for r in run.reviews
        ]
        assert (1, "devils_advocate", "revision_requested") in decisions
        assert (2, "mastermind", "revised") in decisions
        assert (2, "workhorse", "revised") in decisions
        assert (2, "devils_advocate", "approved") in decisions


def test_budget_calculations_and_overrun_alerts(client):
    reg = _register(client, "fin@budgetorg.io", "Fin Admin", "BudgetOrg")
    token = reg.get_json()["access_token"]
    headers = _auth_header(token)

    ev_res = client.post(
        "/api/events",
        headers=headers,
        json={
            "name": "Executive Briefing",
            "event_type": "Corporate",
            "event_date": (date.today() + timedelta(days=10)).isoformat(),
            "location": "HQ Boardroom",
            "expected_guests": 40,
            "total_budget": 10000,
            "currency": "USD",
        },
    )
    event_id = ev_res.get_json()["event"]["id"]
    client.post(f"/api/events/{event_id}/generate-plan", headers=headers, json={})

    budget_res = client.get(f"/api/events/{event_id}/budget", headers=headers)
    cat_id = budget_res.get_json()["budget"]["categories"][0]["id"]

    # Record $9,000 expense -> 90% utilization (warning)
    exp1 = client.post(
        f"/api/events/{event_id}/budget",
        headers=headers,
        json={
            "kind": "expense",
            "name": "Venue & Catering Deposit",
            "category_id": cat_id,
            "amount": 9000,
            "vendor_name": "Grand Hotel",
        },
    )
    assert exp1.status_code == 201
    b1 = exp1.get_json()["budget"]
    assert b1["actual_spent"] == 9000.0
    assert b1["remaining_budget"] == 1000.0
    assert b1["utilization_pct"] == 90.0
    assert b1["is_over_budget"] is False

    # Record $2,000 more -> $11,000 spent -> over budget
    exp2 = client.post(
        f"/api/events/{event_id}/budget",
        headers=headers,
        json={
            "kind": "expense",
            "name": "AV Overtime",
            "category_id": cat_id,
            "amount": 2000,
        },
    )
    assert exp2.status_code == 201
    b2 = exp2.get_json()["budget"]
    assert b2["actual_spent"] == 11000.0
    assert b2["remaining_budget"] == -1000.0
    assert b2["is_over_budget"] is True

    notifs = client.get("/api/notifications", headers=headers).get_json()["notifications"]
    assert any(n["type"] in ("budget_warning", "budget_overrun") for n in notifs)


def test_task_management_approval_workflow_and_exports(client):
    reg = _register(client, "admin@flow.io", "Org Admin", "FlowOrg")
    admin_token = reg.get_json()["access_token"]
    org_id = reg.get_json()["organization"]["id"]
    admin_headers = _auth_header(admin_token, org_id)

    # Invite an Event Manager, Team Member, and Viewer
    for email, name, role in [
        ("mgr@flow.io", "Mgr One", "event_manager"),
        ("member@flow.io", "Member One", "team_member"),
        ("viewer@flow.io", "Viewer One", "viewer"),
    ]:
        res = client.post(
            f"/api/organizations/{org_id}/members",
            headers=admin_headers,
            json={"email": email, "full_name": name, "role": role, "password": "Password123!"},
        )
        assert res.status_code == 201

    mgr_token = client.post(
        "/api/auth/login", json={"email": "mgr@flow.io", "password": "Password123!"}
    ).get_json()["access_token"]
    member_token = client.post(
        "/api/auth/login", json={"email": "member@flow.io", "password": "Password123!"}
    ).get_json()["access_token"]
    viewer_token = client.post(
        "/api/auth/login", json={"email": "viewer@flow.io", "password": "Password123!"}
    ).get_json()["access_token"]

    mgr_headers = _auth_header(mgr_token, org_id)
    member_headers = _auth_header(member_token, org_id)
    viewer_headers = _auth_header(viewer_token, org_id)

    # Manager creates event & runs AI
    ev = client.post(
        "/api/events",
        headers=mgr_headers,
        json={
            "name": "Product Launch Live",
            "event_type": "Product Launch",
            "event_date": (date.today() + timedelta(days=14)).isoformat(),
            "location": "New York Studio",
            "expected_guests": 150,
            "total_budget": 30000,
        },
    ).get_json()["event"]
    event_id = ev["id"]

    # Viewer cannot create events or edit tasks
    v_create = client.post(
        "/api/events",
        headers=viewer_headers,
        json={
            "name": "Blocked",
            "event_date": date.today().isoformat(),
            "location": "Nowhere",
            "expected_guests": 10,
            "total_budget": 100,
        },
    )
    assert v_create.status_code == 403

    # Manager creates a task assigned to Member One
    members = client.get(f"/api/organizations/{org_id}/members", headers=mgr_headers).get_json()["members"]
    member_user_id = next(m["user_id"] for m in members if m["role"] == "team_member")

    t_res = client.post(
        f"/api/events/{event_id}/tasks",
        headers=mgr_headers,
        json={"title": "Stage lighting cue sheet", "priority": "high", "assignee_ids": [member_user_id]},
    )
    assert t_res.status_code == 201
    task_id = t_res.get_json()["task"]["id"]

    # Team member sees assigned task and marks completed
    my_tasks = client.get("/api/tasks/my", headers=member_headers).get_json()["tasks"]
    assert len(my_tasks) == 1
    upd_t = client.put(
        f"/api/tasks/{task_id}", headers=member_headers, json={"status": "completed"}
    )
    assert upd_t.status_code == 200
    assert upd_t.get_json()["event_completion_pct"] == 100.0

    # Approval workflow: Manager submits -> Admin requests revision -> Manager resubmits -> Admin approves
    sub1 = client.post(f"/api/events/{event_id}/submit", headers=mgr_headers, json={"comment": "Ready"})
    assert sub1.status_code == 200
    assert sub1.get_json()["event"]["status"] == "awaiting_approval"

    # Manager cannot approve own event
    mgr_app = client.post(f"/api/events/{event_id}/approve", headers=mgr_headers, json={})
    assert mgr_app.status_code == 403

    rev = client.post(
        f"/api/events/{event_id}/request-revision",
        headers=admin_headers,
        json={"comment": "Add backup mic check"},
    )
    assert rev.status_code == 200
    assert rev.get_json()["event"]["status"] == "draft"

    client.post(f"/api/events/{event_id}/submit", headers=mgr_headers, json={})
    app_res = client.post(
        f"/api/events/{event_id}/approve", headers=admin_headers, json={"comment": "Approved"}
    )
    assert app_res.status_code == 200
    assert app_res.get_json()["event"]["status"] == "approved"

    # Viewer can now read approved event & export reports
    assert client.get(f"/api/events/{event_id}/plan", headers=viewer_headers).status_code == 200
    assert client.get(f"/api/events/{event_id}/report", headers=viewer_headers).status_code == 200

    pdf_res = client.get(f"/api/events/{event_id}/export?format=pdf", headers=viewer_headers)
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")

    csv_res = client.get(f"/api/events/{event_id}/export?format=budget_csv", headers=viewer_headers)
    assert csv_res.status_code == 200
    assert b"Category,Item Name" in csv_res.data

    # Dashboard reflects DB state
    dash = client.get("/api/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    assert dash.get_json()["kpis"]["total_events"] == 1


def test_organization_isolation(client):
    org_a = _register(client, "admin@orga.io", "Admin A", "Org A").get_json()
    org_b = _register(client, "admin@orgb.io", "Admin B", "Org B").get_json()

    headers_a = _auth_header(org_a["access_token"], org_a["organization"]["id"])
    headers_b = _auth_header(org_b["access_token"], org_b["organization"]["id"])

    ev_a = client.post(
        "/api/events",
        headers=headers_a,
        json={
            "name": "Confidential Org A Summit",
            "event_date": date.today().isoformat(),
            "location": "Boston",
            "expected_guests": 50,
            "total_budget": 10000,
        },
    ).get_json()["event"]

    # Org B cannot access Org A event or pass X-Organization-Id for Org A
    assert client.get(f"/api/events/{ev_a['id']}", headers=headers_b).status_code == 404
    assert (
        client.get(
            "/api/events",
            headers=_auth_header(org_b["access_token"], org_a["organization"]["id"]),
        ).status_code
        == 403
    )


def test_demo_seed_populates_three_events(app):
    with app.app_context():
        seeded = seed_demo_data()
        assert seeded is True
        events = Event.query.all()
        assert len(events) == 3
        types = {e.event_type for e in events}
        assert types == {"Conference", "College Fest", "Workshop"}
        assert AIAgentRun.query.count() == 3


def test_paid_volunteer_marketplace_and_payout_budget_sync(client):
    # Org Admin creates an event & generates AI plan
    org_res = _register(client, "host@summit.io", "Host Admin", "Summit Host Org").get_json()
    host_headers = _auth_header(org_res["access_token"], org_res["organization"]["id"])

    ev_id = client.post(
        "/api/events",
        headers=host_headers,
        json={
            "name": "DevCon Live 2026",
            "event_type": "Conference",
            "event_date": (date.today() + timedelta(days=12)).isoformat(),
            "location": "Tech Arena",
            "expected_guests": 250,
            "total_budget": 20000,
        },
    ).get_json()["event"]["id"]

    client.post(f"/api/events/{ev_id}/generate-plan", headers=host_headers, json={})

    # Import paid volunteer shifts directly from Workhorse AI staffing plan
    ai_shifts = client.post(f"/api/events/{ev_id}/volunteers/from-ai", headers=host_headers)
    assert ai_shifts.status_code == 201
    opps = ai_shifts.get_json()["opportunities"]
    assert len(opps) >= 3
    target_opp = opps[0]

    # Independent volunteer registers and browses open marketplace across organizations
    vol_res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Sam Volunteer",
            "email": "sam@crew.io",
            "password": "Password123!",
            "account_type": "volunteer",
        },
    )
    assert vol_res.status_code == 201
    assert vol_res.get_json()["role"] == "volunteer"
    vol_headers = _auth_header(vol_res.get_json()["access_token"])

    mkt = client.get("/api/volunteers/marketplace", headers=vol_headers)
    assert mkt.status_code == 200
    assert any(o["id"] == target_opp["id"] for o in mkt.get_json()["opportunities"])

    # Volunteer applies
    apply_res = client.post(
        f"/api/volunteers/opportunities/{target_opp['id']}/apply",
        headers=vol_headers,
        json={"applicant_pitch": "Experienced stage coordinator", "skills": "AV, Logistics"},
    )
    assert apply_res.status_code == 201
    app_id = apply_res.get_json()["application"]["id"]

    # Host accepts application
    rev_res = client.put(
        f"/api/volunteers/applications/{app_id}/review",
        headers=host_headers,
        json={"action": "accept"},
    )
    assert rev_res.status_code == 200
    assert rev_res.get_json()["application"]["status"] == "accepted"

    # Host marks shift completed & pays stipend -> automatically logs ActualExpense in event budget
    pay_res = client.post(f"/api/volunteers/applications/{app_id}/payout", headers=host_headers)
    assert pay_res.status_code == 200
    assert pay_res.get_json()["application"]["payout_status"] == "paid"
    stipend = pay_res.get_json()["application"]["payout_amount"]
    assert pay_res.get_json()["expense"]["amount"] == stipend

    # Event budget reflects the volunteer stipend spend
    budget_res = client.get(f"/api/events/{ev_id}/budget", headers=host_headers).get_json()["budget"]
    assert budget_res["actual_spent"] == stipend

    # Volunteer's earnings wallet reflects total_earned
    wallet_res = client.get("/api/volunteers/my-applications", headers=vol_headers).get_json()
    assert wallet_res["wallet"]["total_earned"] == stipend
    assert wallet_res["wallet"]["completed_shifts"] == 1
