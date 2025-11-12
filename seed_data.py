# seed_data.py
def seed_puestos_y_turnos(db, Puesto, Turno):
    """Inserta puestos (clasificados) y turnos si faltan."""
    sindicalizados = [
        "AYUDANTE GENERAL (MEZCLAS)","AYUDANTE GENERAL (PENTASIL)","AYUDANTE GENERAL (VÍA HÚMEDA)","AYUDANTE DE MEZCLAS",
        "ELECTRICISTA DE 2DA.","ENCARGADO DE MEZCLAS","FOGONERO","LIMPIEZA DE PLANTA","OPERADOR DE PENTASIL",
        "OPERARIO DE VIA HUMEDA","OPERADOR DE DIGESTORES","OPERADOR DE EVAPORADORES","SOBRESTANTE",
        "AYDTE. OPERADOR DE DIGESTORES","ELECTRICISTA DE 1ERA.","AYUDANTE DE MECÁNICO","AYUDANTE DE ELECTRICISTA",
        "MECÁNICO-SOLDADOR DE 2DA.","MECÁNICO-SOLDADOR DE 1ERA."
    ]
    empleados = [
        "MECANICO","PLANEACION EST. Y FINANZAS","DIRECTOR GENERAL","COORDINADOR DE COBRANZA","LOGISTICA DE INTENDENCIA",
        "SECRETARIA","CHOFER","AUX. DE LABORATORIO","AUXILIAR DE ALMACEN","MENSAJERO","COMPRAS",
        "COORDINADOR DE MANT. MECANICO","VICEPRESIDENTE NEG.INTERNALES.","AUXILIAR CONTABLE","COORDINADOR DE PROCESOS",
        "AUX. GERENCIA DE PLANTA","COORDINADOR FINANCIERO","JEFE DE PRODUCCION","COBRADOR-MENSAJERO","SOPORTE LOGISTICO",
        "INTENDENCIA","COBRADOR-MENSAJERO","OPERADOR DE PIPA","COORDINADOR DE ALMACEN","ASISTENTE DE ALMACEN",
        "JEFE DE MANTENIMIENTO","RECEPCIONISTA FACTURISTA","INGENIERO DE SERVICIO TECNICO","OPERADOR DE EQUIPO DE CARGA",
        "AUXILIAR ADMINISTRATIVO","SOPORTE ADMINISTRATIVO","ASISTENTE RECURSOS HUMANOS","AUXILIAR DE MECANICO","DETALLISTA",
        "GERENTE COMERCIAL","GERENTE DE PLANTA","TECNOLOGIA DE LA INFORMACION","AUXILIAR DE COMPRAS","SUPERVISOR DE PRODUCCION",
        "COORDINADOR TECNICO","SUPERVISORA TECNICA","VENDEDOR TÉCNICO","SUPERV. DE MANT. MEC. Y ELEC.","COORDINADOR DE PRODUCCION",
        "COORDINADORA RECURSOS HUMANOS","SUPERVISOR DE MANTENIMIENTO","AUXILIAR DE EMBARQUES","JEFE DE ALMACEN",
        "JEFE DE CONTROL DE CALIDAD","SUBCONTADOR","ASISTENTE ADMINISTRATIVO","AUXILIAR FINANCIERO","ENLACE OPERACIONAL",
        "CONTADOR GENERAL","ASISTENTE DE LA GCIA.COMERCIAL","AUXILIAR DE RECURSOS HUMANOS","TECNICO DE MANTENIMIENTO",
        "SOPORTE EN SISTEMAS"
    ]
    turnos = ["Matutino", "Vespertino", "Nocturno", "Mixto"]

    add_sind = 0
    for nombre in sindicalizados:
        if not Puesto.query.filter(Puesto.nombre.ilike(nombre)).first():
            db.session.add(Puesto(nombre=nombre, tipo_personal="Sindicalizado"))
            add_sind += 1

    add_emp = 0
    for nombre in empleados:
        if not Puesto.query.filter(Puesto.nombre.ilike(nombre)).first():
            db.session.add(Puesto(nombre=nombre, tipo_personal="Empleado"))
            add_emp += 1

    add_tur = 0
    for t in turnos:
        if not Turno.query.filter(Turno.nombre.ilike(t)).first():
            db.session.add(Turno(nombre=t))
            add_tur += 1

    db.session.commit()
    print(f"✅ seed_data: +{add_sind} sindicalizados, +{add_emp} empleados, +{add_tur} turnos")
