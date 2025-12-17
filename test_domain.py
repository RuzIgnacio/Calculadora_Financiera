from repository import FeesRepository
from domain import TransactionContext

# Configuración (Ajusta tu password)
DB_CONFIG = {
    'user': 'user', 'password': 'userpassword', 'host': '127.0.0.1', 'database': 'fees_engine'
}


def probar():
    repo = FeesRepository(DB_CONFIG)

    # 1. Creamos un caso de prueba (Lo que vendría de una venta real)
    # Intenta usar datos que sepas que existen en tu Excel
    ctx = TransactionContext(
        gateway='eglobal_peru',
        brand='visa',
        card_type='credit',
        origin='nacional',
        location_id='10044039',
        msi=0
    )

    print("🛒 Probando transacción:", ctx)

    # 2. Buscamos la regla
    regla = repo.find_best_rule(ctx)

    if regla:
        print("\n✅ ¡REGLA ENCONTRADA!")
        print(f"   ID: {regla.rule_id}")
        print(f"   Nombre: {regla.rule_name}")
        print(f"   Comisión Variable: {regla.commission_pct:.4f} ({regla.commission_pct * 100}%)")
        print(f"   Sobretasa: {regla.surcharge_pct:.4f}")
        print(f"   Fijo: {regla.fixed_fee}")
    else:
        print("\n❌ No se encontró ninguna regla para estos criterios.")


if __name__ == "__main__":
    probar()