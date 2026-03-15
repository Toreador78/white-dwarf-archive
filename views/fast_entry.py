import streamlit as st
import database as db
import pandas as pd


def render():
    st.header("⚡ Schnelleingabe (Listen-Modus)")
    st.info(
        "Wähle eine Ausgabe. Du kannst die Artikel entweder manuell unten in die Tabelle tippen, "
        "oder den von der KI generierten Textblock in das große Import-Feld einfügen."
    )

    # 1. Ausgabe auswählen
    df_issues = db.get_all_as_df("SELECT id, number FROM issues ORDER BY number DESC")
    if df_issues.empty:
        st.warning("Bitte lege zuerst eine Ausgabe über das Dashboard oder den Wizard an.")
        return

    issue_options = {f"White Dwarf #{row['number']}": row['id'] for _, row in df_issues.iterrows()}
    selected_issue_label = st.selectbox("Für welche Ausgabe möchtest du Artikel anlegen?", list(issue_options.keys()))

    # FIX: Wir zwingen die ID hier strikt in ein normales Python-Integer!
    selected_issue_id = int(issue_options[selected_issue_label])

    st.divider()

    # Session State initialisieren
    if "fast_entry_data" not in st.session_state:
        st.session_state.fast_entry_data = pd.DataFrame(
            columns=["Seite", "Titel", "Spiel", "Autoren", "Fraktionen", "Rubriken"]
        )

    # --- KI-Daten importieren ---
    with st.expander("🤖 KI-Daten importieren (Einfach hier einfügen)", expanded=True):
        raw_text = st.text_area("Füge den Tab-getrennten Text aus dem Chat hier ein:", height=150)

        if st.button("🔽 Text in die Tabelle unten übertragen"):
            if raw_text.strip():
                try:
                    lines = raw_text.strip().split('\n')
                    new_rows = []
                    for line in lines:
                        # Tab als Trennzeichen
                        cols = line.split('\t')

                        # Auffüllen, falls Spalten am Ende leer gelassen wurden
                        while len(cols) < 6:
                            cols.append("")

                        new_rows.append({
                            "Seite": int(cols[0]) if cols[0].strip().isdigit() else None,
                            "Titel": cols[1].strip(),
                            "Spiel": cols[2].strip(),
                            "Autoren": cols[3].strip(),
                            "Fraktionen": cols[4].strip(),
                            "Rubriken": cols[5].strip()
                        })

                    # An bestehende Daten anhängen
                    import_df = pd.DataFrame(new_rows)
                    st.session_state.fast_entry_data = pd.concat([st.session_state.fast_entry_data, import_df],
                                                                 ignore_index=True)
                    st.rerun()
                except Exception as e:
                    st.error(f"Fehler beim Einlesen: {e}. Bitte überprüfe das Format.")
            else:
                st.warning("Das Textfeld ist leer.")

    st.write("### Tabellen-Ansicht")
    if st.button("🗑️ Aktuelle Tabelle leeren"):
        st.session_state.fast_entry_data = pd.DataFrame(
            columns=["Seite", "Titel", "Spiel", "Autoren", "Fraktionen", "Rubriken"])
        st.rerun()

    # 3. Der Data Editor
    edited_df = st.data_editor(
        st.session_state.fast_entry_data,
        num_rows="dynamic",
        use_container_width=True,
        hide_index=True,
        column_config={
            "Seite": st.column_config.NumberColumn("Seite", min_value=1, required=True),
            "Titel": st.column_config.TextColumn("Titel", required=True),
            "Spiel": st.column_config.TextColumn("Spiel"),
            "Autoren": st.column_config.TextColumn("Autoren"),
            "Fraktionen": st.column_config.TextColumn("Fraktionen"),
            "Rubriken": st.column_config.TextColumn("Rubriken")
        },
        key="fast_entry_editor"
    )

    # 4. Speichern-Logik
    if st.button("💾 Alle eingetragenen Artikel in die Datenbank speichern", type="primary"):
        success_count = 0
        error_count = 0

        for index, row in edited_df.iterrows():
            if pd.isna(row['Titel']) or str(row['Titel']).strip() == "" or pd.isna(row['Seite']):
                continue

            title = str(row['Titel']).strip()
            page = int(row['Seite'])

            g_id = None
            if pd.notna(row['Spiel']) and str(row['Spiel']).strip() != "":
                raw_g_id = db.get_or_create_id("games", "name", str(row['Spiel']).strip())
                # FIX: Auch hier casten wir zur Sicherheit
                g_id = int(raw_g_id) if raw_g_id else None

            def parse_csv_to_ids(table, csv_string):
                ids = []
                if pd.notna(csv_string) and str(csv_string).strip() != "":
                    items = [x.strip() for x in str(csv_string).split(",") if x.strip()]
                    for item in items:
                        raw_id = db.get_or_create_id(table, "name", item)
                        if raw_id:
                            ids.append(int(raw_id))  # FIX: Und hier auch
                return list(set(ids))

            a_ids = parse_csv_to_ids("authors", row['Autoren'])
            f_ids = parse_csv_to_ids("factions", row['Fraktionen'])
            r_ids = parse_csv_to_ids("rubrics", row['Rubriken'])

            # Jetzt sind alle IDs garantiert echte Integer-Werte
            success = db.save_article(selected_issue_id, title, page, g_id, a_ids, f_ids, r_ids)
            if success:
                success_count += 1
            else:
                error_count += 1

        if success_count > 0:
            st.success(f"🎉 {success_count} Artikel erfolgreich zur Ausgabe hinzugefügt!")
            if error_count > 0:
                st.warning(f"⚠️ {error_count} Artikel abgelehnt (vermutlich echte Duplikate).")

            st.session_state.fast_entry_data = pd.DataFrame(
                columns=["Seite", "Titel", "Spiel", "Autoren", "Fraktionen", "Rubriken"])
            st.rerun()

        elif error_count > 0:
            st.error(f"Fehler: {error_count} Einträge konnten nicht gespeichert werden. Bitte überprüfe die Daten.")
        else:
            st.warning("Keine gültigen Artikel gefunden.")