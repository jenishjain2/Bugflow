import unittest
import json
from app import create_app
from app.config import Config
from app.models import db, User, Role
from app.utils.jwt_auth import generate_jwt, decode_jwt

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = False

class AuthTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def test_01_user_model_password_hashing(self):
        """Day 2 Task 1: Verify user model and bcrypt password hashing"""
        u = User(name="Test User", email="test@test.com", role=Role.DEVELOPER)
        u.set_password("secret123")
        self.assertNotEqual(u.password_hash, "secret123")
        self.assertTrue(u.check_password("secret123"))
        self.assertFalse(u.check_password("wrongpassword"))

    def test_02_all_four_roles_login(self):
        """Day 5 Task 1: Test Login for Admin, PM, Developer, and Tester"""
        roles_to_test = [
            ("admin@bugflow.com", "admin123", Role.ADMIN),
            ("arun@bugflow.com", "pm123", Role.PROJECT_MANAGER),
            ("ravi@bugflow.com", "dev123", Role.DEVELOPER),
            ("priya@bugflow.com", "tester123", Role.TESTER),
        ]
        for email, password, expected_role in roles_to_test:
            # Logout previous user first to test each role fresh
            self.client.get("/logout", follow_redirects=True)
            res = self.client.post("/login", data={
                "email": email,
                "password": password
            }, follow_redirects=True)
            self.assertEqual(res.status_code, 200)
            self.assertIn(expected_role.encode(), res.data)

    def test_03_invalid_password_rejection(self):
        """Day 5 Task 1: Check incorrect password handling"""
        res = self.client.post("/login", data={
            "email": "admin@bugflow.com",
            "password": "incorrect_password"
        }, follow_redirects=True)
        self.assertIn(b"Invalid email address or password", res.data)

    def test_04_jwt_generation_and_decoding(self):
        """Day 2 Task 4: Test standard JWT generation, Bearer format and signature verification"""
        user = User.query.filter_by(email="admin@bugflow.com").first()
        token = generate_jwt(user, secret=self.app.config["JWT_SECRET_KEY"])
        self.assertIsInstance(token, str)
        self.assertEqual(len(token.split(".")), 3)

        payload = decode_jwt(token, secret=self.app.config["JWT_SECRET_KEY"])
        self.assertEqual(payload["email"], "admin@bugflow.com")
        self.assertEqual(payload["role"], Role.ADMIN)

    def test_05_api_login_and_jwt_bearer_auth(self):
        """Day 2 Task 3 & 4: Test Login API returning JWT token and protected /api/auth/me"""
        # 1. API Login
        login_res = self.client.post("/api/auth/login", json={
            "email": "ravi@bugflow.com",
            "password": "dev123"
        })
        self.assertEqual(login_res.status_code, 200)
        data = login_res.get_json()
        self.assertIn("token", data)
        token = data["token"]

        # 2. Access protected endpoint with Bearer token
        me_res = self.client.get("/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        self.assertEqual(me_res.status_code, 200)
        user_info = me_res.get_json()["user"]
        self.assertEqual(user_info["email"], "ravi@bugflow.com")
        self.assertEqual(user_info["role"], Role.DEVELOPER)

    def test_06_role_based_access_control(self):
        """Day 2 Task 6 & Day 5 Task 3: Test role-based authorization restrictions"""
        # Developer logs in
        self.client.post("/login", data={"email": "ravi@bugflow.com", "password": "dev123"}, follow_redirects=True)

        # Developer attempts to access Admin-only Users list (/users)
        admin_res = self.client.get("/users", follow_redirects=True)
        # Should be redirected away with access denied message
        self.assertIn(b"Access Denied", admin_res.data)

if __name__ == "__main__":
    unittest.main()
