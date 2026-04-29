"""
Endpoints de exportación: Excel y PDF para reportes ganaderos.
Rutas: /api/v1/exports/...
"""
import io
from datetime import date, datetime

from flask import request, send_file
from flask_restx import Namespace, Resource
from flask_jwt_extended import jwt_required

exports_ns = Namespace('exports', description='📊 Exportación de reportes en Excel y PDF')


# ---------------------------------------------------------------------------
# Helpers Excel
# ---------------------------------------------------------------------------

def _make_workbook_response(wb, filename: str):
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=filename,
    )


def _style_header_row(ws, header_fill_hex='1F6B35'):
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    fill = PatternFill('solid', fgColor=header_fill_hex)
    font = Font(bold=True, color='FFFFFF')
    border_side = Side(style='thin', color='DDDDDD')
    border = Border(bottom=border_side)
    for cell in ws[1]:
        cell.fill = fill
        cell.font = font
        cell.alignment = Alignment(horizontal='center', vertical='center')
        cell.border = border


def _auto_width(ws, min_w=10, max_w=40):
    for col in ws.columns:
        w = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max(w + 2, min_w), max_w)


def _fmt_date(val):
    if val is None:
        return ''
    if isinstance(val, (date, datetime)):
        return val.strftime('%d/%m/%Y')
    return str(val)


def _fmt_enum(val):
    if val is None:
        return ''
    return val.value if hasattr(val, 'value') else str(val)


# ---------------------------------------------------------------------------
# Excel: Animales
# ---------------------------------------------------------------------------

@exports_ns.route('/animals.xlsx')
class ExportAnimals(Resource):
    @jwt_required()
    @exports_ns.doc('export_animals', params={
        'status': 'Vivo | Vendido | Muerto',
        'sex': 'Hembra | Macho',
        'breeds_id': 'ID de raza',
    })
    def get(self):
        """Exportar lista de animales a Excel."""
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font
        from app.models.animals import Animals, AnimalStatus, Sex

        filters = {}
        if v := request.args.get('status'):
            try:
                filters['status'] = AnimalStatus(v)
            except ValueError:
                pass
        if v := request.args.get('sex'):
            try:
                filters['sex'] = Sex(v)
            except ValueError:
                pass
        if v := request.args.get('breeds_id', type=int):
            filters['breeds_id'] = v

        query = Animals.query
        if filters:
            query = query.filter_by(**filters)
        animals = query.order_by(Animals.record).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Animales'

        headers = ['ID', 'Código', 'Sexo', 'Fecha Nacimiento', 'Edad (meses)',
                   'Peso (kg)', 'Estado', 'Raza', 'ID Padre', 'ID Madre', 'Registro']
        ws.append(headers)
        _style_header_row(ws)

        for a in animals:
            ws.append([
                a.id,
                a.record,
                _fmt_enum(a.sex),
                _fmt_date(a.birth_date),
                a.age_in_months,
                a.weight,
                _fmt_enum(a.status),
                a.breed.name if a.breed else '',
                a.father.record if a.father else '',
                a.mother.record if a.mother else '',
                _fmt_date(a.created_at),
            ])

        _auto_width(ws)
        fname = f"animales_{date.today().isoformat()}.xlsx"
        return _make_workbook_response(wb, fname)


# ---------------------------------------------------------------------------
# Excel: Vacunaciones
# ---------------------------------------------------------------------------

