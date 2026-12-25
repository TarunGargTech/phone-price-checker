import streamlit as st
import pandas as pd

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Phone Price & Fraud Detector",
    page_icon="📱",
    layout="wide",
)

# Custom CSS for clean cards & badges
st.markdown("""
<style>
    .verdict-card {
        padding: 20px;
        border-radius: 12px;
        text-align: center;
        color: white;
        font-weight: bold;
        margin-top: 10px;
        margin-bottom: 15px;
    }
    .metric-box {
        background-color: #1e293b;
        padding: 16px;
        border-radius: 10px;
        text-align: center;
        border: 1px solid #334155;
    }
    .metric-label { font-size: 13px; color: #94a3b8; margin-bottom: 4px; }
    .metric-value { font-size: 26px; font-weight: 700; color: #f8fafc; }
</style>
""", unsafe_allow_html=True)

st.title("📱 AI Smartphone Price Predictor & Fraud Checker")
st.caption("No pickle file needed — select phone specs, enter the seller's listed price, and get an instant fair-price & fraud verdict.")

# ---------------- SIDEBAR ----------------
with st.sidebar:
    st.header("⚙️ Settings")
    currency = st.selectbox("Currency", ["₹", "$", "€", "£"], index=0)
    st.divider()
    st.success("Ready to use! No `.pkl` upload required.")

# ---------------- BUILT-IN PRICE ESTIMATOR ----------------
def estimate_price_inr(
    brand, os_name, processor, ram_gb, storage_gb, battery_mah,
    charging_w, rear_camera_mp, front_camera_mp, screen_in,
    refresh_hz, is_foldable, is_pro_ultra, has_5g, has_nfc
):
    # Base value by brand (INR)
    brand_base = {
        "Apple": 42000,
        "Samsung": 18000,
        "Google Pixel": 28000,
        "OnePlus": 20000,
        "Nothing": 18000,
        "Xiaomi / Redmi": 12000,
        "Realme": 11000,
        "Vivo": 13000,
        "Oppo": 13500,
        "Motorola": 12500,
        "Other": 10000,
    }
    price = brand_base.get(brand, 12000)

    # OS & Processor adjustment
    if os_name == "iOS":
        price += 8000
    proc_bonus = {
        "Apple Bionic / A-Series": 12000,
        "Snapdragon (Qualcomm)": 4500,
        "Google Tensor": 5000,
        "Samsung Exynos": 2500,
        "MediaTek Dimensity / Helio": 2000,
        "Unisoc / Other": 0,
    }
    price += proc_bonus.get(processor, 0)

    # Specs contributions
    price += ram_gb * 950
    price += storage_gb * 28
    price += max(0, (battery_mah - 3000) * 1.1)
    price += charging_w * 55
    price += rear_camera_mp * 60
    price += front_camera_mp * 45
    price += max(0, (screen_in - 5.5) * 2000)
    price += max(0, (refresh_hz - 60) * 65)

    # Special flags
    if is_pro_ultra:
        price *= 1.32
    if is_foldable:
        price += 45000
    if has_5g:
        price += 2500
    if has_nfc:
        price += 1500

    return round(price, -2)

# Currency conversion multiplier relative to INR
CURRENCY_MULT = {"₹": 1.0, "$": 0.012, "€": 0.011, "£": 0.0094}

# ---------------- INPUT FORM ----------------
col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("🏷️ Brand & Platform")
    brand_name = st.selectbox("Brand / Model Family", [
        "Samsung", "Apple", "OnePlus", "Xiaomi / Redmi", "Realme",
        "Vivo", "Oppo", "Motorola", "Google Pixel", "Nothing", "Other"
    ])
    os_name_str = st.selectbox("Operating System", ["Android", "iOS", "HarmonyOS / Other"])
    proc_name = st.selectbox("Processor Brand", [
        "Snapdragon (Qualcomm)", "Apple Bionic / A-Series",
        "MediaTek Dimensity / Helio", "Samsung Exynos", "Google Tensor", "Unisoc / Other"
    ])

    st.markdown("**Special Features**")
    is_pro_ultra = st.toggle("Pro / Ultra / Plus Variant", value=False)
    is_foldable = st.toggle("Foldable Phone", value=False)
    has_5g = st.toggle("5G Support", value=True)
    has_nfc = st.toggle("NFC Support", value=True)

with col2:
    st.subheader("⚡ Performance & Battery")
    ram_gb = st.select_slider("RAM (GB)", options=[2, 3, 4, 6, 8, 12, 16, 24], value=8)
    storage_gb = st.select_slider("Storage (GB)", options=[32, 64, 128, 256, 512, 1024], value=128)
    battery_mah = st.slider("Battery Capacity (mAh)", min_value=2000, max_value=8000, value=5000, step=100)
    charging_w = st.slider("Fast Charging (W)", min_value=5, max_value=240, value=65, step=5)

