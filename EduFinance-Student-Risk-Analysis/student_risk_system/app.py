from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import pandas as pd
import random
from datetime import datetime
import os

from database import db, User, Student, Recommendation
from utils import send_alert_sms

app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey123'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

def setup_mock_data():
    with app.app_context():
        db.drop_all()  # Fresh DB for demo with new columns
        db.create_all()
        
        # Core system credentials
        admin = User(username='admin', role='Admin', district='All')
        admin.set_password('admin')
        db.session.add(admin)
        
        cm = User(username='cm_admin', role='Admin', district='All')
        cm.set_password('cm123')
        db.session.add(cm)
        
        # 5 Sample Districts Collector Logins
        districts = ['Chennai', 'Coimbatore', 'Madurai', 'Salem', 'Trichy']
        for d in districts:
            collector = User(username=f'{d.lower()}_admin', role='Authority', district=d)
            collector.set_password(d.lower())
            db.session.add(collector)
        
        recs = [
            Recommendation(name='Agaram Foundation', type='NGO', income_limit=200000, link='http://agaram.in'),
            Recommendation(name='MBC Scholarship', type='Scholarship', income_limit=250000, link='http://scholarships.gov.in'),
            Recommendation(name='7.5% Government Quota', type='Scholarship', income_limit=None, link='http://tndte.gov.in'),
            Recommendation(name='SBI Education Loan', type='Loan', income_limit=None, link='https://sbi.co.in/web/student-platform')
        ]
        db.session.add_all(recs)
        
        first_names = ["Aarav", "Diya", "Vijay", "Sneha", "Karthik", "Priya", "Rohan", "Meera", "Arjun", "Nisha", "Aditya", "Kavya", "Rahul", "Ananya", "Vikram", "Pooja", "Siddharth", "Neha", "Varun", "Riya", "Karan", "Shruti", "Rishabh", "Tanvi", "Nikhil", "Aisha", "Pranav", "Ishita", "Yash", "Ritu"]
        last_names = ["Sharma", "Patel", "Kumar", "Iyer", "Reddy", "Singh", "Gupta", "Desai", "Menon", "Rao", "Verma", "Joshi", "Nair", "Pillai", "Das", "Bose", "Kapoor", "Chawla", "Malhotra", "Kaur"]
        school_base_names = ["Government Higher Secondary", "St. Xavier's Matriculation", "National Public School", "Modern Academy", "Crescent High School"]
        
        if os.path.exists('student_data.csv'):
            df = pd.read_csv('student_data.csv')
            for idx, row in df.iterrows():
                if idx >= 100: break
                income_risk = float(row.get('income_risk_score', random.choice([1, 2, 3])))
                fam_risk = float(row.get('family_environment_risk_score', random.choice([0, 1, 2])))
                acad_risk = float(row.get('academic_risk_score', random.choice([1, 2, 3])))
                tot_risk = float(row.get('total_risk_score', income_risk + fam_risk + acad_risk))
                risk_lvl = row.get('risk_category', 'Low Risk')
                if isinstance(risk_lvl, str): risk_lvl = risk_lvl.replace(' Risk', '')
                else: risk_lvl = 'Low'
                
                demo_status = 'Resolved (Rectified)' if random.random() > 0.7 else 'Pending Attention'
                
                rand_first = random.choice(first_names)
                rand_last = random.choice(last_names)
                
                s_district = random.choice(districts)
                s_school = f"{random.choice(school_base_names)}, {s_district}"
                    
                student = Student(
                    student_name=f"{rand_first} {rand_last}",
                    school=s_school,
                    district=s_district,
                    parent_mobile="+1234567890",
                    parent_income=float(row.get('parent_income', random.randint(50000, 300000))),
                    income_risk_score=income_risk,
                    family_environment_risk_score=fam_risk,
                    academic_risk_score=acad_risk,
                    total_risk_score=tot_risk,
                    problem_type=random.choice(['Financial', 'Academic', 'Family']),
                    risk_level=risk_lvl,
                    status=demo_status,
                    response_status='No Response' if random.random() > 0.8 else None,
                    sms_sent=True if random.random() > 0.6 else False,
                    last_action_date=datetime.now()
                )
                db.session.add(student)
        db.session.commit()

def apply_rbac_scope(query_obj):
    """Applies District Collector scoping globally"""
    if current_user.district != 'All':
        return query_obj.filter(Student.district == current_user.district)
    return query_obj

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('dashboard'))
        flash('Invalid username or password', 'error')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    students = apply_rbac_scope(Student.query).all()
    return render_template('dashboard.html', students=students)