@exports_ns.route('/vaccinations.xlsx')
class ExportVaccinations(Resource):
    @jwt_required()
    @exports_ns.doc('export_vaccinations', params={
        'animal_id': 'Filtrar por animal ID',
        'from_date': 'Desde fecha (YYYY-MM-DD)',
        'to_date': 'Hasta fecha (YYYY-MM-DD)',
    })
    def get(self):
        """Exportar historial de vacunaciones a Excel."""
        from openpyxl import Workbook
        from sqlalchemy import and_
        from app.models.vaccinations import Vaccinations

        query = Vaccinations.query
        conditions = []
        if v := request.args.get('animal_id', type=int):
            conditions.append(Vaccinations.animal_id == v)
        if v := request.args.get('from_date'):
            try:
                conditions.append(Vaccinations.vaccination_date >= date.fromisoformat(v))
            except ValueError:
                pass
        if v := request.args.get('to_date'):
            try:
                conditions.append(Vaccinations.vaccination_date <= date.fromisoformat(v))
            except ValueError:
                pass
        if conditions:
            query = query.filter(and_(*conditions))
        vacs = query.order_by(Vaccinations.vaccination_date.desc()).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Vacunaciones'

        ws.append(['ID', 'Código Animal', 'Vacuna', 'Tipo Vacuna', 'Fecha', 'Instructor', 'Aprendiz'])
        _style_header_row(ws)

        for v in vacs:
            ws.append([
                v.id,
                v.animals.record if v.animals else '',
                v.vaccines.name if v.vaccines else '',
                _fmt_enum(v.vaccines.type) if v.vaccines else '',
                _fmt_date(v.vaccination_date),
                v.instructor.fullname if v.instructor else '',
                v.apprentice.fullname if v.apprentice else '',
            ])

        _auto_width(ws)
        fname = f"vacunaciones_{date.today().isoformat()}.xlsx"
        return _make_workbook_response(wb, fname)


# ---------------------------------------------------------------------------
# Excel: Inventario
# ---------------------------------------------------------------------------

@exports_ns.route('/inventory.xlsx')
class ExportInventory(Resource):
    @jwt_required()
    def get(self):
        """Exportar inventario de medicamentos y vacunas a Excel."""
        from openpyxl import Workbook
        from openpyxl.styles import PatternFill, Font
        from app.models.inventory import InventoryLot, ProductType

        lots = InventoryLot.query.order_by(InventoryLot.expiry_date).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Inventario'

        ws.append([
            'ID', 'Tipo', 'Producto', 'Lote', 'Stock Inicial',
            'Stock Actual', 'Unidad', 'Vencimiento', 'Días al vto.',
            'Proveedor', 'Costo Unit.', 'Stock Mínimo', 'Estado',
        ])
        _style_header_row(ws)

        red_fill = PatternFill('solid', fgColor='FFCCCC')
        amber_fill = PatternFill('solid', fgColor='FFF3CC')

        for lot in lots:
            row_idx = ws.max_row + 1
            estado = 'Vencido' if lot.is_expired else ('Stock bajo' if lot.is_low_stock else 'OK')
            ws.append([
                lot.id,
                _fmt_enum(lot.product_type),
                lot.product_name or '',
                lot.lot_number,
                lot.quantity,
                lot.current_quantity,
                lot.unit,
                _fmt_date(lot.expiry_date),
                lot.days_to_expiry,
                lot.supplier or '',
                lot.unit_cost,
                lot.min_stock,
                estado,
            ])
            if lot.is_expired:
                for cell in ws[row_idx]:
                    cell.fill = red_fill
            elif lot.is_low_stock or (lot.days_to_expiry is not None and lot.days_to_expiry <= 30):
                for cell in ws[row_idx]:
                    cell.fill = amber_fill

        _auto_width(ws)
        fname = f"inventario_{date.today().isoformat()}.xlsx"
        return _make_workbook_response(wb, fname)


# ---------------------------------------------------------------------------
# Excel: Reproducción
# ---------------------------------------------------------------------------

