import streamlit as st
import database as db
import os
import components as comp  # NEU


def render():
    st.header("Ausgaben & Details")

    df_issues = db.get_all_as_df("SELECT id, number, year, month, pdf_path FROM issues ORDER BY number DESC")

    if df_issues.empty:
        st.info("Das Archiv ist leer. Nutze den Wizard, um deine erste Ausgabe anzulegen!")
        return

    st.subheader("1. Ausgabenübersicht")
    edit_mode = st.toggle("✏️ Tabellen-Editier-Modus aktivieren")
    df_issues['PDF Status'] = df_issues['pdf_path'].apply(lambda x: "✅" if x and os.path.exists(x) else "❌")

    issue_id, pdf_path, selected_wd_num = None, None, None

    if edit_mode:
        st.warning("Edit-Modus aktiv: Klicke in die Zellen, um Werte direkt zu ändern. (Artikelauswahl ist pausiert)")
        edited_issues = st.data_editor(
            df_issues, key="issues_editor", use_container_width=True, hide_index=True,
            column_config={
                "id": None, "month": st.column_config.NumberColumn("Monat (1-12)"),
                "pdf_path": st.column_config.TextColumn("PDF Pfad"),
                "PDF Status": st.column_config.TextColumn("Verfügbar", disabled=True)
            }
        )
        if st.button("💾 Änderungen an Ausgaben speichern"):
            for _, row in edited_issues.iterrows():
                db.update_issue(row['id'], row['number'], row['year'], row['month'], row['pdf_path'])
            st.success("Ausgaben erfolgreich aktualisiert!")
            st.rerun()
    else:
        st.write("Klicke links auf die Box einer Zeile, um sie auszuwählen.")
        event_issues = st.dataframe(
            df_issues, use_container_width=True, hide_index=True, on_select="rerun", selection_mode="single-row",
            column_config={"id": None, "PDF Status": st.column_config.TextColumn("PDF da?")}
        )
        sel_rows = event_issues.get("selection", {}).get("rows", [])
        if sel_rows:
            issue_row = df_issues.iloc[sel_rows[0]]
            issue_id, pdf_path, selected_wd_num = issue_row['id'], issue_row['pdf_path'], issue_row['number']

    st.divider()

    # --- 2. TABELLE: ARTIKEL ---
    if issue_id is not None:
        colA, colB = st.columns([2, 1])
        with colA:
            st.subheader(f"2. Artikel-Details (WD #{selected_wd_num})")
        with colB:
            if not edit_mode:
                if st.button("➕ Neuen Artikel anlegen",
                             on_click=lambda: st.session_state.update(current_issue_id=int(issue_id), w_step=2,
                                                                      nav="🧙 Wizard"), type="primary"): pass

        if not edit_mode:
            with st.expander("⚠️ Gefahrenzone: Ausgabe löschen"):
                st.warning("Achtung: Dies löscht die Ausgabe und ALLE zugehörigen Artikel unwiderruflich!")
                if st.button("🗑️ Diese Ausgabe komplett löschen", type="primary"):
                    db.delete_issue_full(int(issue_id))
                    st.success("Ausgabe gelöscht!")
                    st.rerun()

        query = """
            SELECT a.id, a.title, a.pdf_page, g.name as Spiel, GROUP_CONCAT(DISTINCT f.name) as Fraktionen,
                   GROUP_CONCAT(DISTINCT auth.name) as Autoren, GROUP_CONCAT(DISTINCT r.name) as Rubriken
            FROM articles a LEFT JOIN games g ON a.game_id = g.id LEFT JOIN article_factions af ON a.id = af.article_id
            LEFT JOIN factions f ON af.faction_id = f.id LEFT JOIN article_authors aa ON a.id = aa.article_id
            LEFT JOIN authors auth ON aa.author_id = auth.id LEFT JOIN article_rubrics ar ON a.id = ar.article_id
            LEFT JOIN rubrics r ON ar.rubric_id = r.id WHERE a.issue_id = ? GROUP BY a.id
        """
        df_articles = db.get_all_as_df(query, (int(issue_id),))

        if not df_articles.empty:
            event_articles = st.dataframe(df_articles, use_container_width=True, hide_index=True, on_select="rerun",
                                          selection_mode="single-row", column_config={"id": None})
            sel_art_rows = event_articles.get("selection", {}).get("rows", [])

            if sel_art_rows:
                target_row = df_articles.iloc[sel_art_rows[0]]
                t_id = int(target_row['id'])

                st.divider()
                st.subheader(f"✏️ Artikel bearbeiten: {target_row['title']}")

                # --- HIER WIRD ES JETZT SCHÖN AUFGERÄUMT ---
                col1, col2 = st.columns([3, 1])
                with col1: comp.render_pdf_button(pdf_path, target_row['pdf_page'], key_suffix=f"dash_{t_id}")
                with col2: comp.render_delete_article_button(t_id, key_suffix=f"dash_{t_id}")

                comp.render_article_editor(t_id, target_row['title'], target_row['pdf_page'], key_suffix="dash")
        else:
            st.warning("Keine Artikel für diese Ausgabe gefunden.")
    else:
        if not edit_mode: st.info("👆 Wähle in der oberen Tabelle eine Ausgabe aus.")