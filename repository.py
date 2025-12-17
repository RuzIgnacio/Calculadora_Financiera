import pymysql
from typing import Optional, List, Dict
from domain import RuleResult, TransactionContext


class FeesRepository:
    def __init__(self, db_config):
        self.db_config = db_config

    def _get_connection(self):
        return pymysql.connect(**self.db_config)

    def _resolve_ids(self, cursor, ctx: TransactionContext) -> Dict[str, int]:
        """
        Traduce los textos de la transacción (Visa, Nacional) a los IDs numéricos
        de la base de datos (441, 604) consultando las tablas maestras.
        """
        ids = {}

        # 1. Gateway
        cursor.execute("SELECT id FROM cl_gateway WHERE name = %s", (ctx.gateway.lower(),))
        row = cursor.fetchone()
        if row: ids['id_gateway'] = row[0]

        # 2. Tarjeta (Marca + Tipo)
        # Nota: La tabla cl_tarjeta tiene brand y type.
        cursor.execute("SELECT id FROM cl_tarjeta WHERE brand = %s AND type = %s",
                       (ctx.brand.lower(), ctx.card_type.lower()))
        row = cursor.fetchone()
        if row: ids['id_tarjeta'] = row[0]

        # 3. País / Origen
        cursor.execute("SELECT id FROM cl_pais WHERE name = %s", (ctx.origin.lower(),))
        row = cursor.fetchone()
        if row: ids['id_pais'] = row[0]

        # 4. Local
        cursor.execute("SELECT id FROM cl_local WHERE code = %s", (ctx.location_id,))
        row = cursor.fetchone()
        if row: ids['id_local'] = row[0]

        # 5. Cuotas (No usa tabla maestra, el ID es el número mismo)
        ids['trx_cuotas'] = ctx.msi

        return ids

    def find_best_rule(self, ctx: TransactionContext) -> Optional[RuleResult]:
        conn = self._get_connection()
        try:
            with conn.cursor() as cursor:
                # PASO 1: Traducir Nombres a IDs (Ej: Visa -> 441)
                resolved_ids = self._resolve_ids(cursor, ctx)

                print(f"🔍 Buscando regla para IDs: {resolved_ids}")  # Debug

                # PASO 2: Traer TODAS las reglas activas y sus condiciones
                # (Para ~2000 reglas es más rápido traerlas y filtrar en Python
                # que hacer un SQL ultra-complejo que la base de datos sufra procesando)
                sql = """
                      SELECT r.id_rules, \
                             r.name, \
                             r.comision, \
                             r.surcharge, \
                             r.amount_fee, \
                             c.type, \
                             d.id_key
                      FROM itam_rules r
                               JOIN itam_rules_cost c ON r.id_rules = c.id_rules
                               JOIN itam_rules_cost_details d ON c.id = d.id_cost
                      WHERE r.active = 'S' \
                      """
                cursor.execute(sql)
                rows = cursor.fetchall()

                # PASO 3: Reconstruir Reglas en Memoria
                # Estructura: rules[id] = {data: ..., conditions: {'id_tarjeta': 441, ...}}
                candidates = {}

                for r_id, name, com, sur, fix, c_type, c_key in rows:
                    if r_id not in candidates:
                        candidates[r_id] = {
                            'result': RuleResult(r_id, name, float(com), float(sur), float(fix)),
                            'conditions': {}  # Mapa: tipo_filtro -> valor_requerido
                        }

                    # Agregamos la condición a esta regla
                    candidates[r_id]['conditions'][c_type] = c_key

                # PASO 4: El Algoritmo de "Matching" Exacto
                # Una regla sirve SI Y SOLO SI todas sus condiciones coinciden con la transacción.

                matched_rule = None

                for r_id, data in candidates.items():
                    conditions = data['conditions']
                    is_match = True

                    for cond_type, required_val in conditions.items():
                        # Verificamos si la transacción tiene el valor que la regla pide
                        # Ej: La regla pide id_tarjeta=441. ¿La transacción trajo 441?

                        val_in_transaction = resolved_ids.get(cond_type)

                        if val_in_transaction != required_val:
                            is_match = False
                            break  # Falló una condición, pasamos a la siguiente regla

                    if is_match:
                        # ¡ENCONTRAMOS UNA!
                        # Opcional: Si hay varias, aquí podrías aplicar lógica de prioridad.
                        # Por ahora devolvemos la primera que coincida.
                        matched_rule = data['result']
                        break

                return matched_rule

        finally:
            conn.close()