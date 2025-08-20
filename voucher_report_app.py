from flask import Flask, render_template, request, redirect, url_for, send_file
import sqlite3
from reportlab.pdfgen import canvas
import io
import os

app = Flask(__name__)

# ------------------- BASE DE DATOS -------------------
def init_db():
    conn = sqlite3.connect('vouchers.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS vouchers (
                 id INTEGER PRIMARY KEY AUTOINCREMENT,
                 empleado TEXT NOT NULL,
                 monto REAL NOT NULL,
                 fecha TEXT NOT NULL,
                 descripcion TEXT)''')
    conn.commit()
    conn.close()

# Inicializar la base de datos al arrancar la app
if not os.path.exists('vouchers.db'):
    init_db()

# ------------------- RUTAS -------------------
@app.route('/', methods=['GET', 'POST'])
def index():
    filtro_empleado = None
    filtro_fecha = None

    if request.method == 'POST':
        filtro_empleado = request.form.get('filtro_empleado')
        filtro_fecha = request.form.get('filtro_fecha')

    query = "SELECT * FROM vouchers WHERE 1=1"
    params = []

    if filtro_empleado:
        query += " AND empleado LIKE ?"
        params.append(f"%{filtro_empleado}%")

    if filtro_fecha:
        query += " AND fecha = ?"
        params.append(filtro_fecha)

    query += " ORDER BY fecha DESC"

    conn = sqlite3.connect('vouchers.db')
    c = conn.cursor()
    c.execute(query, params)
    vouchers = c.fetchall()
    conn.close()

    return render_template('index.html', vouchers=vouchers)

@app.route('/agregar', methods=['POST'])
def agregar():
    try:
        empleado = request.form['empleado']
        monto = float(request.form['monto'])
        fecha = request.form['fecha']
        descripcion = request.form['descripcion']

        conn = sqlite3.connect('vouchers.db')
        c = conn.cursor()
        c.execute("INSERT INTO vouchers (empleado, monto, fecha, descripcion) VALUES (?,?,?,?)",
                  (empleado, monto, fecha, descripcion))
        conn.commit()
        conn.close()
        return redirect(url_for('index'))
    except Exception as e:
        return f"Error al guardar el voucher: {e}"

@app.route('/descargar/<int:voucher_id>')
def descargar(voucher_id):
    conn = sqlite3.connect('vouchers.db')
    c = conn.cursor()
    c.execute("SELECT * FROM vouchers WHERE id=?", (voucher_id,))
    voucher = c.fetchone()
    conn.close()

    if not voucher:
        return "Voucher no encontrado", 404

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(180, 800, "Comprobante de Pago")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(100, 750, f"ID: {voucher[0]}")
    pdf.drawString(100, 730, f"Empleado: {voucher[1]}")
    pdf.drawString(100, 710, f"Monto: ${voucher[2]:.2f}")
    pdf.drawString(100, 690, f"Fecha: {voucher[3]}")
    pdf.drawString(100, 670, f"Descripción: {voucher[4] if voucher[4] else 'N/A'}")

    pdf.showPage()
    pdf.save()

    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name=f"voucher_{voucher_id}.pdf", mimetype='application/pdf')

if __name__ == '__main__':
    app.run(debug=True)
