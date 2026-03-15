import streamlit as st
import database as db
from pdf_handler import open_pdf_at_page
import os
import json

SKINS_DIR = "skins"


def render_pdf_button(pdf_path, page, title=None, wd_num=None, key_suffix=""):
    """Rendert den blauen PDF-Button. Passt den Text dynamisch an."""
    if title and wd_num:
        btn_label = f"📄 '{title}' im PDF öffnen (Ausgabe {wd_num}, Seite {page})"
    else:
        btn_label = f"📄 Im PDF öffnen (Seite {page})"

    if st.button(btn_label, type="primary", key=f"pdf_btn_{key_suffix}"):
        open_pdf_at_page(pdf_path, page)


def render_delete_article_button(article_id, key_suffix=""):
    """Rendert den Löschen-Button für einen Artikel inkl. Logik."""
    if st.button("🗑️ Artikel löschen", key=f"del_art_{key_suffix}"):
        db.delete_article_full(article_id)
        st.success("Artikel gelöscht!")
        st.rerun()


def render_article_editor(article_id, current_title, current_page, key_suffix=""):
    """Rendert das komplette Formular zum Bearbeiten eines Artikels inkl. DB-Logik."""
    all_games = db.get_list_of("games")
    all_authors = db.get_list_of("authors")
    all_factions = db.get_list_of("factions")
    all_rubrics = db.get_list_of("rubrics")

    curr_game = db.get_article_game(article_id)
    curr_auth = db.get_article_relations(article_id, "authors", "article_authors", "author_id")
    curr_fac = db.get_article_relations(article_id, "factions", "article_factions", "faction_id")
    curr_rub = db.get_article_relations(article_id, "rubrics", "article_rubrics", "rubric_id")

    with st.form(f"edit_form_{article_id}_{key_suffix}"):
        new_title = st.text_input("Titel", value=current_title)
        new_page = st.number_input("Seite", value=int(current_page), min_value=1)

        st.markdown("---")

        game_idx = all_games.index(curr_game) + 1 if curr_game in all_games else 0
        game_sel = st.selectbox("Spiel", [""] + all_games, index=game_idx)
        game_new = st.text_input("Oder neues Spiel:")

        c1, c2, c3 = st.columns(3)
        with c1:
            valid_auth = [a for a in curr_auth if a in all_authors]
            auth_sel = st.multiselect("Autoren", all_authors, default=valid_auth)
            auth_new = st.text_input("Neue Autoren (Kommata)")
        with c2:
            valid_fac = [f for f in curr_fac if f in all_factions]
            fac_sel = st.multiselect("Fraktionen", all_factions, default=valid_fac)
            fac_new = st.text_input("Neue Fraktionen (Kommata)")
        with c3:
            valid_rub = [r for r in curr_rub if r in all_rubrics]
            rub_sel = st.multiselect("Rubriken", all_rubrics, default=valid_rub)
            rub_new = st.text_input("Neue Rubriken (Kommata)")

        if st.form_submit_button("💾 Artikel & Details speichern"):
            final_game = game_new.strip() if game_new.strip() else game_sel
            g_id = db.get_or_create_id("games", "name", final_game)

            # Hilfsfunktion für die Komma-Listen
            def process_new_csv(csv_string, table):
                ids = []
                if csv_string.strip():
                    items = [x.strip() for x in csv_string.split(",") if x.strip()]
                    for item in items:
                        raw_id = db.get_or_create_id(table, "name", item)
                        if raw_id: ids.append(int(raw_id))
                return ids

            a_ids = [int(db.get_or_create_id("authors", "name", x)) for x in auth_sel] + process_new_csv(auth_new,
                                                                                                         "authors")
            f_ids = [int(db.get_or_create_id("factions", "name", x)) for x in fac_sel] + process_new_csv(fac_new,
                                                                                                         "factions")
            r_ids = [int(db.get_or_create_id("rubrics", "name", x)) for x in rub_sel] + process_new_csv(rub_new,
                                                                                                        "rubrics")

            db.update_article_full(article_id, new_title, new_page, g_id, list(set(a_ids)), list(set(f_ids)),
                                   list(set(r_ids)))
            st.success("Erfolgreich gespeichert!")
            st.rerun()


def get_available_skins():
    """Scannt den skins-Ordner und gibt ein Mapping {Name: Daten} zurück."""
    skins = {"Standard": None}  # Default immer dabei
    if not os.path.exists(SKINS_DIR):
        os.makedirs(SKINS_DIR)
        return skins

    for filename in os.listdir(SKINS_DIR):
        if filename.endswith(".json"):
            try:
                with open(os.path.join(SKINS_DIR, filename), "r", encoding="utf-8") as f:
                    data = json.load(f)
                    skins[data["display_name"]] = data
            except Exception:
                continue
    return skins


def apply_skin(skin_name):
    """Sucht den Skin in den geladenen Daten und injiziert das CSS."""
    skins = get_available_skins()
    skin_data = skins.get(skin_name)

    if skin_data and "css" in skin_data:
        st.markdown(f"<style>{skin_data['css']}</style>", unsafe_allow_html=True)