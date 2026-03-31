import os
from flask import Flask, request, render_template_string, session, redirect, url_for
from google import genai

# 1. INITIALIZATION
os.environ["GEMINI_API_KEY"] = "AIzaSyDO5mU-dRyNHqXvOy5Wjmj-eEtdEE081ec"
client = genai.Client()

app = Flask(__name__)
app.secret_key = "quickcare_hackathon_2026"

# 2. DATA STORES
patients_db = [] 
users_db = {"admin": {"password": "password123", "role": "Administrator"}} 
patient_counter = 0  # Global counter for Unique IDs

# 3. USSD ENGINE
@app.route('/ussd', methods=['POST'])
def ussd():
    global patient_counter
    text = request.values.get("text", "")
    phone = request.values.get("phoneNumber", "")
    
    # --- "0" TO GO BACK LOGIC ---
    # If the user types 0, we strip the last choice to return to the previous menu
    if text.endswith("*0"):
        parts = text.split("*")
        # Remove the '0' and the choice that led here
        if len(parts) >= 2:
            new_text = "*".join(parts[:-2])
        else:
            new_text = ""
        # We redirect internally by updating the text variable
        text = new_text

    # --- MAIN MENU ---
    if text == "":
        response = "CON Welcome to QuickCare\n"
        response += "1. Register\n"
        response += "2. Pay Fee\n"
        response += "3. Queue Status\n"
        response += "4. AI Triage"

    # --- 1. REGISTRATION (UNIQUE ID FIX) ---
    elif text == "1":
        response = "CON Enter your legal Full Name:\n(0. Back)"
    elif text.startswith("1*"):
        name = text.split("*")[-1]
        patient_counter += 1
        # Create a truly unique Token ID
        unique_id = f"QC-{patient_counter:03d}" 
        
        patients_db.append({
            "id": unique_id, 
            "name": name, 
            "dept": "Pending", 
            "status": "Registered", 
            "fee": "Unpaid",
            "symptoms": "None",
            "phone": phone # Store phone to match for payment
        })
        response = f"END Registration Success, {name}!\nYour UNIQUE ID: {unique_id}\nDial again & select 2 to Pay."

    # --- 2. PAYMENT ---
    elif text == "2":
        response = "CON Enter your Unique ID to Pay (e.g. QC-001):\n(0. Back)"
    elif text.startswith("2*"):
        target_id = text.split("*")[-1].upper()
        found = False
        for p in patients_db:
            if p['id'] == target_id:
                p['fee'] = "Paid"
                found = True
        if found:
            response = f"END Payment confirmed for {target_id}. Check your dashboard."
        else:
            response = "END ID not found. Please register first.\n(0. Back)"

    # --- 3. QUEUE STATUS ---
    elif text == "3":
        pos = len(patients_db)
        response = f"END Current Patients: {pos}\nEst. Wait: {pos * 10} mins\n(0. Back)"

    # --- 4. AI TRIAGE ---
    elif text == "4":
        response = "CON Describe symptoms:\n(0. Back)"
    elif text.startswith("4*"):
        symptoms = text.split("*")[-1]
        prompt = f"Patient has: {symptoms}. Provide a 2-word diagnosis and department. Format: [Diagnosis] - [Department]"
        try:
            ai_res = client.models.generate_content(model="gemini-2.0-flash", contents=prompt).text
            response = f"END AI Triage:\n{ai_res}\n(0. Back)"
        except Exception as e:
            response = "END AI busy. Proceed to OPD."

    return response

# --- 4. DASHBOARD (STAYING AS IS) ---
@app.route('/')
def home():
    if 'user' not in session: return redirect(url_for('login'))
    return render_template_string(DASHBOARD_UI, patients=patients_db, user=session['user'], role=session['role'])

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        u, p = request.form.get('username'), request.form.get('password')
        if u in users_db and users_db[u]['password'] == p:
            session['user'], session['role'] = u, users_db[u]['role']
            return redirect(url_for('home'))
    return render_template_string(LOGIN_UI)

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        u, p, r = request.form.get('username'), request.form.get('password'), request.form.get('role')
        users_db[u] = {"password": p, "role": r}
        return redirect(url_for('login'))
    return render_template_string(SIGNUP_UI)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# UI TEMPLATES (Same as before but cleaned up)
LOGIN_UI = """<!DOCTYPE html><html><head><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head><body style="background:linear-gradient(135deg, #667eea 0%, #764ba2 100%); display:flex; align-items:center; height:100vh; justify-content:center;"><div class="card p-4 shadow" style="width:380px; border-radius:20px;"><h3 class="text-center mb-4">🏥 QuickCare Login</h3><form method="POST"><div class="mb-3"><label>Username</label><input name="username" class="form-control"></div><div class="mb-3"><label>Password</label><input type="password" name="password" class="form-control"></div><button class="btn btn-primary w-100 py-2">Sign In</button></form><p class="mt-3 text-center small text-muted">Staff only. <a href="/signup">Create Account</a></p></div></body></html>"""
SIGNUP_UI = """<!DOCTYPE html><html><head><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"></head><body class="bg-light" style="display:flex; align-items:center; height:100vh; justify-content:center;"><div class="card p-4 shadow-sm" style="width:420px; border-radius:15px;"><h4 class="text-center text-primary mb-4">New Staff Registration</h4><form method="POST"><div class="mb-3"><label>User ID</label><input name="username" class="form-control"></div><div class="mb-3"><label>Password</label><input type="password" name="password" class="form-control"></div><div class="mb-4"><label>Role</label><select name="role" class="form-select"><option>Doctor</option><option>Pharmacist</option><option>Records</option></select></div><button class="btn btn-success w-100 py-2">Initialize Account</button></form></div></body></html>"""
DASHBOARD_UI = """<!DOCTYPE html><html><head><link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet"><meta http-equiv="refresh" content="5"></head><body class="bg-light"><nav class="navbar navbar-dark bg-primary mb-4"><div class="container"><span class="navbar-brand">🏥 QuickCare Dashboard | {{user}} ({{role}})</span><a href="/logout" class="btn btn-outline-light btn-sm">Logout</a></div></nav><div class="container"><div class="row mb-4"><div class="col-md-4"><div class="card p-4 shadow-sm text-center border-0"><h6>Active Queue</h6><h2 class="text-primary">{{patients|length}}</h2></div></div><div class="col-md-8"><div class="card p-3 shadow-sm border-0"><div class="d-flex align-items-center"><div style="height:10px; width:10px; background:#28a745; border-radius:50%; margin-right:10px;"></div><b>Server Status:</b> Live Connection</div></div></div></div><div class="card shadow-sm border-0"><div class="card-header bg-white py-3"><b>Live Patient Tracking</b></div><table class="table mb-0 table-hover"><thead><tr class="table-light"><th>Token ID</th><th>Name</th><th>AI Department</th><th>Fee</th><th>Status</th></tr></thead><tbody>{% for p in patients %}<tr><td><b>{{p.id}}</b></td><td>{{p.name}}</td><td><span class="badge bg-info text-dark">{{p.dept}}</span></td><td><span class="badge {{ 'bg-success' if p.fee == 'Paid' else 'bg-danger' }}">{{p.fee}}</span></td><td><span class="badge bg-primary">{{p.status}}</span></td></tr>{% endfor %}</tbody></table></div></div></body></html>"""

if __name__ == '__main__':
    app.run(port=5000, debug=True)