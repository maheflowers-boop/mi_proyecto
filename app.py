from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session, send_file
import mysql.connector
from datetime import date
import io
import mimetypes
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase import pdfmetrics

app = Flask(__name__)
app.secret_key = "clave-secreta"

# =====================================================
# 🔹 CONEXIÓN A LA BASE DE DATOS (Nube)
# =====================================================
def conectar():
    return mysql.connector.connect(
        host="mysql-sysweb.alwaysdata.net",
        user="sysweb",
        password="Branko18.",
        database="sysweb_01"
    )

# =====================================================
# 🔹 LOGIN PRINCIPAL
# =====================================================
@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def verificar_login():
    ci = request.form.get('ci', '').strip()
    rude = request.form.get('rude', '').strip()

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        query = "SELECT * FROM cuentas WHERE ci = %s AND rude = %s"
        cursor.execute(query, (ci, rude))
        usuario = cursor.fetchone()

        if usuario:
            tipo_usuario = int(usuario.get('tipo_usuario', 0))
            session['ci'] = usuario['ci']
            session['tipo_usuario'] = tipo_usuario

            if tipo_usuario == 1:
                return jsonify({
                    "mensaje": "Inicio de sesión exitoso como administrador",
                    "redirigir": url_for('panel_admin')
                })
            else:
                return jsonify({
                    "mensaje": "Inicio de sesión exitoso como usuario",
                    "redirigir": url_for('licencia')
                })
        else:
            return jsonify({"error": "❌ CI o RUDE incorrectos, no se encontró usuario."})
    except Exception as e:
        print("⚠️ Error login:", e)
        return jsonify({"error": f"Error interno del servidor: {e}"})
    finally:
        try:
            cursor.close()
            conexion.close()
        except:
            pass

# =====================================================
# 🔹 PANEL ADMINISTRADOR
# =====================================================
@app.route('/panel_admin')
def panel_admin():
    if session.get('tipo_usuario') == 1:
        try:
            conexion = conectar()
            cursor = conexion.cursor(dictionary=True)
            cursor.execute("""
                SELECT * FROM estudiantes
                ORDER BY fecha_registro DESC
                LIMIT 10
            """)
            estudiantes = cursor.fetchall()
        except Exception as e:
            print("❌ Error panel_admin:", e)
            estudiantes = []
        finally:
            try:
                cursor.close()
                conexion.close()
            except:
                pass
        return render_template('panel_admin.html', estudiantes=estudiantes)
    else:
        flash("Acceso restringido solo para administradores.")
        return redirect(url_for('login'))