@app.route('/export_csv')
@login_required
def export_csv():
    import io
    import csv
    from flask import Response
    
    students = apply_rbac_scope(Student.query).all()
    
    si = io.StringIO()
    cw = csv.writer(si)
    
    cw.writerow(['Student ID', 'Name', 'School', 'District', 'Parent Mobile', 'Total Risk Score', 'Risk Level', 'Problem Type', 'Status', 'SMS Sent'])
    for s in students:
        cw.writerow([s.student_id, s.student_name, s.school, s.district, s.parent_mobile, s.total_risk_score, s.risk_level, s.problem_type, s.status, 'Yes' if s.sms_sent else 'No'])
    
    output = si.getvalue()
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment;filename=student_risk_report_{current_user.district.lower()}.csv"}
    )

@app.route('/recommendations')
@login_required
def recommendations():
    recs = Recommendation.query.all()
    return render_template('recommendations.html', recommendations=recs)

@app.route('/authority_panel')
@login_required
def authority_panel():
    base_query = apply_rbac_scope(Student.query)
    students = base_query.filter((Student.response_status == 'No Response') | (Student.status == 'Pending Attention')).all()
    return render_template('authority_panel.html', students=students)

@app.route('/resolve_escalation/<int:student_id>', methods=['POST'])
@login_required
def resolve_escalation(student_id):
    student = Student.query.get_or_404(student_id)
    # Auth Guard for District Mapping
    if current_user.district != 'All' and student.district != current_user.district:
        flash('Unauthorized action outside of your district.', 'error')
        return redirect(url_for('authority_panel'))
    
    student.status = 'Resolved (Rectified)'
    student.response_status = 'Resolved by Authority'
    student.last_action_date = datetime.now()
    db.session.commit()
    flash(f'Escalation resolved for {student.student_name}', 'success')
    return redirect(url_for('authority_panel'))

@app.route('/analytics')
@login_required
def analytics():
    students = apply_rbac_scope(Student.query).all()
    
    # Raw python aggregation since scoped queries return python lists
    risk_data = {"High": 0, "Medium": 0, "Low": 0}
    problem_data = {"Financial": 0, "Academic": 0, "Family": 0, "Health": 0}
    status_data = {"Resolved (Rectified)": 0, "Pending Attention": 0}
    sms_data = {"Alert SMS Sent": 0, "Pending Notification": 0}
    
    for s in students:
        risk_data[s.risk_level] = risk_data.get(s.risk_level, 0) + 1
        problem_data[s.problem_type] = problem_data.get(s.problem_type, 0) + 1
        status_data[s.status] = status_data.get(s.status, 0) + 1
        sms_key = "Alert SMS Sent" if s.sms_sent else "Pending Notification"
        sms_data[sms_key] = sms_data.get(sms_key, 0) + 1
    
    # Filter empty ones for chart sanity
    problem_data = {k: v for k, v in problem_data.items() if v > 0}
    
    return render_template('analytics.html', 
                          risk_data=risk_data, 
                          problem_data=problem_data,
                          status_data=status_data,
                          sms_data=sms_data,
                          students=students)

@app.route('/trigger_sms/<int:student_id>', methods=['POST'])
@login_required
def trigger_sms(student_id):
    student = Student.query.get_or_404(student_id)
    if current_user.district != 'All' and student.district != current_user.district:
        flash('Unauthorized SMS attempt outside district.', 'error')
        return redirect(url_for('dashboard'))
        
    manual_number = request.form.get('manual_number')
    twilio_sid = request.form.get('twilio_sid')
    twilio_token = request.form.get('twilio_token')
    twilio_sender = request.form.get('twilio_sender')
    
    link = "http://scholarships.gov.in"
    if student.problem_type == 'Financial':
        link = "https://sbi.co.in/web/student-platform"
    
    result = send_alert_sms(student, link, manual_number, twilio_sid, twilio_token, twilio_sender)
    
    target_number = manual_number if manual_number and manual_number.strip() else student.parent_mobile
    
    if result.get('success'):
        student.sms_sent = True
        db.session.commit()
        if result.get('simulated'):
            error_msg = result.get('quota_error', '')
            flash(f"SIMULATED_SMS|{target_number}|{result.get('body')}|{error_msg}", 'success')
        else:
            flash(f"Live SMS properly dispatched directly to {target_number} via external Network.", 'success')
    else:
        # Check if Twilio config is missing
        flash("Failed to send SMS. Please check API configuration or view console logs.", 'error')
    return redirect(url_for('dashboard'))

if __name__ == '__main__':
    setup_mock_data()
    app.run(debug=True, port=5000)
