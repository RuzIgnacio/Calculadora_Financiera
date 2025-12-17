from service import CalculationService
import json

# --- CONFIGURACIÓN DE BASE DE DATOS ---
DB_CONFIG = {
    'user': 'user',
    'password': 'userpassword',
    'host': '127.0.0.1',
    'database': 'fees_engine'
}


def simular_venta():
    # 1. Iniciamos el Servicio
    service = CalculationService(DB_CONFIG)

    print("--- 🛒 SIMULANDO VENTA ---")

    # 2. Datos de la Venta (Simulación)
    # Intenta cambiar estos valores para ver si encuentra otras reglas
    monto_venta = 15000.00  # $15,000
    datos_venta = {
        "amount": monto_venta,
        "gateway": "eglobal_peru",
        "brand": "visa",
        "card_type": "credit",
        "origin": "nacional",
        "location_id": "10044039",
        "msi": 0
    }

    print(f"Input: {json.dumps(datos_venta, indent=2)}")

    # 3. Procesar
    resultado = service.calculate_transaction_fee(**datos_venta)

    # 4. Mostrar Resultado
    print("\n--- 💰 RESULTADO DEL CÁLCULO ---")
    if resultado['success']:
        print(f"✅ Regla Aplicada: {resultado['rule_name']} (ID: {resultado['rule_id']})")

        fees = resultado['calculated_fees']
        print(f"💵 Monto Venta:   ${resultado['input_amount']:,.2f}")
        print(f"📉 Costo Total:  -${fees['total_cost']:,.2f}")
        print(f"---------------------------")
        print(f"🏦 A Depositar:   ${fees['net_amount']:,.2f}")

        # Desglose técnico
        bd = resultado['breakdown']
        print(f"\n(Tasa usada: {(bd['commission_pct'] + bd['surcharge_pct']) * 100:.2f}% + ${bd['fixed_fee']})")
    else:
        print(f"❌ Error: {resultado['message']}")


if __name__ == "__main__":
    simular_venta()