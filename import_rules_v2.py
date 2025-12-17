import pandas as pd
import pymysql

# --- CONFIGURACIÓN ---
DB_CONFIG = {
    'user': 'user', 'password': 'userpassword', 'host': '127.0.0.1', 'database': 'fees_engine'
}
ARCHIVO_EXCEL = "Copia de req Itam costos - finanzas (1).xlsx"

# --- CACHÉ ---
cache_ids = {'gateway': {}, 'pais': {}, 'local': {}, 'tarjeta': {}}


# --- UTILIDADES ---
def clean_val(val):
    if pd.isna(val) or val is None or str(val).strip() == "": return None
    s = str(val).strip()
    if s.endswith('.0'): s = s[:-2]
    return s.lower()


def clean_float(val):
    try:
        return float(val) if not pd.isna(val) else 0.0
    except:
        return 0.0


# --- LÓGICA DE IDs DE TARJETAS (Smart ID) ---
def get_or_create_tarjeta(cursor, brand, c_type):
    if not brand or not c_type: return None
    key = f"{brand}_{c_type}"
    if key in cache_ids['tarjeta']: return cache_ids['tarjeta'][key]

    # 1. Calcular Prefijo
    brand_lower = brand.lower()
    prefix = 99
    if 'visa' in brand_lower:
        prefix = 44
    elif 'master' in brand_lower:
        prefix = 51
    elif 'diners' in brand_lower:
        prefix = 36
    elif 'amex' in brand_lower:
        prefix = 34

    # 2. Calcular Sufijo (1=Credito, 2=Debito)
    type_code = 1 if 'credit' in c_type.lower() else 2

    smart_id = (prefix * 10) + type_code  # Ej: 441

    try:
        cursor.execute("INSERT IGNORE INTO cl_tarjeta (id, brand, type) VALUES (%s, %s, %s)", (smart_id, brand, c_type))
        cache_ids['tarjeta'][key] = smart_id
        return smart_id
    except:
        return None


# --- LÓGICA GENÉRICA ---
def get_or_create_generic(cursor, tabla, campo, valor):
    if not valor: return None
    if valor in cache_ids[tabla.replace('cl_', '')]: return cache_ids[tabla.replace('cl_', '')][valor]

    cursor.execute(f"INSERT IGNORE INTO {tabla} ({campo}) VALUES (%s)", (valor,))
    cursor.execute(f"SELECT id FROM {tabla} WHERE {campo}=%s", (valor,))
    res = cursor.fetchone()
    if res:
        cache_ids[tabla.replace('cl_', '')][valor] = res[0]
        return res[0]
    return None


def migrar_completo():
    print(f"--- INICIANDO MIGRACIÓN FULL ---")
    df = pd.read_excel(ARCHIVO_EXCEL)
    df.columns = df.columns.str.strip()

    conn = pymysql.connect(**DB_CONFIG)
    cursor = conn.cursor()

    # Limpieza
    cursor.execute("SET FOREIGN_KEY_CHECKS = 0")
    cursor.execute("TRUNCATE TABLE itam_rules_cost_details")
    cursor.execute("TRUNCATE TABLE itam_rules_cost")
    cursor.execute("TRUNCATE TABLE itam_rules")
    cursor.execute("TRUNCATE TABLE cl_tarjeta")
    cursor.execute("TRUNCATE TABLE cl_gateway")
    cursor.execute("TRUNCATE TABLE cl_pais")
    cursor.execute("TRUNCATE TABLE cl_local")
    cursor.execute("SET FOREIGN_KEY_CHECKS = 1")

    count = 0
    for index, row in df.iterrows():
        # A. Obtener IDs Únicos (id_key)
        id_g = get_or_create_generic(cursor, 'cl_gateway', 'name', clean_val(row.get('Gateway')))
        id_p = get_or_create_generic(cursor, 'cl_pais', 'name', clean_val(row.get('Procedencia del pago')))
        id_l = get_or_create_generic(cursor, 'cl_local', 'code', clean_val(row.get('Location')))
        id_t = get_or_create_tarjeta(cursor, clean_val(row.get('Marca Tarjeta')), clean_val(row.get('Tipo Tarjeta')))

        # B. Header (itam_rules)
        comision = clean_float(row.get('% Costo variable esperado'))
        surcharge = clean_float(row.get('% Sobretasa CREDIT'))
        fixed = clean_float(row.get('Costo fijo'))
        name = f"{clean_val(row.get('Gateway'))} | {clean_val(row.get('MSI Promoción')) or '0'} msi"

        # Insertamos con valores default para lo que no viene en Excel
        cursor.execute("""
                       INSERT INTO itam_rules (name, comision, surcharge, amount_fee, excluding, active)
                       VALUES (%s, %s, %s, %s, 0, 'S')
                       """, (name, comision, surcharge, fixed))
        id_rules = cursor.lastrowid

        # C. Detalles (itam_rules_cost + itam_rules_cost_details)
        # Definimos la estructura: (Tipo, Tabla, ID_KEY_REAL)
        mapeo = [
            ('id_gateway', 'cl_gateway', id_g),
            ('id_tarjeta', 'cl_tarjeta', id_t),
            ('id_pais', 'cl_pais', id_p),
            ('id_local', 'cl_local', id_l)
        ]

        for tipo, tabla, id_key_val in mapeo:
            if id_key_val:
                # 1. Insert Definition (Con campos extra en NULL por defecto)
                cursor.execute("""
                               INSERT INTO itam_rules_cost (id_rules, type, tabla, filter)
                               VALUES (%s, %s, %s, 'IN LIST')
                               """, (id_rules, tipo, tabla))
                id_cost = cursor.lastrowid

                # 2. Insert Detail (Aquí va la id_key única y el excluding 'E')
                cursor.execute("""
                               INSERT INTO itam_rules_cost_details (id_cost, id_rules, id_key, excluding)
                               VALUES (%s, %s, %s, 'E')
                               """, (id_cost, id_rules, id_key_val))

        # Caso Especial: Cuotas (No tiene tabla maestra, id_key es el valor directo)
        msi = clean_val(row.get('MSI Promoción'))
        if msi:
            try:
                msi_int = int(float(msi))
                cursor.execute(
                    "INSERT INTO itam_rules_cost (id_rules, type, filter) VALUES (%s, 'trx_cuotas', 'IN LIST')",
                    (id_rules,))
                id_c = cursor.lastrowid
                cursor.execute(
                    "INSERT INTO itam_rules_cost_details (id_cost, id_rules, id_key, excluding) VALUES (%s, %s, %s, 'E')",
                    (id_c, id_rules, msi_int))
            except:
                pass

        count += 1

    conn.commit()
    conn.close()
    print(f"✅ ¡ÉXITO! {count} reglas migradas.")
    print("   Estructura completa con campos faltantes restaurada.")
    print("   IDs de tarjeta estandarizados (Visa Credito = 441).")


if __name__ == "__main__":
    migrar_completo()