# app.py — SILI (Sistema de Seguridad Laboral Inteligente)
from datetime import datetime, date
import os

from flask import (
    Flask, render_template, request, redirect,
    url_for, send_from_directory, abort, jsonify
)
from werkzeug.utils import secure_filename
from sqlalchemy import func

from extensions import db, migrate
from models import Area, Puesto, Turno, TipoLesion, Empleado, Accidente
from chat_ai import responder_mensaje  # <-- aquí se conecta la IA


# -----------------------------
# Config básica
# -----------------------------
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp", "pdf"}
UPLOAD_DIR = "uploads"


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL", "sqlite:///sili.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), UPLOAD_DIR)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    # -----------------------------
    # Rutas principales
    # -----------------------------

    @app.get("/")
    def home():
        return redirect(url_for("dashboard"))

    # ---------- Dashboard ----------
    @app.get("/dashboard")
    def dashboard():
        counts = (
            db.session.query(Area.nombre, func.count(Accidente.id).label("n"))
            .outerjoin(Empleado, Empleado.area_id == Area.id)
            .outerjoin(Accidente, Accidente.empleado_id == Empleado.id)
            .group_by(Area.id, Area.nombre)
            .all()
        )
        if counts:
            area_top_name, area_top_n = max(counts, key=lambda x: x[1])
            area_safe_name, area_safe_n = min(counts, key=lambda x: x[1])
        else:
            area_top_name, area_top_n = None, 0
            area_safe_name, area_safe_n = None, 0

        # Semáforo
        hoy_ini = datetime.combine(date.today(), datetime.min.time())
        hoy_fin = datetime.combine(date.today(), datetime.max.time())
        incidentes_hoy = Accidente.query.filter(
            Accidente.fecha >= hoy_ini, Accidente.fecha <= hoy_fin
        ).count()
        semaforo_estado = "verde" if incidentes_hoy == 0 else "rojo"
        semaforo_texto = "Sin incidentes hoy" if incidentes_hoy == 0 else f"{incidentes_hoy} incidente(s) hoy"

        # Días desde el último accidente
        last = db.session.query(func.max(Accidente.fecha)).scalar()
        dias_desde_ultimo = None if last is None else (date.today() - last.date()).days

        # Serie mensual (últimos 6 meses)
        labels_mes, data_mes = [], []
        today = date.today()
        for back in range(5, -1, -1):
            year_shift = 0
            calc = today.month - back
            if calc <= 0:
                calc += 12
                year_shift = -1
            y = today.year + year_shift
            m = calc
            labels_mes.append(date(y, m, 1).strftime("%b"))
            m_ini = datetime(y, m, 1)
            m_fin = datetime(y + 1, 1, 1) if m == 12 else datetime(y, m + 1, 1)
            total_m = Accidente.query.filter(Accidente.fecha >= m_ini, Accidente.fecha < m_fin).count()
            data_mes.append(total_m)

        return render_template(
            "dashboard.html",
            area_top_name=area_top_name, area_top_n=area_top_n,
            area_safe_name=area_safe_name, area_safe_n=area_safe_n,
            semaforo_estado=semaforo_estado, semaforo_texto=semaforo_texto,
            dias_desde_ultimo=dias_desde_ultimo,
            labels_mes=labels_mes, data_mes=data_mes,
        )

    # ---------- Registrar accidente ----------
    @app.route("/accidentes/nuevo", methods=["GET", "POST"])
    def crear_accidente():
        tipos_lesion = TipoLesion.query.order_by(TipoLesion.nombre).all()
        areas = Area.query.order_by(Area.nombre).all()
        turnos = Turno.query.order_by(Turno.nombre).all()
        puestos_sind = Puesto.query.filter_by(tipo_personal="Sindicalizado").order_by(Puesto.nombre).all()
        puestos_emp = Puesto.query.filter_by(tipo_personal="Empleado").order_by(Puesto.nombre).all()

        if request.method == "POST":
            # Empleado
            numero_empleado = request.form.get("numero_empleado", "").strip()
            nombre_empleado = request.form.get("nombre_empleado", "").strip()
            tipo_personal = request.form.get("tipo_personal", "Empleado").strip()
            area_id = request.form.get("area_id")
            puesto_id = request.form.get("puesto_id")
            turno_id = request.form.get("turno_id")

            if not numero_empleado or not nombre_empleado or not tipo_personal:
                return "Faltan datos del empleado", 400

            p_obj = Puesto.query.get(int(puesto_id)) if puesto_id else None
            if p_obj and p_obj.tipo_personal != tipo_personal:
                return "El puesto no corresponde al tipo de personal elegido.", 400

            emp = Empleado.query.filter_by(numero_empleado=numero_empleado).first()
            if not emp:
                emp = Empleado(
                    numero_empleado=numero_empleado,
                    nombre=nombre_empleado,
                    area_id=area_id,
                    puesto_id=puesto_id,
                    turno_id=turno_id,
                    tipo_personal=tipo_personal,
                )
                db.session.add(emp)
            else:
                emp.nombre = nombre_empleado
                emp.area_id = area_id
                emp.puesto_id = puesto_id
                emp.turno_id = turno_id
                emp.tipo_personal = tipo_personal

            # Accidente
            titulo = request.form.get("titulo", "").strip()
            tipo_lesion_id = request.form.get("tipo_lesion_id")
            parte_cuerpo = request.form.get("parte_cuerpo", "").strip()
            gravedad = request.form.get("gravedad")
            condicion_trabajo = request.form.get("condicion_trabajo")
            minutos_previos_trabajados = request.form.get("minutos_previos_trabajados") or 0
            fecha_str = request.form.get("fecha")
            detalles = request.form.get("detalles", "").strip()
            acciones_correctivas = request.form.get("acciones_correctivas", "").strip()

            if not titulo or not parte_cuerpo:
                return "Faltan campos del accidente", 400

            try:
                fecha = datetime.fromisoformat(fecha_str) if fecha_str else datetime.utcnow()
            except ValueError:
                fecha = datetime.utcnow()

            evidencia_filename = None
            file = request.files.get("evidencia")
            if file and file.filename:
                if allowed_file(file.filename):
                    fname = secure_filename(file.filename)
                    prefixed = f"{int(datetime.utcnow().timestamp())}_{fname}"
                    file.save(os.path.join(app.config["UPLOAD_FOLDER"], prefixed))
                    evidencia_filename = prefixed
                else:
                    return "Tipo de archivo no permitido", 400

            acc = Accidente(
                titulo=titulo,
                empleado=emp,
                tipo_lesion_id=tipo_lesion_id,
                parte_cuerpo=parte_cuerpo,
                gravedad=gravedad,
                condicion_trabajo=condicion_trabajo,
                minutos_previos_trabajados=int(minutos_previos_trabajados),
                fecha=fecha,
                detalles=detalles,
                acciones_correctivas=acciones_correctivas,
                evidencia_filename=evidencia_filename
            )
            db.session.add(acc)
            db.session.commit()
            return redirect(url_for("crear_accidente"))

        return render_template(
            "accidente_form.html",
            tipos_lesion=tipos_lesion,
            areas=areas,
            turnos=turnos,
            puestos_sind=puestos_sind,
            puestos_emp=puestos_emp
        )

    # ---------- Mostrar evidencia ----------
    @app.get("/uploads/<path:filename>")
    def uploads(filename):
        full = app.config["UPLOAD_FOLDER"]
        fpath = os.path.join(full, filename)
        if not os.path.isfile(fpath):
            abort(404)
        return send_from_directory(full, filename, as_attachment=False)

    # ---------- Listado de accidentes ----------
    @app.get("/accidentes")
    def listar_accidentes():
        def as_int(v):
            try:
                return int(v) if v not in (None, "",) else None
            except (TypeError, ValueError):
                return None

        desde = request.args.get("desde") or None
        hasta = request.args.get("hasta") or None
        tipo_personal_sel = request.args.get("tipo_personal") or None
        area_id_sel = as_int(request.args.get("area_id"))
        puesto_id_sel = as_int(request.args.get("puesto_id"))
        turno_id_sel = as_int(request.args.get("turno_id"))
        tipo_lesion_id_sel = as_int(request.args.get("tipo_lesion_id"))
        gravedad_sel = request.args.get("gravedad") or None
        condicion_sel = request.args.get("condicion_trabajo") or None

        q = Accidente.query
        if desde:
            try:
                d = datetime.fromisoformat(desde)
                q = q.filter(Accidente.fecha >= d)
            except ValueError:
                pass
        if hasta:
            try:
                h = datetime.fromisoformat(hasta + "T23:59:59")
                q = q.filter(Accidente.fecha <= h)
            except ValueError:
                pass
        if tipo_personal_sel:
            q = q.join(Accidente.empleado).filter(Empleado.tipo_personal == tipo_personal_sel)
        if area_id_sel:
            q = q.join(Accidente.empleado).filter(Empleado.area_id == area_id_sel)
        if puesto_id_sel:
            q = q.join(Accidente.empleado, isouter=True).filter(Empleado.puesto_id == puesto_id_sel)
        if turno_id_sel:
            q = q.join(Accidente.empleado, isouter=True).filter(Empleado.turno_id == turno_id_sel)
        if tipo_lesion_id_sel:
            q = q.filter(Accidente.tipo_lesion_id == tipo_lesion_id_sel)
        if gravedad_sel:
            q = q.filter(Accidente.gravedad == gravedad_sel)
        if condicion_sel:
            q = q.filter(Accidente.condicion_trabajo == condicion_sel)

        accidentes = q.order_by(Accidente.fecha.desc()).limit(200).all()

        areas = Area.query.order_by(Area.nombre).all()
        puestos = Puesto.query.order_by(Puesto.nombre).all()
        turnos = Turno.query.order_by(Turno.nombre).all()
        tipos_lesion = TipoLesion.query.order_by(TipoLesion.nombre).all()

        return render_template(
            "accidentes_list.html",
            accidentes=accidentes,
            areas=areas,
            puestos=puestos,
            turnos=turnos,
            tipos_lesion=tipos_lesion,
            tipo_personal_sel=tipo_personal_sel,
            area_id_sel=area_id_sel,
            puesto_id_sel=puesto_id_sel,
            turno_id_sel=turno_id_sel,
            tipo_lesion_id_sel=tipo_lesion_id_sel,
            gravedad_sel=gravedad_sel,
            condicion_sel=condicion_sel,
            desde=desde,
            hasta=hasta,
        )

    # ---------- Analíticas ----------
    @app.get("/analiticas")
    def analiticas():
        desde = request.args.get("desde") or None
        hasta = request.args.get("hasta") or None

        q = Accidente.query
        if desde:
            try:
                d = datetime.fromisoformat(desde)
                q = q.filter(Accidente.fecha >= d)
            except ValueError:
                pass
        if hasta:
            try:
                h = datetime.fromisoformat(hasta + "T23:59:59")
                q = q.filter(Accidente.fecha <= h)
            except ValueError:
                pass

        total_incidentes = q.count()
        graves = q.filter(Accidente.gravedad == "Grave").count()
        pct_graves = round((graves / total_incidentes) * 100, 1) if total_incidentes else 0.0

        top_areas = (
            db.session.query(Area.nombre, func.count(Accidente.id))
            .join(Empleado, Empleado.area_id == Area.id)
            .join(Accidente, Accidente.empleado_id == Empleado.id)
            .group_by(Area.id)
            .order_by(func.count(Accidente.id).desc())
            .limit(3)
            .all()
        )
        top_areas_text = ", ".join([f"{n} ({c})" for n, c in top_areas]) if top_areas else "—"

        by_lesion = (
            db.session.query(TipoLesion.nombre, func.count(Accidente.id))
            .join(Accidente, Accidente.tipo_lesion_id == TipoLesion.id)
            .group_by(TipoLesion.id)
            .order_by(TipoLesion.nombre.asc())
            .all()
        )
        lesion_labels = [row[0] for row in by_lesion] if by_lesion else []
        lesion_values = [int(row[1]) for row in by_lesion] if by_lesion else []

        return render_template(
            "analiticas.html",
            total_incidentes=total_incidentes,
            pct_graves=pct_graves,
            top_areas_text=top_areas_text,
            lesion_labels=lesion_labels,
            lesion_values=lesion_values,
            desde=desde, hasta=hasta,
        )

    # ---------- API de Chat (OpenAI) ----------
    @app.post("/api/chat")
    def api_chat():
        data = request.get_json(force=True) or {}
        user_message = data.get("message", "").strip()
        if not user_message:
            return jsonify({"error": "message requerido"}), 400
        try:
            respuesta = responder_mensaje(user_message)
            return jsonify({"reply": respuesta})
        except Exception as e:
            print("Error en ChatGPT:", e)
            return jsonify({"error": "No se pudo obtener respuesta del chat."}), 500

    return app


# -----------------------------
# Punto de entrada
# -----------------------------
app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
