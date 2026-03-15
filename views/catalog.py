import streamlit as st
import database as db
import pandas as pd
import components as comp  # NEU: Unsere Werkzeugkiste


def render():
    st.header("🗂️ Katalog-Browser")
    st.info(
        "Klicke auf einen Eintrag, um Artikel zu finden. Wähle **'[Ohne Zuordnung]'**, um gezielt Artikel ohne entsprechende Tags zu finden.")

    tab_games, tab_authors, tab_factions, tab_rubrics = st.tabs(
        ["🎲 Spiele", "✍️ Autoren", "🛡️ Fraktionen", "📑 Rubriken"])

    def show_catalog_section(query_master, query_arts_specific, query_arts_blank, cat_key):
        df_master = db.get_all_as_df(query_master)

        blank_row = pd.DataFrame([{"id": -1, "name": "[Ohne Zuordnung]"}])
        if not df_master.empty:
            df_master = pd.concat([blank_row, df_master], ignore_index=True)
        else:
            df_master = blank_row

        event = st.dataframe(
            df_master,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            column_config={"id": None},
            key=f"master_{cat_key}"
        )

        sel_rows = event.get("selection", {}).get("rows", [])
        if sel_rows:
            selected_id = int(df_master.iloc[sel_rows[0]]['id'])
            selected_name = df_master.iloc[sel_rows[0]]['name']

            st.divider()
            st.subheader(f"Artikel für: {selected_name}")

            if selected_id == -1:
                df_articles = db.get_all_as_df(query_arts_blank)
            else:
                df_articles = db.get_all_as_df(query_arts_specific, (selected_id,))

            if not df_articles.empty:
                art_event = st.dataframe(
                    df_articles[['WD', 'title', 'Spiel', 'pdf_page']],
                    use_container_width=True,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row",
                    key=f"arts_{cat_key}"
                )

                sel_art = art_event.get("selection", {}).get("rows", [])
                if sel_art:
                    art_row = df_articles.iloc[sel_art[0]]
                    pdf_path = df_articles.iloc[sel_art[0]]['pdf_path']
                    page = art_row['pdf_page']

                    # --- NEU: Zentrierter Aufruf über Components ---
                    comp.render_pdf_button(pdf_path, page, title=art_row['title'], wd_num=art_row['WD'],
                                           key_suffix=cat_key)
            else:
                st.warning(f"Keine Artikel gefunden für '{selected_name}'.")

    base_select = """
        SELECT a.id, a.title, i.number as WD, g.name as Spiel, a.pdf_page, i.pdf_path 
        FROM articles a 
        JOIN issues i ON a.issue_id = i.id 
        LEFT JOIN games g ON a.game_id = g.id 
    """

    with tab_games:
        q_master = "SELECT id, name FROM games ORDER BY name"
        q_arts_spec = base_select + "WHERE a.game_id = ? ORDER BY i.number DESC"
        q_arts_blank = base_select + "WHERE a.game_id IS NULL ORDER BY i.number DESC"
        show_catalog_section(q_master, q_arts_spec, q_arts_blank, "game")

    with tab_authors:
        q_master = "SELECT id, name FROM authors ORDER BY name"
        q_arts_spec = base_select + "JOIN article_authors rel ON a.id = rel.article_id WHERE rel.author_id = ? ORDER BY i.number DESC"
        q_arts_blank = base_select + "WHERE a.id NOT IN (SELECT article_id FROM article_authors) ORDER BY i.number DESC"
        show_catalog_section(q_master, q_arts_spec, q_arts_blank, "author")

    with tab_factions:
        q_master = "SELECT id, name FROM factions ORDER BY name"
        q_arts_spec = base_select + "JOIN article_factions rel ON a.id = rel.article_id WHERE rel.faction_id = ? ORDER BY i.number DESC"
        q_arts_blank = base_select + "WHERE a.id NOT IN (SELECT article_id FROM article_factions) ORDER BY i.number DESC"
        show_catalog_section(q_master, q_arts_spec, q_arts_blank, "faction")

    with tab_rubrics:
        q_master = "SELECT id, name FROM rubrics ORDER BY name"
        q_arts_spec = base_select + "JOIN article_rubrics rel ON a.id = rel.article_id WHERE rel.rubric_id = ? ORDER BY i.number DESC"
        q_arts_blank = base_select + "WHERE a.id NOT IN (SELECT article_id FROM article_rubrics) ORDER BY i.number DESC"
        show_catalog_section(q_master, q_arts_spec, q_arts_blank, "rubric")