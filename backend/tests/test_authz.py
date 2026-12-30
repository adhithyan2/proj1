"""Admin/report/student authorization baseline (Backend Increment 1)."""
from conftest import auth_header


# --- Admin blueprint: all endpoints require a platform-admin JWT -------

def test_admin_endpoint_rejects_unauthenticated(client):
    assert client.get('/api/admin/students').status_code == 401
    assert client.get('/api/admin/dashboard').status_code == 401
    assert client.delete('/api/admin/students/1').status_code == 401


def test_admin_endpoint_rejects_invalid_token(client):
    resp = client.get('/api/admin/students',
                      headers=auth_header('not-a-real-token'))
    assert resp.status_code == 401


def test_admin_endpoint_rejects_student_token(client, seeded):
    resp = client.get('/api/admin/students',
                      headers=auth_header(seeded['alice_token']))
    assert resp.status_code == 403


def test_admin_endpoint_rejects_college_scoped_role(client, seeded):
    # faculty/college_admin are not platform admins.
    resp = client.get('/api/admin/students',
                      headers=auth_header(seeded['faculty_token']))
    assert resp.status_code == 403


def test_admin_endpoint_allows_admin_token(client, seeded):
    resp = client.get('/api/admin/students',
                      headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 200
    emails = {s['email'] for s in resp.get_json()}
    assert 'alice@example.test' in emails


# --- Report PDF: owner or admin only -----------------------------------

def test_report_rejects_unauthenticated(client, seeded):
    resp = client.get(f"/api/report/{seeded['alice_id']}")
    assert resp.status_code == 401


def test_report_rejects_other_student(client, seeded):
    resp = client.get(f"/api/report/{seeded['alice_id']}",
                      headers=auth_header(seeded['bob_token']))
    assert resp.status_code == 403


def test_report_allows_owner(client, seeded):
    resp = client.get(f"/api/report/{seeded['alice_id']}",
                      headers=auth_header(seeded['alice_token']))
    assert resp.status_code == 200
    assert resp.mimetype == 'application/pdf'
    assert resp.data.startswith(b'%PDF')


def test_report_allows_admin_for_any_student(client, seeded):
    resp = client.get(f"/api/report/{seeded['bob_id']}",
                      headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 200
    assert resp.mimetype == 'application/pdf'


def test_report_unknown_student_is_404_for_admin(client, seeded):
    resp = client.get('/api/report/999999',
                      headers=auth_header(seeded['admin_token']))
    assert resp.status_code == 404


# --- Student routes with <student_id> in the path -----------------------

def test_student_dashboard_rejects_unauthenticated(client, seeded):
    resp = client.get(f"/api/student/dashboard/{seeded['alice_id']}")
    assert resp.status_code == 401


def test_student_dashboard_rejects_other_student(client, seeded):
    resp = client.get(f"/api/student/dashboard/{seeded['alice_id']}",
                      headers=auth_header(seeded['bob_token']))
    assert resp.status_code == 403


def test_student_dashboard_allows_owner(client, seeded):
    resp = client.get(f"/api/student/dashboard/{seeded['alice_id']}",
                      headers=auth_header(seeded['alice_token']))
    assert resp.status_code == 200