# =====================================================
# 🔹 REGISTRO DE ESTUDIANTES
# =====================================================
@app.route('/registro_estudiante', methods=['GET', 'POST'])
def registro_estudiante():
    if session.get('tipo_usuario') != 1:
        flash("Acceso no autorizado.")
        return redirect(url_for('login'))

    if request.method == 'POST':
        ci = request.form['ci']
        rude = request.form['rude']
        nombres = request.form['nombres']
        apellido_paterno = request.form['apellido_paterno']
        apellido_materno = request.form['apellido_materno']
        fecha_nacimiento = request.form['fecha_nacimiento']
        sexo = request.form['sexo']
        curso = request.form['curso']
        paralelo = request.form['paralelo']
        direccion = request.form['direccion']
        telefono = request.form['telefono']
        tutor_nombre = request.form['tutor_nombre']
        tutor_telefono = request.form['tutor_telefono']
        tutor_email = request.form['tutor_email']

        try:
            hoy = date.today()
            f = date.fromisoformat(fecha_nacimiento)
            edad = hoy.year - f.year - ((hoy.month, hoy.day) < (f.month, f.day))
        except:
            edad = 0

        try:
            conexion = conectar()
            cursor = conexion.cursor()

            # Crear tabla estudiantes si no existe
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS estudiantes (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    ci VARCHAR(20),
                    rude VARCHAR(30),
                    nombres VARCHAR(100),
                    apellido_paterno VARCHAR(100),
                    apellido_materno VARCHAR(100),
                    fecha_nacimiento DATE,
                    edad INT,
                    sexo VARCHAR(10),
                    curso VARCHAR(50),
                    paralelo VARCHAR(10),
                    direccion VARCHAR(255),
                    telefono VARCHAR(20),
                    tutor_nombre VARCHAR(100),
                    tutor_telefono VARCHAR(20),
                    tutor_email VARCHAR(100),
                    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Crear tabla cuentas si no existe
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cuentas (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    ci VARCHAR(20),
                    rude VARCHAR(30),
                    tipo_usuario TINYINT
                )
            """)

            # Insertar estudiante
            cursor.execute("""
                INSERT INTO estudiantes (
                    ci, rude, nombres, apellido_paterno, apellido_materno,
                    fecha_nacimiento, edad, sexo, curso, paralelo,
                    direccion, telefono, tutor_nombre, tutor_telefono, tutor_email
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (ci, rude, nombres, apellido_paterno, apellido_materno,
                  fecha_nacimiento, edad, sexo, curso, paralelo,
                  direccion, telefono, tutor_nombre, tutor_telefono, tutor_email))

            # Insertar cuenta tipo 0
            cursor.execute("""
                INSERT INTO cuentas (ci, rude, tipo_usuario)
                VALUES (%s, %s, 0)
            """, (ci, rude))

            conexion.commit()
            flash("✅ Estudiante y cuenta registrados correctamente.")
        except Exception as e:
            print("❌ Error registrar estudiante:", e)
            flash("Error al registrar estudiante o cuenta.")
        finally:
            try:
                cursor.close()
                conexion.close()
            except:
                pass

        return redirect(url_for('registro_estudiante'))

    return render_template('registro_estudiante.html')

# =====================================================
# 🔹 REGISTRO DE ADMINISTRADORES
# =====================================================
@app.route('/registro_admin', methods=['GET', 'POST'])
def registro_admin():
    if session.get('tipo_usuario') != 1:
        flash("Acceso no autorizado.")
        return redirect(url_for('login'))

    if request.method == 'POST':
        ci = request.form['ci']
        rude = request.form['rude']
        nombre = request.form['nombre']
        cargo = request.form['cargo']
        telefono = request.form['telefono']

        try:
            conexion = conectar()
            cursor = conexion.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS administradores (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    ci VARCHAR(20),
                    nombre VARCHAR(100),
                    cargo VARCHAR(100),
                    telefono VARCHAR(20)
                )
            """)

            # Insertar administrador
            cursor.execute("""
                INSERT INTO administradores (ci, nombre, cargo, telefono)
                VALUES (%s, %s, %s, %s)
            """, (ci, nombre, cargo, telefono))

            # Insertar cuenta tipo 1
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cuentas (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    ci VARCHAR(20),
                    rude VARCHAR(100),
                    tipo_usuario TINYINT
                )
            """)
            cursor.execute("""
                INSERT INTO cuentas (ci, rude, tipo_usuario)
                VALUES (%s, %s, 1)
            """, (ci, rude))

            conexion.commit()
            flash("✅ Administrador y cuenta registrados correctamente.")
        except Exception as e:
            print("❌ Error registrar admin:", e)
            flash("Error al registrar administrador o cuenta.")
        finally:
            try:
                cursor.close()
                conexion.close()
            except:
                pass

        return redirect(url_for('registro_admin'))

    return render_template('registro_admin.html')

