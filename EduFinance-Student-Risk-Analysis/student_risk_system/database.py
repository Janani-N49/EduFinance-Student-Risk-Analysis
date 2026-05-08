from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='Authority') # Admin or Authority
    district = db.Column(db.String(50), nullable=False, default='All') # RBAC Scope

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Student(db.Model):
    student_id = db.Column(db.Integer, primary_key=True)
    student_name = db.Column(db.String(100), nullable=False)
    school = db.Column(db.String(150), nullable=True)
    district = db.Column(db.String(50), nullable=True)
    parent_mobile = db.Column(db.String(20), nullable=False)
    parent_income = db.Column(db.Float, nullable=False)
    income_risk_score = db.Column(db.Float, nullable=False)
    family_environment_risk_score = db.Column(db.Float, nullable=False)
    academic_risk_score = db.Column(db.Float, nullable=False)
    total_risk_score = db.Column(db.Float, nullable=False)
    problem_type = db.Column(db.String(50), nullable=False)
    risk_level = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='Unassigned')
    last_action_date = db.Column(db.DateTime, nullable=True)
    authority_assigned = db.Column(db.String(50), nullable=True)
    response_status = db.Column(db.String(50), nullable=True) # e.g. "No Response", "Spoke with Parent"
    sms_sent = db.Column(db.Boolean, default=False, nullable=False)
    scholarship_applied = db.Column(db.String(20), nullable=True, default='No')
    loan_applied = db.Column(db.String(20), nullable=True, default='No')
    
class Recommendation(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    type = db.Column(db.String(50), nullable=False) # 'Scholarship', 'Loan', 'NGO'
    income_limit = db.Column(db.Float, nullable=True)
    link = db.Column(db.String(255), nullable=True)
