from dataclasses import dataclass
from typing import Optional


@dataclass
class RuleResult:
    """
    Representa el resultado final de haber encontrado una regla aplicable.
    Solo nos interesa saber cuánto cobrar y qué regla fue (para auditoría).
    """
    rule_id: int
    rule_name: str

    # Los valores económicos ya limpios (sin multiplicar por 100, vienen directos de BD)
    commission_pct: float  # Ej: 0.025000
    surcharge_pct: float  # Ej: 0.000000
    fixed_fee: float  # Ej: 0.00

    def total_fee_pct(self) -> float:
        """Helper para sumar variable + sobretasa"""
        return self.commission_pct + self.surcharge_pct


@dataclass
class TransactionContext:
    """
    Los datos que llegan de una venta para ser evaluados.
    """
    gateway: str  # 'eglobal_peru'
    brand: str  # 'visa'
    card_type: str  # 'credit'
    origin: str  # 'nacional'
    location_id: str  # '10044039'
    msi: int  # 0, 3, 12...