# =====================================================
# 🔹 LICENCIAS
# =====================================================
@app.route('/registrar_licencia', methods=['POST'])
def registrar_licencia():
    try:
        # Datos del formulario
        nombre_alumno = request.form.get('nombre_alumno', '').strip()  # <-- corregido
        curso = request.form.get('curso', '').strip()
        paralelo = request.form.get('paralelo', '').strip()
        motivo = request.form.get('motivo', '').strip()
        detalle = request.form.get('detalle', '').strip()
        fecha_inicio = request.form.get('fecha_inicio', '').strip()
        fecha_fin = request.form.get('fecha_fin', '').strip()
        archivo = request.files.get('archivo')
        fecha_solicitud = date.today()

        # Conectar a la base de datos
        conexion = conectar()
        cursor = conexion.cursor()

        # Crear tabla si no existe (con archivo_nombre)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS licencias (
                id INT AUTO_INCREMENT PRIMARY KEY,
                nombre_alumno VARCHAR(200),
                curso VARCHAR(50),
                paralelo VARCHAR(10),
                motivo VARCHAR(100),
                detalle TEXT,
                fecha_inicio DATE,
                fecha_fin DATE,
                archivo LONGBLOB,
                archivo_nombre VARCHAR(255),
                fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
                fecha_solicitud DATE
            )
        """)

        # Leer archivo
        archivo_bytes = archivo.read() if archivo and archivo.filename else None
        archivo_nombre = archivo.filename if archivo and archivo.filename else None

        # Insertar datos
        cursor.execute("""
            INSERT INTO licencias (
                nombre_alumno, curso, paralelo, motivo, detalle,
                fecha_inicio, fecha_fin, archivo, archivo_nombre, fecha_solicitud
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
        """, (
            nombre_alumno, curso, paralelo, motivo, detalle,
            fecha_inicio, fecha_fin, archivo_bytes, archivo_nombre, fecha_solicitud
        ))

        conexion.commit()
        id_licencia = cursor.lastrowid
        return jsonify({"mensaje": "✅ Licencia registrada correctamente.", "id_licencia": id_licencia})

    except Exception as e:
        print("❌ Error registrar licencia:", e)
        return jsonify({"error": f"Error de conexión con el servidor: {e}"})
    finally:
        try:
            cursor.close()
            conexion.close()
        except:
            pass


# =====================================================
# 🔹 REPORTE DE LICENCIAS
# =====================================================
@app.route('/reporte_licencias')
def reporte_licencias():
    if session.get('tipo_usuario') != 1:
        flash("Acceso restringido solo para administradores.")
        return redirect(url_for('login'))

    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT id, nombre_alumno, motivo, detalle, fecha_inicio, fecha_fin, fecha_registro,
                   CASE WHEN archivo IS NOT NULL THEN 1 ELSE 0 END AS tiene_archivo
            FROM licencias
            ORDER BY fecha_registro DESC
        """)
        licencias = cursor.fetchall()
        return render_template('reporte_licencias.html', licencias=licencias)
    except Exception as e:
        print("❌ Error reporte_licencias:", e)
        flash("Error al mostrar el reporte de licencias.")
        return redirect(url_for('panel_admin'))
    finally:
        try:
            cursor.close()
            conexion.close()
        except:
            pass
        

# =====================================================
# 🔹 PÁGINA LICENCIA USUARIO
# =====================================================
@app.route('/licencia')
def licencia():
    if session.get('tipo_usuario') == 0:
        try:
            conexion = conectar()
            cursor = conexion.cursor(dictionary=True)

            # Obtener datos del estudiante según la sesión (ejemplo usando CI)
            ci = session.get('ci')
            cursor.execute("""
                SELECT nombres, apellido_paterno, apellido_materno
                FROM estudiantes
                WHERE ci = %s
            """, (ci,))
            estudiante = cursor.fetchone()
            if estudiante:
                nombre_completo = f"{estudiante['nombres']} {estudiante['apellido_paterno']} {estudiante['apellido_materno']}"
            else:
                nombre_completo = ""
        except:
            nombre_completo = ""
        finally:
            try:
                cursor.close()
                conexion.close()
            except:
                pass

        return render_template('licencia.html', nombre_alumno=nombre_completo)
    else:
        flash("Acceso no autorizado. Solo usuarios pueden entrar a esta sección.")
        return redirect(url_for('login'))


# =====================================================
# 🔹 DESCARGAR ARCHIVO
# =====================================================
@app.route('/descargar_archivo/<int:id>')
def descargar_archivo(id):
    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("SELECT archivo, archivo_nombre FROM licencias WHERE id = %s", (id,))
        row = cursor.fetchone()

        if not row or not row['archivo']:
            flash("No hay archivo para descargar.")
            return redirect(url_for('reporte_licencias'))

        archivo_bytes = row['archivo']
        archivo_nombre = row['archivo_nombre'] or "archivo_desconocido"

        # Detectar tipo MIME según la extensión real
        mime_type, _ = mimetypes.guess_type(archivo_nombre)
        if not mime_type:
            mime_type = 'application/octet-stream'  # fallback

        return send_file(
            io.BytesIO(archivo_bytes),
            mimetype=mime_type,
            as_attachment=True,
            download_name=archivo_nombre
        )

    except Exception as e:
        print("❌ Error descargar archivo:", e)
        flash("Error al descargar el archivo.")
        return redirect(url_for('reporte_licencias'))

    finally:
        try:
            cursor.close()
            conexion.close()
        except:
            pass

