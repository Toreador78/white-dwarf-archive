import streamlit as st
import database as db
import components as comp
from views import dashboard, archive, catalog, wizard, fast_entry, masterdata, statistics

# Grundkonfiguration
st.set_page_config(page_title="White Dwarf Archiv", layout="wide", page_icon="📚")


def main():
    # Datenbank und Einstellungen initialisieren
    db.init_settings_db()

    # --- SKIN LOGIK ---
    available_skins = comp.get_available_skins()
    skin_names = list(available_skins.keys())
    saved_skin = db.get_setting("active_skin", "Standard")

    # Sicherstellen, dass der gespeicherte Skin noch existiert
    if saved_skin not in skin_names:
        saved_skin = "Standard"

    st.sidebar.title("🎨 Interface-Skin")
    default_idx = skin_names.index(saved_skin)
    selected_skin = st.sidebar.selectbox("Design-Modus", skin_names, index=default_idx)

    # Skin-Wechsel speichern und anwenden
    if selected_skin != saved_skin:
        db.save_setting("active_skin", selected_skin)
        st.rerun()

    comp.apply_skin(selected_skin)
    st.sidebar.divider()

    # --- NAVIGATION ---
    st.sidebar.title("🎲 Navigation")
    menu = [
        "🏠 Dashboard",
        "🔍 Globales Archiv",
        "🗂️ Katalog-Browser",
        "📊 Statistiken",
        "⚡ Schnelleingabe",
        "🧙 Wizard",
        "⚙️ Stammdaten"
    ]

    # Session State für Navigation nutzen (wichtig für Redirects vom Wizard)
    if "nav" not in st.session_state:
        st.session_state.nav = "🏠 Dashboard"

    # Radio-Button ohne direktes Label (da Titel oben drüber)
    choice = st.sidebar.radio("Menü", menu, label_visibility="collapsed", key="nav")

    st.sidebar.divider()

    # --- SIDEBAR STATISTIK ---
    st.sidebar.subheader("📈 Archiv-Status")
    count_issues, count_articles = db.get_stats_summary()

    c1, c2 = st.sidebar.columns(2)
    c1.metric("Hefte", count_issues)
    c2.metric("Artikel", count_articles)

    if count_issues > 0:
        st.sidebar.caption(f"Schnitt: {count_articles / count_issues:.1f} Artikel / Heft")

    # --- ROUTING ---
    if choice == "🏠 Dashboard":
        dashboard.render()
    elif choice == "🔍 Globales Archiv":
        archive.render()
    elif choice == "🗂️ Katalog-Browser":
        catalog.render()
    elif choice == "📊 Statistiken":
        statistics.render()
    elif choice == "⚡ Schnelleingabe":
        fast_entry.render()
    elif choice == "🧙 Wizard":
        wizard.render()
    elif choice == "⚙️ Stammdaten":
        masterdata.render()


if __name__ == "__main__":
    main()