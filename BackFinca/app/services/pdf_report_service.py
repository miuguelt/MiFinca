
from fpdf import FPDF
from datetime import datetime
import io

class ICAReportPDF(FPDF):
    def __init__(self, finca_name, report_type):
        super().__init__()
        self.finca_name = finca_name
        self.report_type = report_type
        self.set_auto_page_break(auto=True, margin=15)

    def header(self):
        # Fondo decorativo en la cabecera
        self.set_fill_color(31, 107, 53)  # Verde institucional
        self.rect(0, 0, 210, 35, 'F')
        
        self.set_font('Helvetica', 'B', 22)
        self.set_text_color(255, 255, 255)
        self.cell(0, 15, '4VillaLuz - Gestión Ganadera', ln=True, align='L')
        
        self.set_font('Helvetica', 'B', 12)
        self.cell(0, 5, f'REPORTE REGULATORIO: {self.report_type.upper()}', ln=True, align='L')
        self.ln(5)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(128, 128, 128)
        self.cell(0, 10, f'Finca: {self.finca_name} | Página {self.page_no()} | Generado por DevBrain AI', align='C')

    def add_finca_info(self, finca_data):
        self.set_y(40)
        self.set_font('Helvetica', 'B', 14)
        self.set_text_color(31, 107, 53)
        self.cell(0, 10, 'Información de la Finca', ln=True)
        
        self.set_font('Helvetica', '', 10)
        self.set_text_color(0, 0, 0)
        
        # Grid de info
        info = [
            ('Nombre:', finca_data.get('name', 'N/A')),
            ('Ubicación:', finca_data.get('ubication', 'N/A')),
            ('Propietario:', finca_data.get('owner', 'N/A')),
            ('Fecha de Reporte:', datetime.now().strftime('%d/%m/%Y %H:%M')),
        ]
        
        for label, val in info:
            self.set_font('Helvetica', 'B', 10)
            self.cell(40, 7, label)
            self.set_font('Helvetica', '', 10)
            self.cell(0, 7, str(val), ln=True)
        self.ln(5)

    def draw_table(self, headers, data, col_widths):
        # Header de tabla
        self.set_fill_color(220, 230, 220)
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(0, 0, 0)
        
        for i, header in enumerate(headers):
            self.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
        self.ln()
        
        # Datos
        self.set_font('Helvetica', '', 8)
        fill = False
        for row in data:
            self.set_fill_color(245, 250, 245)
            # Verificar si cabe en la página
            if self.get_y() > 270:
                self.add_page()
                # Re-dibujar header de tabla
                self.set_fill_color(220, 230, 220)
                self.set_font('Helvetica', 'B', 9)
                for i, header in enumerate(headers):
                    self.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
                self.ln()
                self.set_font('Helvetica', '', 8)

            for i, header in enumerate(headers):
                val = str(row.get(header.lower().replace(' ', '_'), ''))
                # Truncar si es muy largo
                if len(val) > 25:
                    val = val[:22] + '...'
                self.cell(col_widths[i], 7, val, border=1, fill=fill)
            self.ln()
            fill = not fill

def generate_inventory_pdf(finca_name, finca_data, animals_data):
    pdf = ICAReportPDF(finca_name, 'Inventario de Ganado')
    pdf.add_page()
    pdf.add_finca_info(finca_data)
    
    headers = ['Numero Arete', 'Especie', 'Raza', 'Sexo', 'Edad Meses', 'Peso Kg', 'Estado']
    col_widths = [30, 25, 30, 25, 25, 25, 30]
    
    # Mapear datos a headers
    formatted_data = []
    for a in animals_data:
        formatted_data.append({
            'numero_arete': a.get('numero_arete', 'N/A'),
            'especie': a.get('especie', 'Bovino'),
            'raza': a.get('raza', 'N/A'),
            'sexo': a.get('sexo', 'N/A'),
            'edad_meses': a.get('edad_meses', 'N/A'),
            'peso_kg': a.get('peso_kg', 'N/A'),
            'estado': a.get('estado', 'N/A')
        })
    
    pdf.draw_table(headers, formatted_data, col_widths)
    return pdf.output()

def generate_movements_pdf(finca_name, finca_data, movements_data):
    pdf = ICAReportPDF(finca_name, 'Movimientos de Ganado')
    pdf.add_page()
    pdf.add_finca_info(finca_data)
    
    headers = ['Fecha', 'Tipo Movimiento', 'Numero Arete', 'Sexo', 'Detalle', 'Destino Origen']
    col_widths = [25, 35, 30, 20, 40, 40]
    
    pdf.draw_table(headers, movements_data, col_widths)
    return pdf.output()

def generate_health_pdf(finca_name, finca_data, health_data):
    pdf = ICAReportPDF(finca_name, 'Sanidad y Vacunación')
    pdf.add_page()
    pdf.add_finca_info(finca_data)
    
    headers = ['Fecha', 'Tipo Registro', 'Numero Arete', 'Producto', 'Dosis', 'Veterinario']
    col_widths = [25, 35, 30, 35, 25, 40]
    
    pdf.draw_table(headers, health_data, col_widths)
    return pdf.output()
