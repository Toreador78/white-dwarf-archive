import streamlit as st
import database as db

MONTHS = ["Januar", "Februar", "März", "April", "Mai", "Juni",
          "Juli", "August", "September", "Oktober", "November", "Dezember"]


def render():
    st.header("🧙 White Dwarf Wizard")

    if 'w_step' not in st.session_state:
        st.session_state.w_step = 1

    # --- SCHRITT 1 ---
    if st.session_state.w_step == 1:
        st.subheader("Schritt 1: Ausgabe anlegen")
        latest = db.get_latest_issue()
        def_num = (latest[0] + 1) if latest else 1
        def_month_idx = (latest[2] % 12) if latest else 0
        def_year = latest[1] if (latest and latest[2] < 12) else (latest[1] + 1 if latest else 2026)

        with st.form("issue_form"):
            c1, c2, c3 = st.columns(3)
            num = c1.number_input("WD Nummer", value=def_num)
            year = c2.number_input("Jahr", value=def_year)
            month_name = c3.selectbox("Monat", MONTHS, index=def_month_idx)
            path = st.text_input("Pfad zum PDF (lokal)")

            if st.form_submit_button("Ausgabe erstellen"):
                res = db.save_issue(num, year, MONTHS.index(month_name) + 1, path)
                if res == "ERROR_DUPLICATE":
                    st.error(f"Die Ausgabe #{num} existiert bereits!")
                else:
                    st.session_state.current_issue_id = res
                    st.session_state.w_step = 1.5  # NEU: Der Zwischenschritt
                    st.rerun()

    # --- SCHRITT 1.5: WEICHE ---
    elif st.session_state.w_step == 1.5:
        st.success("✅ Ausgabe erfolgreich angelegt!")
        st.subheader("Wie möchtest du die Artikel eintragen?")

        colA, colB = st.columns(2)
        with colA:
            st.info("Eignet sich für einzelne Artikel oder feingranulare Auswahl.")
            if st.button("🧙 Manuell (mit dem Wizard fortfahren)", use_container_width=True):
                st.session_state.w_step = 2
                st.rerun()
        with colB:
            st.info("Eignet sich für ein ganzes Inhaltsverzeichnis oder KI-Import.")
            if st.button("⚡ Listen-Modus (zur Schnelleingabe wechseln)", type="primary", use_container_width=True):
                st.session_state.w_step = 1  # Wizard resetten
                st.session_state.nav = "⚡ Schnelleingabe"  # Navigation umschalten
                st.rerun()

    # --- SCHRITT 2 (Bleibt komplett wie bisher) ---
    elif st.session_state.w_step == 2:
        st.subheader("Schritt 2: Artikel hinzufügen")

        all_games = db.get_list_of("games")
        all_authors = db.get_list_of("authors")
        all_factions = db.get_list_of("factions")
        all_rubrics = db.get_list_of("rubrics")

        with st.form("article_form", clear_on_submit=True):
            title = st.text_input("Artikel Titel")
            page = st.number_input("Seite im PDF", min_value=1)

            st.markdown("---")
            game_sel = st.selectbox("Bestehendes Spiel", [""] + all_games)
            game_new = st.text_input("Oder neues Spiel:")

            colA, colB, colC = st.columns(3)
            with colA:
                auth_sel = st.multiselect("Bestehende Autoren", all_authors)
                auth_new = st.text_input("Neue Autoren (Kommata)")
            with colB:
                fac_sel = st.multiselect("Bestehende Fraktionen", all_factions)
                fac_new = st.text_input("Neue Fraktionen (Kommata)")
            with colC:
                rub_sel = st.multiselect("Bestehende Rubriken", all_rubrics)
                rub_new = st.text_input("Neue Rubriken (Kommata)")

            if st.form_submit_button("Artikel speichern"):
                if not title.strip():
                    st.warning("Bitte einen Titel eingeben.")
                else:
                    final_game = game_new.strip() if game_new.strip() else game_sel
                    g_id = db.get_or_create_id("games", "name", final_game)
                    a_ids = [db.get_or_create_id("authors", "name", x) for x in auth_sel]
                    if auth_new.strip(): a_ids += [db.get_or_create_id("authors", "name", x.strip()) for x in
                                                   auth_new.split(",") if x.strip()]
                    f_ids = [db.get_or_create_id("factions", "name", x) for x in fac_sel]
                    if fac_new.strip(): f_ids += [db.get_or_create_id("factions", "name", x.strip()) for x in
                                                  fac_new.split(",") if x.strip()]
                    r_ids = [db.get_or_create_id("rubrics", "name", x) for x in rub_sel]
                    if rub_new.strip(): r_ids += [db.get_or_create_id("rubrics", "name", x.strip()) for x in
                                                  rub_new.split(",") if x.strip()]

                    success = db.save_article(st.session_state.current_issue_id, title.strip(), page, g_id,
                                              list(set(a_ids)), list(set(f_ids)), list(set(r_ids)))

                    if success:
                        st.success(f"Artikel '{title}' erfolgreich hinzugefügt!")
                    else:
                        st.error("Fehler: Duplikat.")

        if st.button("Wizard beenden / Zurücksetzen"):
            st.session_state.w_step = 1
            st.rerun()