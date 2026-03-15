import streamlit as st
import database as db
import components as comp  # NEU


def render():
    st.header("Globales Archiv")
    search = st.text_input("Suchen (Titel, Spiel, Fraktion, Autor, Rubrik...):", "")

    query = """
    SELECT a.id, a.title, i.number as WD, a.pdf_page, g.name as Spiel, 
           GROUP_CONCAT(DISTINCT f.name) as Fraktionen, GROUP_CONCAT(DISTINCT auth.name) as Autoren,
           GROUP_CONCAT(DISTINCT r.name) as Rubriken, i.pdf_path
    FROM articles a JOIN issues i ON a.issue_id = i.id LEFT JOIN games g ON a.game_id = g.id
    LEFT JOIN article_factions af ON a.id = af.article_id LEFT JOIN factions f ON af.faction_id = f.id
    LEFT JOIN article_authors aa ON a.id = aa.article_id LEFT JOIN authors auth ON aa.author_id = auth.id
    LEFT JOIN article_rubrics ar ON a.id = ar.article_id LEFT JOIN rubrics r ON ar.rubric_id = r.id
    GROUP BY a.id
    """
    df = db.get_all_as_df(query)

    if search:
        df = df[df.apply(lambda row: search.lower() in row.astype(str).str.lower().values, axis=1)]

    st.info("Klicke in der Tabelle auf eine Zeile, um den Artikel im Detail zu bearbeiten oder zu öffnen.")

    event = st.dataframe(df, use_container_width=True, hide_index=True, column_config={"id": None, "pdf_path": None},
                         on_select="rerun", selection_mode="single-row")
    selected_rows = event.get("selection", {}).get("rows", [])

    if selected_rows:
        row_data = df.iloc[selected_rows[0]]
        t_id = int(row_data['id'])

        st.divider()
        st.subheader(f"✏️ Aktion für: {row_data['title']} (WD #{row_data['WD']})")

        # --- HIER AUCH: KOMPONENTEN NUTZEN ---
        col1, col2 = st.columns([3, 1])
        with col1: comp.render_pdf_button(row_data['pdf_path'], row_data['pdf_page'], key_suffix=f"arch_{t_id}")
        with col2: comp.render_delete_article_button(t_id, key_suffix=f"arch_{t_id}")

        comp.render_article_editor(t_id, row_data['title'], row_data['pdf_page'], key_suffix="arch")