with col3:
    st.subheader("📸 Camera & Display")
    rear_camera_mp = st.number_input("Rear Camera (MP)", min_value=5.0, max_value=250.0, value=50.0, step=1.0)
    front_camera_mp = st.number_input("Front Camera (MP)", min_value=2.0, max_value=100.0, value=16.0, step=1.0)
    screen_in = st.slider("Screen Size (inches)", min_value=4.5, max_value=8.5, value=6.7, step=0.1)
    refresh_hz = st.select_slider("Refresh Rate (Hz)", options=[60, 90, 120, 144, 165], value=120)

st.divider()

default_price = 25000.0 if currency == "₹" else 300.0
step_val = 500.0 if currency == "₹" else 10.0

real_price = st.number_input(
    f"💰 Enter Real / Seller's Listed Price ({currency})",
    min_value=1.0,
    value=default_price,
    step=step_val,
)

# ---------------- PREDICTION & VERDICT ----------------
if st.button("🔍 Predict Price & Run Fraud Check", type="primary", use_container_width=True):
    pred_inr = estimate_price_inr(
        brand_name, os_name_str, proc_name, ram_gb, storage_gb, battery_mah,
        charging_w, rear_camera_mp, front_camera_mp, screen_in,
        refresh_hz, is_foldable, is_pro_ultra, has_5g, has_nfc
    )
    predicted_price = pred_inr * CURRENCY_MULT[currency]

    diff = real_price - predicted_price
    pct_diff = (diff / predicted_price) * 100 if predicted_price != 0 else 0

    if pct_diff <= -35:
        badge_text = "🚨 FRAUD ALERT — Suspiciously Low Price!"
        badge_color = "#dc2626"
        status_tag = "High Fraud Risk"
        advice = "The listed price is far below the phone's estimated market value. Beware of fake, stolen, or scam listings."
    elif pct_diff <= -15:
        badge_text = "🔥 EXCELLENT DEAL — Clean Chit!"
        badge_color = "#059669"
        status_tag = "Clean Chit"
        advice = "Great bargain! Verify the device condition and invoice before buying."
    elif pct_diff <= -5:
        badge_text = "👍 GOOD PRICE — Clean Chit!"
        badge_color = "#10b981"
        status_tag = "Clean Chit"
        advice = "Slightly below estimated market value. A solid deal."
    elif pct_diff <= 10:
        badge_text = "✅ FAIR MARKET PRICE — Clean Chit!"
        badge_color = "#2563eb"
        status_tag = "Clean Chit"
        advice = "The seller's price closely matches the estimated fair price."
    elif pct_diff <= 30:
        badge_text = "⚠️ OVERPRICED — Negotiate!"
        badge_color = "#d97706"
        status_tag = "Overpriced"
        advice = f"You are paying noticeably more than estimated value. Try negotiating down toward {currency}{predicted_price:,.0f}."
    else:
        badge_text = "🚨 FRAUD / SCAM ALERT — Extreme Overcharge!"
        badge_color = "#b91c1c"
        status_tag = "Fraud Alert"
        advice = "The listed price is heavily inflated compared to the specs. Avoid this listing."

    st.markdown(
        f'<div class="verdict-card" style="background-color:{badge_color};">'
        f'<div style="font-size:24px;">{badge_text}</div>'
        f'<div style="font-size:15px; font-weight:400; margin-top:6px;">{advice}</div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f'<div class="metric-box"><div class="metric-label">Estimated Fair Price</div>'
            f'<div class="metric-value">{currency}{predicted_price:,.0f}</div></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="metric-box"><div class="metric-label">Real / Listed Price</div>'
            f'<div class="metric-value">{currency}{real_price:,.0f}</div></div>',
            unsafe_allow_html=True,
        )
    with m3:
        sign = "+" if diff > 0 else ""
        st.markdown(
            f'<div class="metric-box"><div class="metric-label">Difference</div>'
            f'<div class="metric-value">{sign}{currency}{diff:,.0f} ({sign}{pct_diff:.1f}%)</div></div>',
            unsafe_allow_html=True,
        )
    with m4:
        st.markdown(
            f'<div class="metric-box"><div class="metric-label">Status</div>'
            f'<div class="metric-value">{status_tag}</div></div>',
            unsafe_allow_html=True,
        )

    st.subheader("📊 Price Comparison")
    chart_df = pd.DataFrame({
        "Price": [predicted_price, real_price]
    }, index=["Estimated Fair Price", "Seller Listed Price"])
    st.bar_chart(chart_df)