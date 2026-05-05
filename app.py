from flask import Flask, render_template, request, redirect, jsonify
import sqlite3, random, json, os
from groq import Groq
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

app = Flask(__name__)

# Load API key once
with open("config.json") as f:
    config = json.load(f)

API_KEY = config["groq_api_key"]

client = Groq(api_key=API_KEY)

# DB setup
def init_db():
    conn = sqlite3.connect("opd.db")
    cur = conn.cursor()
    cur.execute("""
    CREATE TABLE IF NOT EXISTS patients(
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        age TEXT,
        symptoms TEXT,
        token INTEGER,
        result TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

@app.route("/", methods=["GET","POST"])
def index():
    result = ""
    token = None

    if request.method == "POST":
        name = request.form["name"]
        age = request.form["age"]
        symptoms = request.form["symptoms"]

        token = random.randint(100,999)

        prompt = f"""
        You are a medical triage system.

        Patient: {name}
        Age: {age}
        Symptoms: {symptoms}

        Give:
        1. Department
        2. Priority (Normal/Emergency)
        3. Short advice
        """

        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role":"user","content":prompt}]
        )

        result = response.choices[0].message.content

        # save DB
        conn = sqlite3.connect("opd.db")
        cur = conn.cursor()
        cur.execute("INSERT INTO patients(name,age,symptoms,token,result) VALUES(?,?,?,?,?)",
                    (name, age, symptoms, token, result))
        conn.commit()
        conn.close()

        # Return HTML with embedded data for AJAX to parse
        result_escaped = result.replace('"', '\\"').replace('\n', '\\n')
        return f'''
        <!DOCTYPE html>
        <html>
        <head><title>Result</title></head>
        <body>
        <div data-token="{token}" data-result="{result_escaped}"></div>
        </body>
        </html>
        '''

    return render_template("index.html", result=result, token=token)

# HISTORY PAGE
@app.route("/history")
def history():
    conn = sqlite3.connect("opd.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients ORDER BY id DESC")
    data = cur.fetchall()
    conn.close()
    return render_template("history.html", data=data)

# HISTORY DATA API (JSON)
@app.route("/history-data")
def history_data():
    conn = sqlite3.connect("opd.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients ORDER BY id DESC")
    rows = cur.fetchall()
    conn.close()
    
    data = []
    for row in rows:
        data.append({
            'id': row[0],
            'name': row[1],
            'age': row[2],
            'symptoms': row[3],
            'token': row[4],
            'result': row[5]
        })
    
    return jsonify(data)

# PDF DOWNLOAD with better styling
@app.route("/pdf/<int:id>")
def pdf(id):
    conn = sqlite3.connect("opd.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM patients WHERE id=?", (id,))
    data = cur.fetchone()
    conn.close()

    if not data:
        return "Patient not found", 404

    file = f"report_{id}.pdf"
    
    # Create PDF with better styling
    doc = SimpleDocTemplate(file, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom style for title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#00f5ff'),
        spaceAfter=30,
        alignment=1
    )
    
    # Custom style for headers
    header_style = ParagraphStyle(
        'CustomHeader',
        parent=styles['Heading2'],
        fontSize=12,
        textColor=colors.HexColor('#ffd700'),
        spaceAfter=10
    )
    
    normal_style = styles['Normal']
    normal_style.fontSize = 11
    normal_style.spaceAfter = 12
    
    story = []
    
    # Add title
    story.append(Paragraph("⚕ SMART OPD MEDICAL REPORT", title_style))
    story.append(Spacer(1, 0.3 * inch))
    
    # Add patient info
    story.append(Paragraph("PATIENT INFORMATION", header_style))
    info_data = [
        ["Name:", data[1]],
        ["Age:", data[2]],
        ["Token:", str(data[4])],
    ]
    
    info_table = Table(info_data, colWidths=[1.5*inch, 4*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#020818')),
        ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#00f5ff')),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
    ]))
    
    story.append(info_table)
    story.append(Spacer(1, 0.2 * inch))
    
    # Add symptoms
    story.append(Paragraph("SYMPTOMS", header_style))
    story.append(Paragraph(data[3], normal_style))
    story.append(Spacer(1, 0.2 * inch))
    
    # Add triage result
    story.append(Paragraph("TRIAGE ASSESSMENT", header_style))
    story.append(Paragraph(data[5], normal_style))
    
    # Build PDF
    doc.build(story)
    
    # Return file
    try:
        with open(file, 'rb') as f:
            content = f.read()
        return content, 200, {
            'Content-Type': 'application/pdf',
            'Content-Disposition': f'attachment; filename=report_{id}.pdf'
        }
    finally:
        # Clean up after sending
        if os.path.exists(file):
            os.remove(file)

if __name__ == "__main__":
    app.run(debug=True)