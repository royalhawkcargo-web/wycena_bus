import json
import math
import requests
import streamlit as st
from geopy.geocoders import Nominatim
from geopy.extra.rate_limiter import RateLimiter

st.set_page_config(page_title="Wycena bus 3.5t", layout="centered")
st.title("🚐 Wycena transportu – busy 3.5t (EUR)")
st.caption("Darmowa wersja – OpenStreetMap | realna logika spedycyjna")

with open("pricing_config.json", "r", encoding="utf-8") as f:
    cfg = json.load(f)

geo = Nominatim(user_agent="wycena_bus")
geocode = RateLimiter(geo.geocode, min_delay_seconds=1)

def route_km_h(a, b):
    la = geocode(a)
    lb = geocode(b)
    if not la or not lb:
        raise RuntimeError("Nie znaleziono lokalizacji – dopisz kraj")

    url = f"https://router.project-osrm.org/route/v1/driving/{la.longitude},{la.latitude};{lb.longitude},{lb.latitude}?overview=false"
    r = requests.get(url, timeout=20).json()
    route = r["routes"][0]
    return route["distance"]/1000, route["duration"]/3600

def eur(x): return f"{x:.2f} EUR"

# ---------- UI ----------
bus = st.selectbox("Typ busa", ["Standard"])
start = st.text_input("Skąd")
stop = st.text_input("Dokąd")
empty_km = st.number_input("Puste km", 0.0, step=10.0)

st.markdown("### Ładunek")
mode = st.radio("Tryb", ["Pełne auto", "Doładunek"])
waga = st.number_input("Waga (kg)", 0.0, step=50.0)

c1, c2, c3 = st.columns(3)
with c1: dl = st.number_input("Długość cm", 0.0)
with c2: sz = st.number_input("Szerokość cm", 0.0)
with c3: wy = st.number_input("Wysokość cm", 0.0)

stack = st.checkbox("Piętrowalne")

st.markdown("### Dopłaty")
weekend = st.checkbox("Weekend")
night = st.checkbox("Noc")
express = st.checkbox("Ekspres")
risk = st.checkbox("Ryzykowny klient")
stops = st.number_input("Dodatkowe stop-y", 0)
extras = st.number_input("Inne koszty EUR", 0.0)

# ---------- LICZENIE ----------
if st.button("Wyceń"):
    km, h = route_km_h(start, stop)
    km_total = km + empty_km

    vt = cfg["vehicle_types"][bus]
    fuel = km_total/100 * vt["consumption_l_100"] * cfg["diesel_price_eur_l"]
    fixed = km_total * vt["fixed_eur_km"]

    dp = cfg["driver_pricing"]
    days_km = km_total / dp["km_per_day"]
    days_h = h / dp["hours_per_day"]
    days = math.ceil(max(days_km, days_h))
    driver_cost = days * dp["day_rate_eur"]

    surcharge = 0
    s = cfg["surcharges_eur"]
    if weekend: surcharge += s["weekend"]
    if night: surcharge += s["night"]
    if express: surcharge += s["express"]
    if risk: surcharge += s["risk_client"]
    surcharge += stops * s["extra_stop"]

    base = fuel + fixed + driver_cost + extras
    margin = cfg["margins"]

    min_p = base * (1 + margin["min"]) + surcharge
    target = base * (1 + margin["target"]) + surcharge
    high = base * (1 + margin["high"]) + surcharge

    vol = (dl*sz*wy)/1_000_000 if dl and sz and wy else 0
    ldm = (dl/100)*1.15 if not stack else dl/100

    share = max(
        waga / vt["max_payload_kg"] if vt["max_payload_kg"] else 0,
        vol / vt["max_volume_m3"] if vt["max_volume_m3"] else 0,
        ldm / vt["max_ldm"] if vt["max_ldm"] else 0
    )

    ltl_cfg = cfg["partial_load_pricing"]
    ltl = target * (share ** ltl_cfg["alpha"]) + ltl_cfg["min_charge_eur"] + surcharge

    st.success(f"🎯 TARGET: {eur(target)} | {target/km_total:.2f} €/km")
    st.info(f"MIN: {eur(min_p)} | HIGH: {eur(high)}")

    if mode == "Doładunek":
        st.warning(f"📦 Doładunek: {eur(ltl)} | udział: {share*100:.1f}%")

    st.markdown("### Szczegóły")
    st.write(f"Trasa: {km:.0f} km | {h:.1f} h")
    st.write(f"Dni kierowcy: {days} × 150 € = {eur(driver_cost)}")
    st.write(f"Paliwo: {eur(fuel)} | Stałe: {eur(fixed)} | Dopłaty: {eur(surcharge)}")