@exports_ns.route('/reproduction.xlsx')
class ExportReproduction(Resource):
    @jwt_required()
    @exports_ns.doc('export_reproduction', params={
        'animal_id': 'Filtrar por hembra ID',
        'event_type': 'Celo | Inseminacion | Diagnostico | Parto',
    })
    def get(self):
        """Exportar eventos reproductivos a Excel."""
        from openpyxl import Workbook
        from app.models.reproduction import ReproductiveEvent, EventType

        query = ReproductiveEvent.query
        if v := request.args.get('animal_id', type=int):
            query = query.filter_by(animal_id=v)
        if v := request.args.get('event_type'):
            try:
                query = query.filter_by(event_type=EventType(v))
            except ValueError:
                pass
        events = query.order_by(ReproductiveEvent.event_date.desc()).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Reproducción'

        ws.append([
            'ID', 'Hembra', 'Tipo Evento', 'Fecha', 'Macho',
            'Técnica', 'Resultado Diagnóstico', 'Fecha Parto Esperada',
            'Días al Parto', 'Crías Vivas', 'Crías Muertas', 'Complicaciones', 'Notas',
        ])
        _style_header_row(ws)

        for ev in events:
            ws.append([
                ev.id,
                ev.animal.record if ev.animal else '',
                _fmt_enum(ev.event_type),
                _fmt_date(ev.event_date),
                ev.sire.record if ev.sire else '',
                _fmt_enum(ev.technique),
                _fmt_enum(ev.diagnosis_result),
                _fmt_date(ev.expected_birth_date),
                ev.days_to_birth,
                ev.alive_count,
                ev.dead_count,
                'Sí' if ev.complications else ('No' if ev.complications is not None else ''),
                ev.notes or '',
            ])

        _auto_width(ws)
        fname = f"reproduccion_{date.today().isoformat()}.xlsx"
        return _make_workbook_response(wb, fname)


# ---------------------------------------------------------------------------
# PDF: Historial sanitario de un animal
# ---------------------------------------------------------------------------

@exports_ns.route('/animal/<int:animal_id>/health-report.pdf')
class ExportAnimalHealthPDF(Resource):
    @jwt_required()
    def get(self, animal_id):
        """Exportar historial sanitario completo de un animal a PDF."""
        from app.models.animals import Animals
        from app.models.treatments import Treatments
        from app.models.vaccinations import Vaccinations
        from app.models.animalDiseases import AnimalDiseases
        from app.models.control import Control

        animal = Animals.get_by_id(animal_id, include_relations=False)
        if not animal:
            from app.utils.response_handler import APIResponse
            return APIResponse.error('Animal no encontrado', status_code=404)

        controls = Control.query.filter_by(animal_id=animal_id)\
            .order_by(Control.checkup_date.desc()).all()
        vaccinations = Vaccinations.query.filter_by(animal_id=animal_id)\
            .order_by(Vaccinations.vaccination_date.desc()).all()
        treatments = Treatments.query.filter_by(animal_id=animal_id)\
            .order_by(Treatments.treatment_date.desc()).all()
        diseases = AnimalDiseases.query.filter_by(animal_id=animal_id)\
            .order_by(AnimalDiseases.diagnosis_date.desc()).all()

        pdf_bytes = _build_health_pdf(animal, controls, vaccinations, treatments, diseases)

        buf = io.BytesIO(pdf_bytes)
        fname = f"historial_{animal.record}_{date.today().isoformat()}.pdf"
        return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name=fname)


@exports_ns.route('/bulk-health-report.pdf')
class ExportBulkAnimalHealthPDF(Resource):
    """Exportar historial sanitario consolidado de múltiples animales."""

    @jwt_required()
    @exports_ns.doc('bulk_animal_health_pdf', params={
        'animal_ids': 'Lista de IDs separados por coma (ej: 1,2,3)'
    })
    def get(self):
        ids_str = request.args.get('animal_ids', '')
        if not ids_str:
            return {"message": "Debe proporcionar animal_ids"}, 400
        
        try:
            animal_ids = [int(i.strip()) for i in ids_str.split(',') if i.strip()]
        except ValueError:
            return {"message": "animal_ids debe ser una lista de enteros"}, 400

        pdf_bytes = _build_bulk_health_pdf(animal_ids)
        
        buf = io.BytesIO(pdf_bytes)
        fname = f"reporte_lote_{date.today().isoformat()}.pdf"
        return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name=fname)


