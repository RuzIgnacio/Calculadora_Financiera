import streamlit as st
from service import CalculationService

# --- CONFIGURACIÓN DE BASE DE DATOS (OJO: Esto cambiará en la nube) ---
# Por ahora usa tu local, pero pronto pondremos la de la nube aquí.
DB_CONFIG = {
    'user': 'user',
    'password': 'userpassword',
    'host': '127.0.0.1',
    'database': 'fees_engine'
}


def main():
    st.set_page_config(page_title="Calculadora de Comisiones ITAM", page_icon="💳")

    st.title("💳 Calculadora de Costos Financieros")
    st.markdown("Simula una venta para ver qué regla de cobro aplica.")

    # --- 1. INPUTS (LO QUE LLENA EL USUARIO) ---
    with st.form("simulacion_form"):
        col1, col2 = st.columns(2)

        with col1:
            monto = st.number_input("Monto de la Venta ($)", min_value=1.0, value=15000.0, step=100.0)
            gateway = st.selectbox("Gateway", ["eglobal_peru", "niubiz", "izipay"])
            brand = st.selectbox("Marca Tarjeta", ["visa", "mastercard", "amex", "diners"])

        with col2:
            card_type = st.selectbox("Tipo", ["credit", "debit"])
            origin = st.selectbox("Origen", ["nacional", "internacional"])
            location = st.text_input("ID Local (Location)", value="10044039")
            msi = st.selectbox("Cuotas (MSI)", [0, 3, 6, 9, 12, 18, 24])

        # Botón de envío
        submitted = st.form_submit_button("💰 Calcular Comisiones")

    # --- 2. LÓGICA Y RESULTADOS ---
    if submitted:
        service = CalculationService(DB_CONFIG)

        try:
            resultado = service.calculate_transaction_fee(
                amount=monto, gateway=gateway, brand=brand,
                card_type=card_type, origin=origin,
                location_id=location, msi=msi
            )

            if resultado['success']:
                st.success(f"✅ Regla Encontrada: {resultado['rule_name']} (ID: {resultado['rule_id']})")

                # Métricas grandes
                fees = resultado['calculated_fees']
                c1, c2, c3 = st.columns(3)
                c1.metric("Monto Venta", f"${fees['variable_amount']:,.2f}")  # Ojo, ajusta variable
                c2.metric("Costo Total", f"-${fees['total_cost']:,.2f}", delta_color="inverse")
                c3.metric("A Depositar", f"${fees['net_amount']:,.2f}")

                # Desglose
                bd = resultado['breakdown']
                st.info(
                    f"ℹ️ Tasa aplicada: **{(bd['commission_pct'] + bd['surcharge_pct']) * 100:.2f}%** variable + **${bd['fixed_fee']}** fijo")

            else:
                st.error(f"❌ {resultado['message']}")
                st.write("Datos enviados:", resultado['context'])

        except Exception as e:
            st.error(f"Error de conexión: {e}")


if __name__ == "__main__":
    main()