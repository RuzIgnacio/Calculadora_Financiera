from dataclasses import dataclass
from typing import Optional, Dict, Any

# Este es el formato UNIVERSAL que tu sistema entiende
@dataclass
class StandardRule:
    gateway: str
    brand: str
    card_type: str
    origin: str
    location_id: Optional[str]
    msi: Optional[int]
    fee_variable: float
    fee_surcharge: float
    fee_fixed: float

# Interfaz Base del Adaptador
class BaseAdapter:
    def normalize(self, raw_data: Dict[str, Any]) -> StandardRule:
        raise NotImplementedError("Cada proveedor debe implementar su propia normalización")



class PasarelaXAdapter(BaseAdapter):
    def normalize(self, raw_data: Dict[str, Any]) -> StandardRule:
        # LÓGICA DE TRADUCCIÓN (MAPPING)

        # 1. Traducir MSI / Cuotas
        # Supongamos que el JSON trae "plazo: '12 meses'" -> hay que limpiarlo a int(12)
        raw_plazo = raw_data.get("plazo", "0")
        msi_limpio = int(str(raw_plazo).replace(" meses", "")) if raw_plazo else 0

        # 2. Traducir Marca
        # Supongamos que traen "VISA_CREDITO" todo junto -> separamos
        raw_tipo = raw_data.get("tipo_tarjeta", "").lower()
        brand = "visa" if "visa" in raw_tipo else "mastercard"
        card_type = "credit" if "credito" in raw_tipo else "debit"

        return StandardRule(
            gateway="pasarela_x",  # Forzamos el nombre correcto para tu BD
            brand=brand,
            card_type=card_type,
            origin="nacional",  # Si no viene, asumimos default
            location_id=raw_data.get("id_tienda"),
            msi=msi_limpio,
            fee_variable=float(raw_data.get("comision", 0)) / 100,  # Si viene en % (2.5), dividimos a 0.025
            fee_surcharge=float(raw_data.get("sobrecargo", 0)),
            fee_fixed=float(raw_data.get("fijo", 0))
        )