import streamlit as st
import database as db
import components as comp # Wichtig für den Skin-Aufruf
from views import dashboard, archive, catalog, wizard, fast_entry, masterdata, statistics

st.set_page_config(page_title="White Dwarf Archiv", layout="wide", page_icon="📚")


def main():
    # Initialisierung
    db.init_settings_db()

    # 1. Dynamisch verfügbare Skins laden
    available_skins = comp.get_available_skins()
    skin_names = list(available_skins.keys())

    # 2. Letzten Skin aus DB laden
    saved_skin = db.get_setting("active_skin", "Standard")

    # Sicherstellen, dass der gespeicherte Skin noch existiert (sonst Standard)
    if saved_skin not in skin_names:
        saved_skin = "Standard"

    st.sidebar.title("🎨 Interface-Skin")
    default_idx = skin_names.index(saved_skin)

    selected_skin = st.sidebar.selectbox("Design-Modus", skin_names, index=default_idx)

    if selected_skin != saved_skin:
        db.save_setting("active_skin", selected_skin)
        st.rerun()

    # 3. Skin anwenden
    comp.apply_skin(selected_skin)

    st.sidebar.divider()
    st.sidebar.title("🎲 WD-Archiv")

    menu = [
        "🏠 Dashboard",
        "🔍 Globales Archiv",
        "🗂️ Katalog-Browser",
        "📊 Statistiken",
        "⚡ Schnelleingabe",  # NEU HIER
        "🧙 Wizard",
        "⚙️ Stammdaten"
    ]

    if "nav" not in st.session_state:
        st.session_state.nav = "🏠 Dashboard"

    choice = st.sidebar.radio("Navigation", menu, key="nav")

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