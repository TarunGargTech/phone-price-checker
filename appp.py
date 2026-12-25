"""Phone price checker: compares a seller's price with a model estimate."""
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

BUNDLE_PATH = Path(__file__).with_name("phone_price_bundle.pkl")

# Spelling variants in the training data that should not appear twice.
HIDDEN_BRANDS = {"LAVA", "Itel", "Oneplus", "Oppo", "POCO", "SAMSUNG", "Samaung", "Red"}
BRAND_LABELS = {"OPPO": "Oppo", "itel": "Itel"}

# (upper limit of % difference, title, advice, colour)
VERDICTS = [
    (-35, "Far below the estimate",
     "Treat this with caution. Check the IMEI, bill and seller before paying anything.", "#B91C1C"),
    (-15, "Well below the estimate",
     "This could be a good deal. Inspect the phone and ask for the bill.", "#B45309"),
    (10, "Close to the estimate",
     "The asking price is in line with similar phones.", "#15803D"),
    (30, "Above the estimate",
     "Try negotiating the price down.", "#B45309"),
    (float("inf"), "Far above the estimate",
     "Compare other sellers before buying.", "#B91C1C"),
]

st.set_page_config(page_title="Phone Price Check", page_icon="📱", layout="centered")

st.markdown("""
<style>
.block-container {max-width: 780px; padding-top: 2.5rem;}
.result {border: 1px solid #E5E7EB; border-top: 5px solid var(--tone);
         border-radius: 10px; padding: 1.4rem 1.5rem; margin-top: .5rem;}
.result h3 {color: var(--tone); margin: 0; padding: 0;}
.result p {margin: .3rem 0 0;}
.scale {position: relative; height: 8px; background: #E5E7EB;
        border-radius: 4px; margin: 2.2rem 8px 1rem;}
.dot {position: absolute; top: 50%; width: 18px; height: 18px; border-radius: 50%;
      transform: translate(-50%, -50%); border: 3px solid #fff;}
.legend {display: flex; flex-wrap: wrap; gap: .5rem 2rem;}
.legend b {display: block; font-size: 1.5rem;}
.key {display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_bundle():
    return joblib.load(BUNDLE_PATH)


def predict_price(bundle, specs):
    """Apply the same encoding and scaling used in training, then predict."""
    row = pd.DataFrame([specs])
    for col in bundle["cat_cols"]:
        row[col] = row[col].map(bundle["target_maps"][col]).fillna(bundle["global_mean_price"])
    num_cols = bundle["num_cols"]
    row[num_cols] = bundle["scaler"].transform(row[num_cols])
    log_price = bundle["model"].predict(row[bundle["feature_order"]])[0]
    return float(np.expm1(log_price))


def inr(amount):
    """Format a number with Indian digit grouping, e.g. ₹1,25,000."""
    digits = str(int(round(abs(amount))))
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "₹" + ",".join(groups + [tail])


def show_result(estimate, asking):
    percent = (asking - estimate) / estimate * 100
    title, advice, tone = next(v[1:] for v in VERDICTS if percent <= v[0])
    top = max(estimate, asking) * 1.15
    direction = "above" if percent >= 0 else "below"

    st.markdown(f"""
<div class="result" style="--tone:{tone}">
<h3>{title}</h3>
<p>{advice}</p>
<div class="scale">
<span class="dot" style="left:{estimate / top:.1%};background:#111827"></span>
<span class="dot" style="left:{asking / top:.1%};background:{tone}"></span>
</div>
<div class="legend">
<div><span class="key" style="background:#111827"></span>Estimated price<b>{inr(estimate)}</b></div>
<div><span class="key" style="background:{tone}"></span>Seller's price<b>{inr(asking)}</b></div>
<div>Difference<b>{inr(asking - estimate)} {direction}</b></div>
</div>
</div>
""", unsafe_allow_html=True)
    st.caption("This is an estimate from phone specifications. A price gap alone does not prove fraud.")


def main():
    st.title("Phone price check")
    st.write("Enter the phone's details and the seller's price to see if it is reasonable.")

    try:
        bundle = load_bundle()
    except FileNotFoundError:
        st.error(f"Put {BUNDLE_PATH.name} in the same folder as app.py, then reload.")
        st.stop()

    options = bundle["dropdown_options"]
    medians = bundle["train_medians"]
    brands = [b for b in options["brand"]
              if b not in HIDDEN_BRANDS and b in bundle["target_maps"]["brand"]]

    def number(column, label, key, low, high, step):
        kind = type(step)
        return column.number_input(label, kind(low), kind(high), kind(medians[key]), step)

    st.subheader("Phone")
    left, middle, right = st.columns(3)
    brand = left.selectbox("Brand", brands, index=brands.index("Samsung"),
                           format_func=lambda b: BRAND_LABELS.get(b, b))
    is_apple = brand == "Apple"
    os_name = middle.selectbox("Operating system", options["os_name"],
                               index=options["os_name"].index("iOS" if is_apple else "Android"))
    processor = right.selectbox("Processor", options["processor_brand"],
                                index=options["processor_brand"].index("Apple" if is_apple else "Snapdragon"))

    st.subheader("Specifications")
    a, b, c, d = st.columns(4)
    specs = {
        "brand": brand,
        "os_name": os_name,
        "processor_brand": processor,
        "ram_gb": number(a, "RAM (GB)", "ram_gb", 1, 24, 1),
        "storage_gb": number(b, "Storage (GB)", "storage_gb", 8, 1024, 8),
        "battery_mah": number(c, "Battery (mAh)", "battery_mah", 1000, 12000, 100),
        "charging_w": number(d, "Charging (W)", "charging_w", 5, 240, 1),
        "rear_camera_mp": number(a, "Rear camera (MP)", "rear_camera_mp", 2, 250, 1),
        "front_camera_mp": number(b, "Front camera (MP)", "front_camera_mp", 0, 100, 1),
        "screen_in": number(c, "Screen (inches)", "screen_in", 4.0, 8.5, 0.01),
        "refresh_hz": number(d, "Refresh rate (Hz)", "refresh_hz", 60, 180, 1),
    }
    features = {"has_5g": "5G", "has_nfc": "NFC",
                "is_pro_ultra": "Pro, Ultra or Plus", "is_foldable": "Foldable"}
    for column, (key, label) in zip(st.columns(4), features.items()):
        specs[key] = int(column.checkbox(label, value=key == "has_5g"))

    st.subheader("Price")
    asking = st.number_input("Seller's price (₹)", min_value=500, value=None,
                             step=500, placeholder="For example, 25000")
    if asking is None:
        st.info("Enter the seller's price to compare.")
    else:
        show_result(predict_price(bundle, specs), asking)


main()

#-cd "phone price checker"
#streamlit run app.py