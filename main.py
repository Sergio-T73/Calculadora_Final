import flet as ft
from fpdf import FPDF
import datetime
from dateutil.relativedelta import relativedelta

def main(page: ft.Page):
    # ======================================================================================
    # CONFIGURACIÓN ESTÉTICA GLOBAL
    # ======================================================================================
    page.title = "Calculadora Laboral Pro - SG"
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.window_width = 400
    page.window_height = 800
    page.scroll = ft.ScrollMode.AUTO
    page.padding = 20
    page.bgcolor = "#cfd8dc" # Gris azulado con buena intensidad
    COLOR_BORDE = "#90a4ae" 

    # ======================================================================================
    # LÓGICA DE ACTUALIZACIÓN
    # ======================================================================================
    def actualizar_todo(e=None):
        try:
            inicio = datetime.datetime.strptime(ent_inicio.value, "%d/%m/%Y")
            fin = datetime.datetime.strptime(ent_fin.value, "%d/%m/%Y")
            
            if fin < inicio:
                lbl_anti_1.value = "¡ERROR DE FECHAS!"
                lbl_anti_1.color = "red"
                lbl_anti_2.value = "---"
                res_txt.value = "[ALERTA]: Fecha incorrecta."
                page.update()
                return

            diff = relativedelta(fin, inicio)
            anios_completos = diff.years
            lbl_anti_1.value = f"Antigüedad: {diff.years}a, {diff.months}m, {diff.days}d"
            lbl_anti_1.color = None
            lbl_anti_2.value = f"Total: {(diff.years * 12) + diff.months} meses y {diff.days} días"

            monto = float(ent_monto.value or 0)
            frec = seg_pago.value
            sd = monto/30 if frec=="Mensual" else monto/15 if frec=="Quincenal" else monto/7 if frec=="Semanal" else monto
            lbl_sd_calculado.value = f"Sueldo Diario: ${sd:,.2f}"

            sal_dev = float(ent_sal_devengados.value or 0)
            dias_año = (fin - datetime.datetime(fin.year, 1, 1)).days + 1
            agui_base = float(ent_agui_empresa.value or 15)
            monto_aguinaldo = sd * ((dias_año * agui_base) / 365)

            vac_dias = float(ent_vac_adeudo.value or 0)
            monto_vac = sd * vac_dias
            p_prima = float(ent_porc_prima.value or 25) / 100
            monto_p_vaca = monto_vac * p_prima

            motivo = combo_motivo.value
            chk_20_dias.disabled = (motivo == "Renuncia Voluntaria")
            if chk_20_dias.disabled: chk_20_dias.value = False

            monto_20_dias = (anios_completos * 20 * sd) if (chk_20_dias.value and motivo != "Renuncia Voluntaria") else 0
            monto_90 = sd * 90 if motivo == "Despido Injustificado" else 0

            smin = float(ent_smin.value or 315.04)
            base_prima = sd if sd < (smin * 2) else (smin * 2)
            dias_prima = anios_completos * 12
            
            if motivo == "Renuncia Voluntaria":
                monto_prima_anti = (dias_prima * base_prima) if anios_completos >= 15 else 0.0
            else:
                monto_prima_anti = dias_prima * base_prima

            total = sal_dev + monto_aguinaldo + monto_vac + monto_p_vaca + monto_90 + monto_prima_anti + monto_20_dias
            
            res_txt.value = (
                f"TIPO: {motivo.upper()}\n"
                f"{'='*30}\n"
                f"- Sal. Devengados: ${sal_dev:,.2f}\n"
                f"- Aguinaldo Prop:  ${monto_aguinaldo:,.2f}\n"
                f"- Vacaciones:      ${monto_vac:,.2f}\n"
                f"- Prima Vacacional: ${monto_p_vaca:,.2f}\n"
                f"- Ind. 90 días:    ${monto_90:,.2f}\n"
                f"- Ind. 20 días:    ${monto_20_dias:,.2f}\n"
                f"- Prima Antigüed.: ${monto_prima_anti:,.2f}\n"
                f"{'='*30}\n"
                f"TOTAL GLOBAL: ${total:,.2f}"
            )
            page.update()
        except:
            res_txt.value = "Esperando datos..."
            page.update()

    # ======================================================================================
    # GENERADOR DE PDF
    # ======================================================================================
    def generar_pdf(e):
        try:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", "B", 14)
            pdf.cell(0, 10, "Lic. Susana Garcia Garcia", ln=True)
            pdf.set_font("Arial", "", 11)
            texto = res_txt.value.replace("ó","o").replace("á","a").replace("í","i").replace("ú","u").replace("é","e").replace("ñ","n")
            for linea in texto.split('\n'):
                pdf.cell(0, 7, linea, ln=True)
            nombre = f"Reporte_SG_{datetime.datetime.now().strftime('%H%M%S')}.pdf"
            pdf.output(nombre)
            res_txt.value += f"\n\n[SISTEMA]: PDF '{nombre}' guardado."
            page.update()
        except Exception as ex:
            res_txt.value += f"\n\n[ERROR]: {str(ex)}"
            page.update()

    # ======================================================================================
    # COMPONENTES
    # ======================================================================================
    ent_inicio = ft.TextField(label="Fecha Ingreso (DD/MM/AAAA):", value="01/01/2023", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_fin = ft.TextField(label="Fecha Baja (DD/MM/AAAA):", value=datetime.datetime.now().strftime("%d/%m/%Y"), on_change=actualizar_todo, border_color=COLOR_BORDE)
    
    seg_pago = ft.Dropdown(label="Frecuencia de Pago", options=[ft.dropdown.Option("Mensual"), ft.dropdown.Option("Quincenal"), ft.dropdown.Option("Semanal"), ft.dropdown.Option("Diario")], value="Diario", border_color=COLOR_BORDE)
    seg_pago.on_change = actualizar_todo

    ent_monto = ft.TextField(label="Monto:", value="500", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_smin = ft.TextField(label="Salario Mínimo Oficial:", value="315.04", on_change=actualizar_todo, border_color=COLOR_BORDE)
    lbl_sd_calculado = ft.Text("Sueldo Diario: $0.00", weight="bold", color="green")

    combo_motivo = ft.Dropdown(label="3. MOTIVO DE SALIDA", options=[ft.dropdown.Option("Despido Injustificado"), ft.dropdown.Option("Despido Justificado"), ft.dropdown.Option("Renuncia Voluntaria")], value="Despido Injustificado", border_color=COLOR_BORDE)
    combo_motivo.on_change = actualizar_todo

    chk_20_dias = ft.Checkbox(label="Aplicar 20 días/año", value=False, on_change=actualizar_todo)
    lbl_anti_1 = ft.Text("---")
    lbl_anti_2 = ft.Text("---", weight="bold", color="orange")

    ent_agui_empresa = ft.TextField(label="Días Aguinaldo Empresa:", value="15", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_vac_adeudo = ft.TextField(label="Días Vac. Adeudo:", value="0", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_sal_devengados = ft.TextField(label="Salarios Devengados $:", value="0", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_porc_prima = ft.TextField(label="% Prima Vacacional:", value="25", on_change=actualizar_todo, border_color=COLOR_BORDE)

    res_txt = ft.TextField(multiline=True, read_only=True, min_lines=12, bgcolor="black", color="white", text_style=ft.TextStyle(font_family="Courier New"))

    # Botón configurado para máxima visibilidad
    btn_pdf = ft.ElevatedButton(
        "GENERAR REPORTE PDF", 
        icon="picture_as_pdf", 
        on_click=generar_pdf, 
        bgcolor="orange_900", 
        color="black",
        elevation=5,
        style=ft.ButtonStyle(text_style=ft.TextStyle(weight="bold"))
    )

    # ======================================================================================
    # CONSTRUCCIÓN DE LA PÁGINA (Botón de inicio eliminado)
    # ======================================================================================
    page.add(
        ft.Text("Liquidación Laboral Pro - SG", size=22, weight="bold"),
        ft.Divider(),
        
        ft.Text("1. PERIODO", weight="bold"),
        ent_inicio, ent_fin,
        ft.Divider(),
        
        ft.Text("2. BASE SALARIAL", weight="bold"),
        seg_pago, ent_monto, ent_smin, lbl_sd_calculado,
        ft.Divider(),
        
        ft.Text("3. MOTIVO Y ANTIGÜEDAD", weight="bold"),
        combo_motivo, chk_20_dias, lbl_anti_1, lbl_anti_2,
        ft.Divider(),
        
        ft.Text("4. CONCEPTOS VARIABLES", weight="bold"),
        ent_agui_empresa, ent_vac_adeudo, ent_sal_devengados, ent_porc_prima,
        ft.Divider(),
        
        ft.Text("5. RESULTADOS", weight="bold"),
        res_txt,
        
        # El botón ahora vive solo aquí abajo, bien centrado y visible
        ft.Container(
            content=btn_pdf, 
            padding=20, 
            alignment=ft.Alignment(0, 0)
        )
    )
    
    actualizar_todo()

ft.app(target=main)