def _build_bulk_health_pdf(animal_ids):
    from fpdf import FPDF
    from app.models.animals import Animals
    from app.models.control import Control
    from app.models.vaccinations import Vaccinations
    from app.models.treatments import Treatments
    from app.models.animalDiseases import AnimalDiseases

    class PDF(FPDF):
        def header(self):
            # Título principal solo en la primera página o cabecera reducida
            self.set_font('Helvetica', 'B', 15)
            self.set_text_color(31, 107, 53)
            self.cell(0, 10, 'FINCA VILLA LUZ - REPORTE DE LOTE SANITARIO', ln=True, align='C')
            self.set_font('Helvetica', 'I', 10)
            self.set_text_color(100)
            self.cell(0, 8, f'Generado el: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}', ln=True, align='C')
            self.ln(5)

        def footer(self):
            self.set_y(-15)
            self.set_font('Helvetica', 'I', 8)
            self.set_text_color(150)
            self.cell(0, 10, f'Página {self.page_no()}', align='C')

    pdf = PDF()
    pdf.set_auto_page_break(auto=True, margin=20)

    for a_id in animal_ids:
        animal = Animals.get_by_id(a_id)
        if not animal: continue

        pdf.add_page()
        
        controls = Control.query.filter_by(animal_id=a_id).order_by(Control.checkup_date.desc()).limit(10).all()
        vaccinations = Vaccinations.query.filter_by(animal_id=a_id).order_by(Vaccinations.vaccination_date.desc()).limit(10).all()
        treatments = Treatments.query.filter_by(animal_id=a_id).order_by(Treatments.treatment_date.desc()).limit(10).all()
        diseases = AnimalDiseases.query.filter_by(animal_id=a_id).order_by(AnimalDiseases.diagnosis_date.desc()).limit(10).all()

        # Separador Animal
        pdf.set_font('Helvetica', 'B', 14)
        pdf.set_fill_color(240, 245, 240)
        pdf.set_text_color(0)
        pdf.cell(0, 12, f' Ficha Sanitaria: {animal.record}', fill=True, ln=True)
        pdf.ln(2)

        # Grid de Info básica
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(30, 7, "Raza:")
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(60, 7, animal.breed.name if animal.breed else 'N/A')
        
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(30, 7, "Sexo:")
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(60, 7, animal.sex.value)
        pdf.ln()

        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(30, 7, "Peso:")
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(60, 7, f"{animal.weight} kg")
        
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(30, 7, "Edad:")
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(60, 7, f"{animal.age_in_months} meses")
        pdf.ln(10)

        # Tablas
        if controls:
            _add_compact_table(pdf, 'Últimos Controles de Salud', ['Fecha', 'Estado', 'Peso'], 
                              [[c.checkup_date.isoformat(), c.health_status.value, f"{c.weight} kg"] for c in controls])
        
        if vaccinations:
            _add_compact_table(pdf, 'Historial de Vacunación', ['Fecha', 'Vacuna', 'Dosis'], 
                              [[v.vaccination_date.isoformat(), v.vaccine.name if v.vaccine else 'N/A', v.dose] for v in vaccinations])

        if treatments:
             _add_compact_table(pdf, 'Tratamientos Médicos', ['Fecha', 'Medicina', 'Dosis'], 
                              [[t.treatment_date.isoformat(), t.medication.name if t.medication else 'N/A', t.dose] for t in treatments])

    return bytes(pdf.output())


