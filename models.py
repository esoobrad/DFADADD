# models.py
from datetime import datetime
from extensions import db

class Area(db.Model):
    __tablename__ = "areas"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), unique=True, nullable=False)

class Puesto(db.Model):
    __tablename__ = "puestos"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), unique=True, nullable=False)
    # Clasificación del puesto
    tipo_personal = db.Column(db.String(20), nullable=False, default="Empleado")  # "Sindicalizado" | "Empleado"

class Turno(db.Model):
    __tablename__ = "turnos"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), unique=True, nullable=False)

class TipoLesion(db.Model):
    __tablename__ = "tipos_lesion"
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(120), unique=True, nullable=False)

class Empleado(db.Model):
    __tablename__ = "empleados"
    id = db.Column(db.Integer, primary_key=True)
    numero_empleado = db.Column(db.String(30), unique=True, nullable=False)
    nombre = db.Column(db.String(200), nullable=False)

    area_id = db.Column(db.Integer, db.ForeignKey("areas.id"), nullable=False)
    puesto_id = db.Column(db.Integer, db.ForeignKey("puestos.id"), nullable=False)
    turno_id = db.Column(db.Integer, db.ForeignKey("turnos.id"), nullable=False)

    # También lo guardamos en empleado para analíticas y filtros
    tipo_personal = db.Column(db.String(20), nullable=False, default="Empleado")  # "Sindicalizado" | "Empleado"

    area = db.relationship("Area")
    puesto = db.relationship("Puesto")
    turno = db.relationship("Turno")

class Accidente(db.Model):
    __tablename__ = "accidentes"
    id = db.Column(db.Integer, primary_key=True)

    titulo = db.Column(db.String(250), nullable=False)

    empleado_id = db.Column(db.Integer, db.ForeignKey("empleados.id"), nullable=False)
    empleado = db.relationship("Empleado")

    tipo_lesion_id = db.Column(db.Integer, db.ForeignKey("tipos_lesion.id"), nullable=False)
    tipo_lesion = db.relationship("TipoLesion")

    parte_cuerpo = db.Column(db.String(200), nullable=False)
    gravedad = db.Column(db.String(20), nullable=False)            # Leve | Moderada | Grave
    condicion_trabajo = db.Column(db.String(20), nullable=False)   # Seguro | Inseguro
    minutos_previos_trabajados = db.Column(db.Integer, nullable=False)

    detalles = db.Column(db.Text)
    acciones_correctivas = db.Column(db.Text)
    evidencia_filename = db.Column(db.String(255))

    fecha = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    creado_en = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    actualizado_en = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
