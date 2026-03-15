import streamlit as st
import database as db
import pandas as pd
import os


def render():
    # Stellt sicher, dass das Schema aktuell ist (author_id in games)
    db.ensure_schema_updates()

    # --- Sektion: Datensicherung ---
    st.subheader("💾 Datensicherung (Backup & Restore)")
    col1, col2 = st.columns(2)

    db_path = db.get_db_path()

    with col1:
        st.write("### Export")
        st.info("Lade die aktuelle Datenbank lokal herunter.")
        if os.path.exists(db_path):
            with open(db_path, "rb") as f:
                st.download_button(
                    label="📥 Datenbank exportieren (.sqlite3)",
                    data=f,
                    file_name="WhiteDwarf_Backup.sqlite3",
                    mime="application/x-sqlite3"
                )
        else:
            st.error("Datenbankdatei nicht gefunden!")

    with col2:
        st.write("### Import")
        st.warning("⚠️ Achtung: Der Import überschreibt die aktuelle Datenbank!")
        uploaded_file = st.file_uploader("Backup-Datei auswählen", type=["sqlite3", "db"])

        if uploaded_file is not None:
            if st.button("🚀 Backup jetzt einspielen"):
                try:
                    # Bestehende Datei überschreiben
                    with open(db_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    st.success("✅ Datenbank erfolgreich wiederhergestellt! Bitte lade die Seite neu.")
                    st.balloons()
                except Exception as e:
                    st.error(f"Fehler beim Import: {e}")

    st.header("⚙️ Stammdaten-Verwaltung")
    st.info(
        "Klicke in einer Tabelle unten auf das graue '+', um neue Einträge (Spiele, Autoren etc.) anzulegen. Bei Spielen kannst du übergeordnete Spiele und Autoren via Dropdown zuweisen.")

    tab_games, tab_authors, tab_factions, tab_rubrics = st.tabs(
        ["🎲 Spiele", "✍️ Autoren", "🛡️ Fraktionen", "📑 Rubriken"])

    # --- REITER 1: SPIELE ---
    with tab_games:
        st.subheader("Spiele bearbeiten & anlegen")

        # Komplexe Abfrage, um die Namen statt der IDs anzuzeigen
        df_games = db.get_all_as_df("""
            SELECT g.id, g.name, g.release_year, g.release_month,
                   p.name as parent_game, a.name as author
            FROM games g
            LEFT JOIN games p ON g.parent_game_id = p.id
            LEFT JOIN authors a ON g.author_id = a.id
            ORDER BY g.name
        """)

        # Listen für die Dropdowns holen
        all_authors = db.get_list_of("authors")
        all_games_names = db.get_list_of("games")

        edited_games = st.data_editor(
            df_games,
            key="edit_games",
            use_container_width=True,
            hide_index=True,
            num_rows="dynamic",  # Erlaubt das Hinzufügen neuer Zeilen!
            column_config={
                "id": None,
                "name": st.column_config.TextColumn("Spielname", required=True),
                "release_year": st.column_config.NumberColumn("Erscheinungsjahr", format="%d"),
                "release_month": st.column_config.NumberColumn("Monat", min_value=1, max_value=12),
                "parent_game": st.column_config.SelectboxColumn("Übergeordnetes Spiel", options=all_games_names),
                "author": st.column_config.SelectboxColumn("Autor", options=all_authors)
            }
        )

        if st.button("💾 Spiele speichern"):
            for _, row in edited_games.iterrows():
                # Namen zurück in IDs übersetzen
                p_id = db.get_id_by_name("games", row['parent_game']) if pd.notna(row['parent_game']) else None
                a_id = db.get_id_by_name("authors", row['author']) if pd.notna(row['author']) else None

                db.upsert_game_master_data(
                    row['id'], row['name'], row['release_year'],
                    row['release_month'], p_id, a_id
                )
            st.success("Spiele erfolgreich aktualisiert!")
            st.rerun()

    # --- REITER 2: AUTOREN ---
    with tab_authors:
        st.subheader("Autoren bearbeiten & anlegen")
        df_authors = db.get_all_as_df("SELECT id, name FROM authors ORDER BY name")

        edited_authors = st.data_editor(
            df_authors, key="edit_authors", use_container_width=True, hide_index=True, num_rows="dynamic",
            column_config={"id": None, "name": st.column_config.TextColumn("Autor Name", required=True)}
        )
        if st.button("💾 Autoren speichern"):
            for _, row in edited_authors.iterrows():
                db.upsert_simple_master_data("authors", row['id'], row['name'])
            st.success("Autoren erfolgreich aktualisiert!")
            st.rerun()

    # --- REITER 3: FRAKTIONEN ---
    with tab_factions:
        st.subheader("Fraktionen bearbeiten & anlegen")
        df_factions = db.get_all_as_df("SELECT id, name FROM factions ORDER BY name")

        edited_factions = st.data_editor(
            df_factions, key="edit_factions", use_container_width=True, hide_index=True, num_rows="dynamic",
            column_config={"id": None, "name": st.column_config.TextColumn("Fraktion Name", required=True)}
        )
        if st.button("💾 Fraktionen speichern"):
            for _, row in edited_factions.iterrows():
                db.upsert_simple_master_data("factions", row['id'], row['name'])
            st.success("Fraktionen erfolgreich aktualisiert!")
            st.rerun()

    # --- REITER 4: RUBRIKEN ---
    with tab_rubrics:
        st.subheader("Rubriken bearbeiten & anlegen")
        df_rubrics = db.get_all_as_df("SELECT id, name FROM rubrics ORDER BY name")

        edited_rubrics = st.data_editor(
            df_rubrics, key="edit_rubrics", use_container_width=True, hide_index=True, num_rows="dynamic",
            column_config={"id": None, "name": st.column_config.TextColumn("Rubrik Name", required=True)}
        )
        if st.button("💾 Rubriken speichern"):
            for _, row in edited_rubrics.iterrows():
                db.upsert_simple_master_data("rubrics", row['id'], row['name'])
            st.success("Rubriken erfolgreich aktualisiert!")
            st.rerun()