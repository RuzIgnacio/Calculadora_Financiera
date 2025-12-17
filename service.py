from repository import FeesRepository
from domain import TransactionContext, RuleResult


class CalculationService:
    def __init__(self, db_config):
        # Inyectamos el repositorio
        self.repository = FeesRepository(db_config)

    def calculate_transaction_fee(self, amount: float, gateway: str, brand: str,
                                  card_type: str, origin: str, location_id: str, msi: int):
        """
        Recibe los datos crudos de la venta, busca la regla y calcula el costo final.
        """

        # 1. Construir el Contexto (Empaquetar los datos)
        ctx = TransactionContext(
            gateway=gateway,
            brand=brand,
            card_type=card_type,
            origin=origin,
            location_id=str(location_id),  # Aseguramos que sea string para el repo
            msi=int(msi)
        )

        # 2. Buscar la mejor regla usando el Repositorio
        rule = self.repository.find_best_rule(ctx)

        if not rule:
            # Si no hay regla, retornamos un dict indicando error o default
            return {
                "success": False,
                "message": "No se encontró regla de cobro para estos criterios.",
                "context": ctx.__dict__
            }

        # 3. Calcular los montos (Matemática Financiera)
        # Costo Variable = Monto * (Comisión % + Sobretasa %)
        variable_fee = amount * rule.total_fee_pct()

        # Costo Total = Variable + Fijo
        total_fee = variable_fee + rule.fixed_fee

        # 4. Retornar Resultado Estructurado
        return {
            "success": True,
            "rule_name": rule.rule_name,
            "rule_id": rule.rule_id,
            "input_amount": amount,
            "breakdown": {
                "commission_pct": rule.commission_pct,  # Ej: 0.025
                "surcharge_pct": rule.surcharge_pct,  # Ej: 0.00
                "fixed_fee": rule.fixed_fee  # Ej: 0.00
            },
            "calculated_fees": {
                "variable_amount": round(variable_fee, 2),
                "total_cost": round(total_fee, 2),
                "net_amount": round(amount - total_fee, 2)  # Lo que recibe el comercio
            }
        }