import flet as ft
from fpdf import FPDF
import datetime
from dateutil.relativedelta import relativedelta
# Importamos 'os' para manejar rutas de carpetas y archivos en el sistema
import os 
# Importamos 'sys' para detectar si estamos en Windows, Mac o Android
import sys 

def main(page: ft.Page):
    # ======================================================================================
    # CONFIGURACIÓN ESTÉTICA GLOBAL
    # ======================================================================================
    # Título de la ventana (visible en PC)
    page.title = "Calculadora Laboral Pro - SG"
    # Adopta el modo claro/oscuro del sistema
    page.theme_mode = ft.ThemeMode.SYSTEM
    # Dimensiones para emular la vista de un celular
    page.window_width = 400
    page.window_height = 800
    # Permite hacer scroll si el contenido sobrepasa la pantalla
    page.scroll = ft.ScrollMode.AUTO
    # Margen interior general
    page.padding = 20
    # Color de fondo general de la aplicación (Gris azulado)
    page.bgcolor = "#e8eef1" 
    # Color uniforme para los bordes de las cajas de texto
    COLOR_BORDE = "#90a4ae" 

    # ======================================================================================
    # LÓGICA DE ACTUALIZACIÓN MATEMÁTICA
    # ======================================================================================
    def actualizar_todo(e=None):
        try:
            # Convierte las fechas de texto a objetos "datetime" para poder restarlas
            inicio = datetime.datetime.strptime(ent_inicio.value, "%d/%m/%Y")
            fin = datetime.datetime.strptime(ent_fin.value, "%d/%m/%Y")
            
            # Validación: La fecha de fin no puede ser menor a la de inicio
            if fin < inicio:
                lbl_anti_1.value = "¡ERROR DE FECHAS!"
                lbl_anti_1.color = "red"
                lbl_anti_2.value = "---"
                res_txt.value = "[ALERTA]: Fecha incorrecta."
                page.update()
                return

            # Calcula la diferencia exacta en años, meses y días
            diff = relativedelta(fin, inicio)
            anios_completos = diff.years
            lbl_anti_1.value = f"Antigüedad: {diff.years}a, {diff.months}m, {diff.days}d"
            lbl_anti_1.color = None
            lbl_anti_2.value = f"Total: {(diff.years * 12) + diff.months} meses y {diff.days} días"

            # Conversión de texto a número para el salario ingresado
            monto = float(ent_monto.value or 0)
            frec = seg_pago.value
            # Normalización del salario a "Sueldo Diario" según la frecuencia elegida
            sd = monto/30 if frec=="Mensual" else monto/15 if frec=="Quincenal" else monto/7 if frec=="Semanal" else monto
            lbl_sd_calculado.value = f"Sueldo Diario: ${sd:,.2f}"

            # Recupera datos de los campos de texto o asigna '0' si están vacíos
            sal_dev = float(ent_sal_devengados.value or 0)
            
            # Calcula cuántos días han pasado desde el 1 de enero del año de despido
            dias_año = (fin - datetime.datetime(fin.year, 1, 1)).days + 1
            agui_base = float(ent_agui_empresa.value or 15)
            # Regla de 3 para el aguinaldo proporcional
            monto_aguinaldo = sd * ((dias_año * agui_base) / 365)

            # Cálculo de vacaciones y prima vacacional
            vac_dias = float(ent_vac_adeudo.value or 0)
            monto_vac = sd * vac_dias
            p_prima = float(ent_porc_prima.value or 25) / 100
            monto_p_vaca = monto_vac * p_prima

            # Lógica para los 20 días: Se desactiva si es renuncia voluntaria
            motivo = combo_motivo.value
            chk_20_dias.disabled = (motivo == "Renuncia Voluntaria")
            if chk_20_dias.disabled: chk_20_dias.value = False

            # Cálculos de indemnizaciones según el motivo de salida
            monto_20_dias = (anios_completos * 20 * sd) if (chk_20_dias.value and motivo != "Renuncia Voluntaria") else 0
            monto_90 = sd * 90 if motivo == "Despido Injustificado" else 0

            # Cálculo de la Prima de Antigüedad (Topada a 2 salarios mínimos)
            smin = float(ent_smin.value or 315.04)
            base_prima = sd if sd < (smin * 2) else (smin * 2)
            dias_prima = anios_completos * 12
            
            # Condicionante: En renuncia, solo se paga si tiene 15 años o más
            if motivo == "Renuncia Voluntaria":
                monto_prima_anti = (dias_prima * base_prima) if anios_completos >= 15 else 0.0
            else:
                monto_prima_anti = dias_prima * base_prima

            # Suma de todos los conceptos
            total = sal_dev + monto_aguinaldo + monto_vac + monto_p_vaca + monto_90 + monto_prima_anti + monto_20_dias
            
            # Formateo del ticket final en pantalla (Limpiaste los signos '=')
            res_txt.value = (
                f"TIPO: {motivo.upper()}\n"
                f"--------------------------\n"
                f"- Sal. Devengados: ${sal_dev:,.2f}\n"
                f"- Aguinaldo Prop:  ${monto_aguinaldo:,.2f}\n"
                f"- Vacaciones:      ${monto_vac:,.2f}\n"
                f"- Prima Vacacional: ${monto_p_vaca:,.2f}\n"
                f"- Ind. 90 días:    ${monto_90:,.2f}\n"
                f"- Ind. 20 días:    ${monto_20_dias:,.2f}\n"
                f"- Prima Antigüed.: ${monto_prima_anti:,.2f}\n"
                f"--------------------------\n"
                f"TOTAL GLOBAL: ${total:,.2f}"
            )
            # Refresca la interfaz con los nuevos valores
            page.update()
        except:
            # Mensaje por defecto si los datos están incompletos o mal formateados
            res_txt.value = "Esperando datos completos..."
            page.update()

    # ======================================================================================
    # GENERADOR DE PDF Y MANEJO DE ARCHIVOS
    # ======================================================================================
    def generar_pdf(e):
        try:
            # Inicia el documento PDF
            pdf = FPDF()
            pdf.add_page()
            
            # Configura fuente y título del reporte
            pdf.set_font("Arial", "B", 14)
            pdf.cell(0, 10, "Lic. Susana García García", ln=True)
            
            # Cambia a fuente normal para el cuerpo del texto
            pdf.set_font("Arial", "", 11)
            
            # Reemplaza acentos para evitar errores de codificación en FPDF
            texto = res_txt.value.replace("ó","o").replace("á","a").replace("í","i").replace("ú","u").replace("é","e").replace("ñ","n")
            
            # Imprime cada línea del resultado en el PDF
            for linea in texto.split('\n'):
                pdf.cell(0, 7, linea, ln=True)
                
            # Genera un nombre de archivo único usando la hora y segundos actuales
            nombre = f"Reporte_SG_{datetime.datetime.now().strftime('%H%M%S')}.pdf"
            
            # --- RUTINA PARA GUARDAR EN LA CARPETA PÚBLICA DEL CELULAR ---
            # Ruta estándar de Android para la carpeta "Descargas"
            ruta_android = "/storage/emulated/0/Download"
            
            # Verificamos si existe la carpeta de Android
            if os.path.exists(ruta_android):
                # Si existe, unimos la ruta de descargas con el nombre del archivo
                ruta_pdf = os.path.join(ruta_android, nombre)
            else:
                # Si no es Android (es Windows de prueba), lo guarda donde esté el archivo Python
                ruta_pdf = os.path.join(os.getcwd(), nombre)
            
            # Guarda físicamente el archivo PDF en la memoria
            pdf.output(ruta_pdf)
            
            # --- RUTINA PARA INTENTAR ABRIR EL ARCHIVO AUTOMÁTICAMENTE ---
            # Si estamos en Windows, usamos el comando nativo del sistema operativo
            if sys.platform == "win32":
                os.startfile(ruta_pdf)
            else:
                # Si estamos en Android, pedimos a la app que lance la URL local del archivo
                page.launch_url(f"file://{ruta_pdf}")
            
            # Avisamos en la pantalla negra que todo salió bien y mostramos dónde quedó guardado
            res_txt.value += f"\n\n[SISTEMA]: PDF guardado exitosamente en:\nDescargas / {nombre}"
            page.update()
            
        except Exception as ex:
            # Si falla (por ejemplo, si Android niega el permiso), avisamos el error
            res_txt.value += f"\n\n[ERROR AL GENERAR/GUARDAR]: {str(ex)}"
            page.update()

    # ======================================================================================
    # DECLARACIÓN DE COMPONENTES DE LA INTERFAZ
    # ======================================================================================
    # Campos de texto para las fechas con diseño estandarizado
    ent_inicio = ft.TextField(label="Fecha Ingreso (DD/MM/AAAA):", value="01/01/2023", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_fin = ft.TextField(label="Fecha Baja (DD/MM/AAAA):", value=datetime.datetime.now().strftime("%d/%m/%Y"), on_change=actualizar_todo, border_color=COLOR_BORDE)
    
    # Menú desplegable para seleccionar cada cuándo se paga
    seg_pago = ft.Dropdown(label="Frecuencia de Pago", options=[ft.dropdown.Option("Mensual"), ft.dropdown.Option("Quincenal"), ft.dropdown.Option("Semanal"), ft.dropdown.Option("Diario")], value="Diario", border_color=COLOR_BORDE)
    seg_pago.on_change = actualizar_todo

    # Campos monetarios
    ent_monto = ft.TextField(label="Monto:", value="500", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_smin = ft.TextField(label="Salario Mínimo Oficial:", value="315.04", on_change=actualizar_todo, border_color=COLOR_BORDE)
    
    # Etiqueta que muestra el sueldo diario calculado en tiempo real
    lbl_sd_calculado = ft.Text("Sueldo Diario: $0.00", weight="bold", color="green")

    # Menú para elegir si fue despido o renuncia
    combo_motivo = ft.Dropdown(label="3. MOTIVO DE SALIDA", options=[ft.dropdown.Option("Despido Injustificado"), ft.dropdown.Option("Despido Justificado"), ft.dropdown.Option("Renuncia Voluntaria")], value="Despido Injustificado", border_color=COLOR_BORDE)
    combo_motivo.on_change = actualizar_todo

    # Checkbox para añadir los 20 días por año, y etiquetas de resultados de antigüedad
    chk_20_dias = ft.Checkbox(label="Aplicar 20 días/año", value=False, on_change=actualizar_todo)
    lbl_anti_1 = ft.Text("---")
    lbl_anti_2 = ft.Text("---", weight="bold", color="orange")

    # Variables de prestaciones
    ent_agui_empresa = ft.TextField(label="Días Aguinaldo Empresa:", value="15", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_vac_adeudo = ft.TextField(label="Días Vac. Adeudo:", value="0", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_sal_devengados = ft.TextField(label="Salarios Devengados $:", value="0", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_porc_prima = ft.TextField(label="% Prima Vacacional:", value="25", on_change=actualizar_todo, border_color=COLOR_BORDE)

    # Pantalla negra tipo "consola" que muestra el ticket final
    res_txt = ft.TextField(multiline=True, read_only=True, min_lines=12, bgcolor="black", color="white", text_style=ft.TextStyle(font_family="Courier New"))

    # Botón principal para generar el PDF (naranja fuerte con letras azules)
    btn_pdf = ft.ElevatedButton(
        "GENERAR REPORTE PDF", 
        icon="picture_as_pdf", 
        on_click=generar_pdf, 
        bgcolor="orange_900", 
        color="blue",
        elevation=5, # Le da una ligera sombra al botón para que resalte
        style=ft.ButtonStyle(text_style=ft.TextStyle(weight="bold"))
    )

    # ======================================================================================
    # CONSTRUCCIÓN DE LA PÁGINA (Añadiendo todo a la pantalla)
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
        
        # Contenedor que centra el botón de PDF en la parte inferior
        ft.Container(
            content=btn_pdf, 
            padding=20, 
            alignment=ft.Alignment(0, 0)
        )
    )
    
    # Se ejecuta la función matemática una vez al inicio para llenar los campos iniciales
    actualizar_todo()

# Punto de entrada de la aplicación
ft.app(target=main)