# =====================================================
# 🔹 IMPRIMIR FORMULARIO LICENCIA EN PDF
# =====================================================
@app.route('/imprimir_formulario/<int:id>')
def imprimir_formulario(id):
    try:
        conexion = conectar()
        cursor = conexion.cursor(dictionary=True)
        cursor.execute("""
            SELECT nombre_alumno, curso, paralelo, motivo, detalle, fecha_inicio, fecha_fin, fecha_solicitud, fecha_registro
            FROM licencias WHERE id = %s
        """, (id,))
        licencia = cursor.fetchone()
        if not licencia:
            flash("No se encontró la licencia.")
            return redirect(url_for('reporte_licencias'))

        buffer = io.BytesIO()
        pdfmetrics.registerFont(UnicodeCIDFont('HeiseiMin-W3'))
        c = canvas.Canvas(buffer, pagesize=A4)
        c.setFont("HeiseiMin-W3", 12)

        x, y = 2 * cm, 27 * cm
        c.setFont("HeiseiMin-W3", 14)
        c.drawString(x + 3.5 * cm, y, "Unidad Educativa Técnica Humanística Plena")
        c.drawString(x + 5 * cm, y - 0.7 * cm, "Marcelino Champagnat II")
        c.setFont("HeiseiMin-W3", 13)
        c.drawString(x + 6 * cm, y - 1.4 * cm, "SOLICITUD DE LICENCIA")

        y -= 3 * cm
        c.setFont("HeiseiMin-W3", 12)
        c.drawString(x, y, f"Alumno(a): {licencia['nombre_alumno']}")
        y -= 0.8 * cm
        c.drawString(x, y, f"Curso: {licencia['curso']}   Paralelo: {licencia['paralelo']}")
        y -= 0.8 * cm
        c.drawString(x, y, f"Motivo: {licencia['motivo']}")
        y -= 0.8 * cm
        c.drawString(x, y, f"Detalle: {licencia['detalle']}")
        y -= 0.8 * cm
        c.drawString(x, y, f"Del día: {licencia['fecha_inicio']}   Al día: {licencia['fecha_fin']}")
        y -= 0.8 * cm
        c.drawString(x, y, f"Fecha de solicitud: {licencia['fecha_solicitud']}")
        y -= 0.8 * cm
        c.drawString(x, y, f"Fecha de registro: {licencia['fecha_registro']}")

        y -= 2 * cm
        c.drawString(x, y, "Firma Padre o Apoderado: ___________________________")
        y -= 0.8 * cm
        c.drawString(x, y, "Aclaración de Firma: _______________________________")
        y -= 1 * cm
        c.drawString(x, y, "Teléfono: _______________________")
        y -= 1 * cm
        c.drawString(x, y, "V°B°: ___________________________")

        y -= 2 * cm
        c.setFont("HeiseiMin-W3", 10)
        c.drawString(x, y, "IMPORTANTE: El alumno es responsable de informarse y actualizarse en el trabajo realizado durante su ausencia.")
        c.drawString(x, y - 0.5 * cm, "La licencia por varios días por motivo de enfermedad deberá presentar baja médica.")
        c.drawString(x, y - 1.2 * cm, "Turno: Tarde     Técnica Tecnológica: __________________")

        c.showPage()
        c.save()
        buffer.seek(0)
        return send_file(buffer, as_attachment=True, download_name=f"Solicitud_Licencia_{licencia['nombre_alumno']}.pdf", mimetype='application/pdf')
    except Exception as e:
        print("❌ Error imprimir_formulario:", e)
        flash("Error al generar el formulario de licencia.")
        return redirect(url_for('reporte_licencias'))
    finally:
        try:
            cursor.close()
            conexion.close()
        except:
            pass

# =====================================================
# 🔹 CERRAR SESIÓN
# =====================================================
@app.route('/logout')
def logout():
    session.clear()
    flash("Has cerrado sesión correctamente.")
    return redirect(url_for('login'))

# =====================================================
# 🔹 MAIN
# =====================================================
if __name__ == '__main__':
    app.run(debug=True)
