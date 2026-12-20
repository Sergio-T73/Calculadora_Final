import flet as ft
from fpdf import FPDF
import datetime
from dateutil.relativedelta import relativedelta
import os
import sys

# ======================================================================================
# CONFIGURACIÓN ANUAL (VARIABLES GLOBALES)
# ======================================================================================
# Aquí defines el salario mínimo oficial. Al cambiarlo aquí, actualizará automáticamente
# la interfaz y los cálculos matemáticos de toda la aplicación. ¡Ideal para 2027!
SALARIO_MINIMO_ACTUAL = 348.12


def main(page: ft.Page):
    # ======================================================================================
    # CONFIGURACIÓN ESTÉTICA GLOBAL DE LA PÁGINA
    # Aquí definimos cómo se verá la "ventana" de nuestra aplicación.
    # ======================================================================================
    page.title = "Calculadora Laboral Pro - YS"  # Título de la app.
    page.theme_mode = ft.ThemeMode.SYSTEM  # Se adapta si el celular está en modo oscuro o claro.
    page.window_width = 400  # Ancho base.
    page.window_height = 800  # Alto base.
    page.scroll = ft.ScrollMode.AUTO  # Permite deslizar hacia abajo si no cabe en pantalla.
    page.padding = 20  # Da un margen en las orillas para que no se vea amontonado.
    page.bgcolor = "#e8eef1"  # Color gris/azul clarito de fondo.
    COLOR_BORDE = "#90a4ae"  # Color uniforme para los bordes de las cajitas de texto.

    # ======================================================================================
    # [NUEVO] MEMORIA DEL ÚLTIMO PDF GENERADO
    # Usamos un diccionario llamado 'estado_pdf' para guardar temporalmente la ruta y el
    # nombre del último PDF que creó el usuario. Así, cuando presione el botón nuevo
    # "COMPARTIR / ABRIR PDF", el programa sabrá exactamente qué archivo debe usar.
    # ======================================================================================
    estado_pdf = {
        "ruta": None,    # Aquí se guardará algo como: /storage/emulated/0/Download/Reporte_YS_123045.pdf
        "nombre": None,  # Aquí se guardará solo el nombre: Reporte_YS_123045.pdf
    }

    # ======================================================================================
    # [NUEVO] FUNCIÓN AUXILIAR: MOSTRAR AVISOS CORTOS (SNACKBAR)
    # Muestra una barrita temporal en la parte de abajo de la pantalla (como un mensaje
    # emergente rápido de Android). La protegemos con 'try/except' para que, si alguna
    # versión de Flet cambia la forma de mostrar avisos, la app jamás se cierre con error.
    # ======================================================================================
    def mostrar_aviso(mensaje: str):
        try:
            # Creamos la barrita con el texto que queramos mostrar.
            snack = ft.SnackBar(content=ft.Text(mensaje))
            # La agregamos a la capa flotante (overlay) de la página.
            page.overlay.append(snack)
            # La encendemos para que aparezca.
            snack.open = True
            # Refrescamos la pantalla.
            page.update()
        except Exception:
            # Respaldo seguro: si SnackBar llegara a fallar, escribimos el aviso en la caja negra.
            res_txt.value += f"\n[AVISO]: {mensaje}"
            page.update()

    # ======================================================================================
    # LÓGICA MATEMÁTICA Y ACTUALIZACIÓN EN TIEMPO REAL
    # Esta función hace toda la magia. Se dispara sola cada vez que escribes algo en la app.
    # ======================================================================================
    def actualizar_todo(e=None):
        try:
            # 1. Convierte el texto que el usuario escribe (DD/MM/AAAA) en un formato de "Tiempo" real de Python.
            inicio = datetime.datetime.strptime(ent_inicio.value, "%d/%m/%Y")
            fin = datetime.datetime.strptime(ent_fin.value, "%d/%m/%Y")

            # 2. Control de seguridad: Evita que la fecha de baja sea anterior a la de ingreso.
            if fin < inicio:
                lbl_anti_1.value = "¡ERROR DE FECHAS!"
                lbl_anti_1.color = "red"
                lbl_anti_2.value = "---"
                res_txt.value = "[ALERTA]: Fecha incorrecta."
                page.update()  # Refresca la pantalla para mostrar la alerta roja.
                return  # Corta la función aquí, no calcula nada más si las fechas están mal.

            # 3. Cálculo de antigüedad exacta usando la librería relativedelta.
            diff = relativedelta(fin, inicio)
            anios_completos = diff.years
            lbl_anti_1.value = f"Antigüedad: {diff.years}a, {diff.months}m, {diff.days}d"
            lbl_anti_1.color = None
            lbl_anti_2.value = f"Total: {(diff.years * 12) + diff.months} meses y {diff.days} días"

            # 4. Cálculo del sueldo diario con base en si le pagan semanal, quincenal, etc.
            monto = float(ent_monto.value or 0)  # Si la cajita está vacía, asume 0 para no causar un error (crashear).
            frec = seg_pago.value
            sd = monto / 30 if frec == "Mensual" else monto / 15 if frec == "Quincenal" else monto / 7 if frec == "Semanal" else monto
            lbl_sd_calculado.value = f"Sueldo Diario: ${sd:,.2f}"

            # 5. Cálculos proporcionales (Salarios devengados, Aguinaldo, Vacaciones).
            sal_dev = float(ent_sal_devengados.value or 0)
            dias_año = (fin - datetime.datetime(fin.year, 1, 1)).days + 1  # Extrae el día del año del 1 al 365.
            agui_base = float(ent_agui_empresa.value or 15)
            monto_aguinaldo = sd * ((dias_año * agui_base) / 365)  # Regla de 3 para el aguinaldo proporcional.

            vac_dias = float(ent_vac_adeudo.value or 0)
            monto_vac = sd * vac_dias
            p_prima = float(ent_porc_prima.value or 25) / 100
            monto_p_vaca = monto_vac * p_prima

            # 6. Reglas e indemnizaciones según el Motivo de Salida.
            motivo = combo_motivo.value
            chk_20_dias.disabled = (motivo == "Renuncia Voluntaria")  # Bloquea la casilla de 20 días si es renuncia.
            if chk_20_dias.disabled:
                chk_20_dias.value = False  # Apaga la palomita por fuerza mayor.

            # Asignación de montos legales (20 días y 90 días).
            monto_20_dias = (anios_completos * 20 * sd) if (chk_20_dias.value and motivo != "Renuncia Voluntaria") else 0
            monto_90 = sd * 90 if motivo == "Despido Injustificado" else 0

            # 7. Cálculo de Prima de Antigüedad topada a 2 Salarios Mínimos.
            smin = float(ent_smin.value or SALARIO_MINIMO_ACTUAL)  # Usa la variable global si por error borran la caja.
            base_prima = sd if sd < (smin * 2) else (smin * 2)  # Tope de Ley.
            dias_prima = anios_completos * 12

            # En renuncia voluntaria, se pagan los 12 días solo si tiene 15 años o más.
            if motivo == "Renuncia Voluntaria":
                monto_prima_anti = (dias_prima * base_prima) if anios_completos >= 15 else 0.0
            else:
                monto_prima_anti = dias_prima * base_prima

            # 8. Extrae el Concepto Extra (Ej: Fondo de Ahorro).
            otras_concepto = ent_otras_percep_concepto.value if ent_otras_percep_concepto.value.strip() else "Fondo de Ahorro"
            try:
                otras_monto = float(ent_otras_percep_monto.value or 0)
            except ValueError:
                otras_monto = 0.0  # Si el usuario pone letras en la caja de dinero, lo convierte a 0 limpio.

            # 9. Suma Final.
            total = sal_dev + monto_aguinaldo + monto_vac + monto_p_vaca + monto_90 + monto_prima_anti + monto_20_dias + otras_monto

            # 10. Formato del "Ticket" visual en la caja negra.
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
                f"- {otras_concepto}: ${otras_monto:,.2f}\n"
                f"--------------------------\n"
                f"TOTAL GLOBAL: ${total:,.2f}"
            )
            page.update()  # Ordena a la pantalla que aplique todos los cambios calculados.

        except Exception:
            # Si el usuario está borrando una caja y se queda vacía momentáneamente, muestra esto en lugar de cerrarse.
            res_txt.value = "Esperando datos completos..."
            page.update()

    # ======================================================================================
    # GENERADOR DE REPORTES PDF
    # Esta sección ensambla pieza por pieza el documento físico que se guarda en el celular.
    # ======================================================================================
    def generar_pdf(e):
        try:
            pdf = FPDF()  # Inicia el creador de PDF
            pdf.add_page()  # Crea la primera hoja blanca

            # --- SECCIÓN DE ENCABEZADO ---
            pdf.set_font("Arial", "B", 14)  # B = Bold (Negrita), Tamaño 14.
            pdf.cell(0, 8, "Lic. Yonovhan Sael Rodríguez García", ln=True)  # ln=True significa: al terminar de escribir, salta un renglón.

            pdf.set_font("Arial", "", 12)  # Formato normal (sin negritas), Tamaño 12.
            pdf.cell(0, 5, "Cel: 386-100-1220", ln=True)

            pdf.ln(3)  # ln() sin texto inserta otro espacio vertical vacío decorativo.

            # Ciudad agregada.
            pdf.cell(0, 5, "Guadalajara, Jalisco. México", ln=True)

            # Captura la fecha y hora exacta del sistema en ese segundo.
            fecha_hora_actual = datetime.datetime.now().strftime("%d/%m/%Y a las %H:%M:%S")
            pdf.cell(0, 5, f"Generado el: {fecha_hora_actual}", ln=True)

            pdf.ln(3)  # ln() sin texto inserta un espacio vertical vacío decorativo.
            pdf.ln(3)  # ln() sin texto inserta otro espacio vertical vacío decorativo.

            # --- SECCIÓN DE DATOS SALARIALES ---
            pdf.set_font("Arial", "B", 11)
            texto_sd = lbl_sd_calculado.value.replace("Sueldo Diario", "Ultimo Salario Base Diario")
            pdf.cell(0, 7, texto_sd, ln=True)
            pdf.ln(3)  # ln() sin texto inserta otro espacio vertical vacío decorativo.

            # --- SECCIÓN DE RESULTADOS ---
            pdf.set_font("Arial", "", 11)
            # FPDF original tiene problemas con letras con acentos; esta línea las convierte a letras sin acento.
            texto = (
                res_txt.value
                .replace("ó", "o").replace("á", "a").replace("í", "i")
                .replace("ú", "u").replace("é", "e").replace("ñ", "n")
            )

            # Corta el texto de resultados renglón por renglón y los va pegando en el PDF secuencialmente.
            for linea in texto.split('\n'):
                pdf.cell(0, 7, linea, ln=True)

            # Construye un nombre único usando la hora y los segundos para no sobreescribir otros PDFs.
            nombre = f"Reporte_YS_{datetime.datetime.now().strftime('%H%M%S')}.pdf"

            # Configuración de rutas (Carpetas) donde se guardará.
            ruta_android = "/storage/emulated/0/Download"  # Carpeta de "Descargas" de Android.

            if os.path.exists(ruta_android):
                ruta_pdf = os.path.join(ruta_android, nombre)  # Si existe la carpeta de Android, guárdalo ahí.
            else:
                ruta_pdf = os.path.join(os.getcwd(), nombre)  # Si está en PC, guárdalo en la carpeta del proyecto.

            pdf.output(ruta_pdf)  # Comando final que ensambla físicamente el documento.

            # [NUEVO] Guardamos la ruta y el nombre en nuestra memoria 'estado_pdf'
            # y encendemos (habilitamos) el botón de compartir.
            estado_pdf["ruta"] = ruta_pdf
            estado_pdf["nombre"] = nombre
            btn_compartir.disabled = False

            # En Windows abre el PDF automático; en Android evitamos page.launch_url
            # porque Flet 1.x ya no expone ese atributo en Page y lanzaba excepción.
            if sys.platform == "win32":
                os.startfile(ruta_pdf)  # Abrir en Windows.
                mensaje_extra = ""
            else:
                mensaje_extra = "\nYa puedes pulsar 'COMPARTIR / ABRIR PDF'."

            # Confirmación de éxito en la caja negra.
            res_txt.value += f"\n\n[SISTEMA]: PDF guardado exitosamente en:\nDescargas / {nombre}{mensaje_extra}"
            page.update()

        except Exception as ex:
            res_txt.value += f"\n\n[ERROR AL GENERAR/GUARDAR]: {str(ex)}"
            page.update()

    # ======================================================================================
    # [NUEVO] FUNCIÓN: COMPARTIR O ABRIR EL ÚLTIMO PDF GENERADO
    # Esta función se ejecuta al presionar el nuevo botón "COMPARTIR / ABRIR PDF".
    # ======================================================================================
    # ======================================================================================
    # FUNCIÓN: COMPARTIR O ABRIR EL ÚLTIMO PDF GENERADO (CON INTENTO DE FT.SHARE)
    # ======================================================================================
    # ======================================================================================
    # COMPARTIR / ABRIR PDF (USANDO FT.SHARE + FT.SHAREFILE EN MODO ASÍNCRONO)
    # Como el diagnóstico confirmó que 'Share' y 'ShareFile' sí existen en tu APK,
    # usamos 'async def' y 'await' para darle tiempo a Android de abrir el menú.
    # ======================================================================================
    async def compartir_o_abrir_pdf(e):
        # Recuperamos la ruta y el nombre del último PDF guardado.
        ruta = estado_pdf["ruta"]
        nombre = estado_pdf["nombre"]

        # 1. Validamos que exista el archivo antes de intentar compartirlo.
        if not ruta or not os.path.exists(ruta):
            mostrar_aviso("Primero genera un reporte PDF.")
            return

        # 2. En Windows abrimos el PDF directo con el visor predeterminado.
        if sys.platform == "win32":
            try:
                os.startfile(ruta)
                return
            except Exception as ex:
                res_txt.value += f"\n\n[ERROR WINDOWS]: {ex}"
                page.update()
                return

        # 3. En Android: creamos el servicio Share y enviamos el archivo con 'await'.
        try:
            servicio_share = ft.Share()

            # Intentamos construir ShareFile (algunas versiones aceptan la ruta directa
            # y otras por nombre de parámetro 'path='; por eso ponemos un respaldo).
            try:
                archivo = ft.ShareFile(ruta)
            except TypeError:
                archivo = ft.ShareFile(path=ruta)

            # Llamamos a share_files esperando la respuesta de Android.
            # Si en tu build el método se llama distinto, el 'except' evitará que se cierre.
            if hasattr(servicio_share, "share_files"):
                await servicio_share.share_files(
                    files=[archivo],
                    title=f"Compartir {nombre}",
                    text=f"Reporte de liquidación: {nombre}",
                )
            elif hasattr(servicio_share, "share"):
                await servicio_share.share(
                    files=[archivo],
                    subject=f"Compartir {nombre}",
                    text=f"Reporte de liquidación: {nombre}",
                )
            else:
                raise AttributeError("Share no expone share_files ni share en este build.")

            mostrar_aviso(f"Menú de compartir abierto para {nombre}.")
            return

        except Exception as ex:
            # Respaldo seguro: si Android bloquea la ruta /storage/emulated/0/Download
            # para compartir directo (algo muy común en Android moderno), te avisamos aquí.
            res_txt.value += (
                f"\n\n[AVISO COMPARTIR]: {ex}\n"
                f"Archivo guardado en Descargas / {nombre}"
            )
            page.update()
            mostrar_aviso("No se pudo abrir el menú nativo; revisa Descargas.")
 
    # ======================================================================================
    # DECLARACIÓN DE COMPONENTES DE LA INTERFAZ
    # Aquí se "dibujan" en la memoria todas las cajitas, listas y textos.
    # ======================================================================================
    ent_inicio = ft.TextField(label="Fecha Ingreso (DD/MM/AAAA):", value="01/01/2023", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_fin = ft.TextField(label="Fecha Baja (DD/MM/AAAA):", value=datetime.datetime.now().strftime("%d/%m/%Y"), on_change=actualizar_todo, border_color=COLOR_BORDE)

    seg_pago = ft.Dropdown(label="Frecuencia de Pago", options=[ft.dropdown.Option("Mensual"), ft.dropdown.Option("Quincenal"), ft.dropdown.Option("Semanal"), ft.dropdown.Option("Diario")], value="Diario", border_color=COLOR_BORDE)
    seg_pago.on_change = actualizar_todo

    ent_monto = ft.TextField(label="Monto:", value="500", on_change=actualizar_todo, border_color=COLOR_BORDE)

    # Inyectamos el valor de nuestra variable global directamente aquí adentro (str convierte el número a texto).
    ent_smin = ft.TextField(label="Salario Mínimo Oficial:", value=str(SALARIO_MINIMO_ACTUAL), on_change=actualizar_todo, border_color=COLOR_BORDE)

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

    ent_otras_percep_concepto = ft.TextField(label="Otras Percepciones (concepto):", value="Fondo de Ahorro", on_change=actualizar_todo, border_color=COLOR_BORDE)
    ent_otras_percep_monto = ft.TextField(label="Cantidad $:", value="0", on_change=actualizar_todo, border_color=COLOR_BORDE)

    res_txt = ft.TextField(multiline=True, read_only=True, min_lines=12, bgcolor="black", color="white", text_style=ft.TextStyle(font_family="Courier New"))

    btn_pdf = ft.Button(
        "GENERAR REPORTE PDF",
        icon="picture_as_pdf",
        on_click=generar_pdf,
        bgcolor="orange_900",
        color="blue",
        elevation=5,
        style=ft.ButtonStyle(text_style=ft.TextStyle(weight="bold"))
    )

    # [NUEVO] Declaramos el botón de compartir/abrir.
    # Inicia apagado (disabled=True) para que no lo presionen antes de crear el PDF.
    btn_compartir = ft.Button(
        "COMPARTIR / ABRIR PDF",
        icon="share",
        on_click=compartir_o_abrir_pdf,
        disabled=True,
        style=ft.ButtonStyle(text_style=ft.TextStyle(weight="bold"))
    )

    # ======================================================================================
    # CONSTRUCCIÓN VISUAL DE LA PÁGINA (PAGE.ADD)
    # Aquí agarramos todas las piezas de arriba y las pegamos físicamente en la pantalla
    # en el orden exacto de arriba hacia abajo.
    # ======================================================================================
    page.add(
        ft.Text("Liquidación Laboral Pro - YS", size=22, weight="bold"),
        ft.Divider(),  # Dibuja una línea gris horizontal de separación.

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
        ent_otras_percep_concepto, ent_otras_percep_monto,
        ft.Divider(),

        ft.Text("5. RESULTADOS", weight="bold"),
        res_txt,

        # Un "Container" actúa como una caja invisible que nos permite centrar los botones.
        # Usamos una Columna (ft.Column) con horizontal_alignment para apilarlos centrados.
        ft.Container(
            content=ft.Column(
                [
                    btn_pdf,
                    btn_compartir,
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=12,
            ),
            padding=20,
            alignment=ft.Alignment(0, 0),
        ),
    )

    # Esta línea final le dice a la app que corra los cálculos matemáticos al instante de abrirse
    # por primera vez para que las cajitas negras no empiecen vacías.
    actualizar_todo()


# ======================================================================================
# INICIO DEL MOTOR DE LA APLICACIÓN
# Esta es la instrucción final que le dice a Flet que encienda los motores y lea tu función 'main'.
# ======================================================================================
ft.run(main)