def _add_compact_table(pdf, title, headers, rows):
    pdf.set_font('Helvetica', 'B', 11)
    pdf.set_text_color(31, 107, 53)
    pdf.cell(0, 8, title, ln=True)
    
    pdf.set_font('Helvetica', 'B', 9)
    pdf.set_fill_color(220, 230, 220)
    pdf.set_text_color(0)
    col_width = (pdf.w - 30) / len(headers)
    
    for h in headers:
        pdf.cell(col_width, 7, h, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font('Helvetica', '', 9)
    for row in rows:
        for val in row:
            pdf.cell(col_width, 6, str(val), border=1)
        pdf.ln()
    pdf.ln(4)


def _build_health_pdf(animal, controls, vaccinations, treatments, diseases):
    from fpdf import FPDF

    class PDF(FPDF):
        def header(self):
            self.set_font('Helvetica', 'B', 14)
            self.set_fill_color(31, 107, 53)
            self.set_text_color(255, 255, 255)
            self.cell(0, 10, '  Finca Villa Luz — Historial Sanitario', fill=True, new_x='LMARGIN', new_y='NEXT')
            self.ln(2)

        def footer(self):
            self.set_y(-15)
            self.set_font('Helvetica', 'I', 8)
            self.set_text_color(128)
            self.cell(0, 10, f'Página {self.page_no()} — Generado el {date.today().strftime("%d/%m/%Y")}', align='C')

    pdf = PDF()
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    pdf.set_margins(15, 15, 15)

    # ---- Animal info card ----
    pdf.set_font('Helvetica', 'B', 12)
    pdf.set_fill_color(235, 245, 235)
    pdf.set_text_color(0)
    pdf.cell(0, 8, 'Información del Animal', fill=True, new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Helvetica', '', 10)
    pdf.ln(1)

    info_pairs = [
        ('Código', animal.record),
        ('Sexo', _fmt_enum(animal.sex)),
        ('Nacimiento', _fmt_date(animal.birth_date)),
        ('Edad', f"{animal.age_in_months} meses" if animal.age_in_months else '—'),
        ('Peso', f"{animal.weight} kg"),
        ('Estado', _fmt_enum(animal.status)),
        ('Raza', animal.breed.name if animal.breed else '—'),
    ]
    col_w = 87
    for i, (label, value) in enumerate(info_pairs):
        if i % 2 == 0:
            pdf.set_x(15)
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(30, 7, label + ':')
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(col_w - 30, 7, str(value))
        if i % 2 == 1:
            pdf.ln()
    if len(info_pairs) % 2 == 1:
        pdf.ln()
    pdf.ln(4)

    # ---- Section helper ----
    def section(title, rows, col_headers, col_widths):
        pdf.set_font('Helvetica', 'B', 11)
        pdf.set_fill_color(31, 107, 53)
        pdf.set_text_color(255, 255, 255)
        pdf.cell(0, 8, f'  {title} ({len(rows)} registros)', fill=True, new_x='LMARGIN', new_y='NEXT')
        pdf.set_text_color(0)

        if not rows:
            pdf.set_font('Helvetica', 'I', 9)
            pdf.set_text_color(120)
            pdf.cell(0, 7, '  Sin registros.', new_x='LMARGIN', new_y='NEXT')
            pdf.set_text_color(0)
            pdf.ln(3)
            return

        # Header row
        pdf.set_font('Helvetica', 'B', 9)
        pdf.set_fill_color(220, 240, 220)
        for h, w in zip(col_headers, col_widths):
            pdf.cell(w, 7, h, border=1, fill=True, align='C')
        pdf.ln()

        # Data rows
        pdf.set_font('Helvetica', '', 9)
        for idx, row in enumerate(rows):
            fill = idx % 2 == 0
            pdf.set_fill_color(248, 252, 248)
            for val, w in zip(row, col_widths):
                pdf.cell(w, 6, str(val), border='B', fill=fill)
            pdf.ln()
        pdf.ln(4)

    # ---- Controls ----
    section(
        'Controles Veterinarios',
        [[_fmt_date(c.checkup_date), _fmt_enum(c.health_status),
          f"{c.weight} kg" if c.weight else '—',
          f"{c.height} cm" if c.height else '—',
          (c.description or '')[:50]] for c in controls],
        ['Fecha', 'Estado', 'Peso', 'Talla', 'Observaciones'],
        [30, 28, 22, 22, 78],
    )

    # ---- Vaccinations ----
    section(
        'Vacunaciones',
        [[_fmt_date(v.vaccination_date),
          v.vaccines.name if v.vaccines else '—',
          _fmt_enum(v.vaccines.type) if v.vaccines else '—',
          v.instructor.fullname if v.instructor else '—'] for v in vaccinations],
        ['Fecha', 'Vacuna', 'Tipo', 'Instructor'],
        [30, 60, 35, 55],
    )

    # ---- Treatments ----
    section(
        'Tratamientos',
        [[_fmt_date(t.treatment_date),
          (t.description or '')[:35],
          t.frequency or '—',
          t.dosis or '—',
          (t.observations or '')[:30]] for t in treatments],
        ['Fecha', 'Descripción', 'Frecuencia', 'Dosis', 'Observaciones'],
        [25, 55, 30, 30, 40],
    )

    # ---- Diseases ----
    section(
        'Diagnósticos / Enfermedades',
        [[_fmt_date(d.diagnosis_date),
          d.disease.name if d.disease else '—',
          d.status or '—',
          (d.notes or '')[:50]] for d in diseases],
        ['Fecha', 'Enfermedad', 'Estado', 'Notas'],
        [30, 50, 25, 75],
    )

    return bytes(pdf.output())
# ---------------------------------------------------------------------------
# Excel: Producción de Leche
# ---------------------------------------------------------------------------

@exports_ns.route('/milk_production.xlsx')
class ExportMilkProduction(Resource):
    @jwt_required()
    @exports_ns.doc('export_milk_production', params={
        'animal_id': 'ID de animal',
        'from_date': 'Desde (YYYY-MM-DD)',
        'to_date': 'Hasta (YYYY-MM-DD)',
    })
    def get(self):
        """Exportar registros de producción de leche a Excel."""
        from openpyxl import Workbook
        from app.models.milk_production import MilkProduction
        from app.utils.tenant_context import apply_tenant_filter

        query = MilkProduction.query
        query = apply_tenant_filter(query, MilkProduction)
        
        if v := request.args.get('animal_id', type=int):
            query = query.filter_by(animal_id=v)
        if v := request.args.get('from_date'):
            try: query = query.filter(MilkProduction.date >= date.fromisoformat(v))
            except: pass
        if v := request.args.get('to_date'):
            try: query = query.filter(MilkProduction.date <= date.fromisoformat(v))
            except: pass
            
        records = query.order_by(MilkProduction.date.desc()).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Produccion_Leche'

        ws.append(['ID', 'Fecha', 'Animal', 'Litros', 'Sesión', 'Grasa %', 'Proteína %', 'Cél. Somáticas', 'Notas'])
        _style_header_row(ws)

        for r in records:
            ws.append([
                r.id,
                _fmt_date(r.date),
                r.animals.record if hasattr(r, 'animals') and r.animals else (r.animal_id),
                r.liters,
                _fmt_enum(r.session),
                r.fat_percentage,
                r.protein_percentage,
                r.somatic_cells,
                r.notes or ''
            ])

        _auto_width(ws)
        fname = f"produccion_leche_{date.today().isoformat()}.xlsx"
        return _make_workbook_response(wb, fname)


# ---------------------------------------------------------------------------
# Excel: Finanzas
# ---------------------------------------------------------------------------

@exports_ns.route('/financials.xlsx')
class ExportFinancials(Resource):
    @jwt_required()
    @exports_ns.doc('export_financials', params={
        'type': 'Ingreso | Gasto',
        'category': 'Venta de Leche | Medicamentos | etc',
    })
    def get(self):
        """Exportar transacciones financieras a Excel."""
        from openpyxl import Workbook
        from app.models.financial import Transaction
        from app.utils.tenant_context import apply_tenant_filter

        query = Transaction.query
        query = apply_tenant_filter(query, Transaction)
        
        if v := request.args.get('type'):
            query = query.filter(Transaction.transaction_type == v)
        if v := request.args.get('category'):
            query = query.filter(Transaction.category == v)
            
        txs = query.order_by(Transaction.date.desc()).all()

        wb = Workbook()
        ws = wb.active
        ws.title = 'Finanzas'

        ws.append(['ID', 'Fecha', 'Tipo', 'Categoría', 'Monto', 'Animal', 'Descripción'])
        _style_header_row(ws)

        for t in txs:
            ws.append([
                t.id,
                _fmt_date(t.date),
                _fmt_enum(t.transaction_type),
                _fmt_enum(t.category),
                t.amount,
                t.animal.record if t.animal else 'General',
                t.description or ''
            ])

        _auto_width(ws)
        fname = f"finanzas_{date.today().isoformat()}.xlsx"
        return _make_workbook_response(wb, fname)


# ---------------------------------------------------------------------------
# PDF: Reporte Financiero
# ---------------------------------------------------------------------------

@exports_ns.route('/financial-report.pdf')
class ExportFinancialPDF(Resource):
    @jwt_required()
    def get(self):
        """Generar reporte financiero detallado en PDF."""
        from app.models.financial import Transaction, TransactionType
        from app.utils.tenant_context import apply_tenant_filter
        from app.utils.tenant_context import get_current_finca_id
        from app.models.finca import Finca

        finca_id = get_current_finca_id()
        finca = Finca.query.get(finca_id)
        
        txs = apply_tenant_filter(Transaction.query, Transaction).order_by(Transaction.date.desc()).all()
        
        income = sum([t.amount for t in txs if t.transaction_type == TransactionType.Income])
        expenses = sum([t.amount for t in txs if t.transaction_type == TransactionType.Expense])
        
        pdf_bytes = _build_financial_pdf(finca, txs, income, expenses)
        
        buf = io.BytesIO(pdf_bytes)
        return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name=f"reporte_financiero_{finca.name}.pdf")


def _build_financial_pdf(finca, txs, total_income, total_expenses):
    from fpdf import FPDF
    
    class PDF(FPDF):
        def header(self):
            self.set_font('Helvetica', 'B', 16)
            self.set_text_color(31, 107, 53)
            self.cell(0, 10, f'REPORTE FINANCIERO - {finca.name.upper()}', ln=True, align='C')
            self.set_font('Helvetica', 'I', 10)
            self.set_text_color(100)
            self.cell(0, 8, f'Generado el: {datetime.now().strftime("%d/%m/%Y %H:%M")}', ln=True, align='C')
            self.ln(10)

    pdf = PDF()
    pdf.add_page()
    
    # Resumen Ejecutivo
    pdf.set_font('Helvetica', 'B', 14)
    pdf.cell(0, 10, 'Resumen de Balance', ln=True)
    pdf.set_font('Helvetica', '', 12)
    
    pdf.set_text_color(0, 100, 0)
    pdf.cell(100, 8, f'Total Ingresos: ${total_income:,.2f}')
    pdf.ln()
    pdf.set_text_color(150, 0, 0)
    pdf.cell(100, 8, f'Total Gastos: ${total_expenses:,.2f}')
    pdf.ln()
    pdf.set_font('Helvetica', 'B', 12)
    balance = total_income - total_expenses
    pdf.set_text_color(0 if balance >= 0 else 150, 0, 0)
    pdf.cell(100, 10, f'BALANCE NETO: ${balance:,.2f}', border='T')
    pdf.ln(15)
    
    # Tabla de Transacciones
    pdf.set_text_color(0)
    pdf.set_font('Helvetica', 'B', 12)
    pdf.cell(0, 10, 'Detalle de Movimientos', ln=True)
    
    headers = ['Fecha', 'Tipo', 'Categoría', 'Monto']
    col_widths = [30, 30, 70, 60]
    
    pdf.set_font('Helvetica', 'B', 10)
    pdf.set_fill_color(220, 240, 220)
    for h, w in zip(headers, col_widths):
        pdf.cell(w, 8, h, border=1, fill=True, align='C')
    pdf.ln()
    
    pdf.set_font('Helvetica', '', 9)
    for t in txs:
        pdf.cell(30, 7, _fmt_date(t.date), border=1)
        pdf.cell(30, 7, _fmt_enum(t.transaction_type), border=1)
        pdf.cell(70, 7, _fmt_enum(t.category), border=1)
        pdf.cell(60, 7, f"${t.amount:,.2f}", border=1, align='R')
        pdf.ln()
        
    return bytes(pdf.output())
