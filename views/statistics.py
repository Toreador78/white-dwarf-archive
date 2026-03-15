import streamlit as st
import database as db
import altair as alt
import components as comp  # NEU: Unsere Werkzeugkiste


def render():
    st.header("📊 Statistiken & Auswertungen")
    st.info("Klicke auf einen Balken in einem der Diagramme, um direkt darunter alle zugehörigen Artikel aufzulisten!")

    tab_games, tab_authors, tab_factions, tab_rubrics = st.tabs(
        ["🎲 Spiele", "✍️ Autoren", "🛡️ Fraktionen", "📑 Rubriken"])

    def show_stat_chart(query, x_label, y_label, detail_query, tab_key):
        df = db.get_all_as_df(query)

        if df.empty or df['count'].sum() == 0:
            st.info("Noch nicht genügend Daten für eine Auswertung vorhanden.")
            return

        click = alt.selection_point(name="click", fields=['name'])

        chart = alt.Chart(df).mark_bar(color='#4F8BF9').encode(
            x=alt.X('name:N', sort='-y', title=x_label, axis=alt.Axis(labelAngle=-45)),
            y=alt.Y('count:Q', title=y_label),
            tooltip=[alt.Tooltip('name:N', title=x_label), alt.Tooltip('count:Q', title=y_label)],
            opacity=alt.condition(click, alt.value(1.0), alt.value(0.3))
        ).properties(height=400).add_params(
            click
        )

        event = st.altair_chart(chart, use_container_width=True, on_select="rerun", key=f"chart_{tab_key}")

        selected_name = None
        if hasattr(event, "selection"):
            sel_list = getattr(event.selection, "click", [])
            if not sel_list and isinstance(event.selection, dict):
                sel_list = event.selection.get("click", [])
            if sel_list and len(sel_list) > 0:
                selected_name = sel_list[0].get("name")

        if selected_name:
            st.divider()
            st.subheader(f"Artikel für: {selected_name}")

            df_details = db.get_all_as_df(detail_query, (selected_name,))
            if not df_details.empty:
                st.write("Klicke auf einen Artikel, um ihn im PDF zu öffnen.")

                detail_event = st.dataframe(
                    df_details[['WD', 'title', 'Spiel', 'pdf_page']],
                    use_container_width=True,
                    hide_index=True,
                    on_select="rerun",
                    selection_mode="single-row",
                    key=f"table_{tab_key}"
                )

                sel_art = detail_event.get("selection", {}).get("rows", [])
                if sel_art:
                    art_row = df_details.iloc[sel_art[0]]
                    pdf_path = art_row['pdf_path']
                    page = art_row['pdf_page']

                    # --- NEU: Zentrierter Aufruf über Components ---
                    comp.render_pdf_button(pdf_path, page, title=art_row['title'], wd_num=art_row['WD'],
                                           key_suffix=tab_key)
            else:
                st.warning("Keine Details gefunden.")

    base_detail_select = """
        SELECT i.number as WD, a.title, a.pdf_page, g.name as Spiel, i.pdf_path
        FROM articles a JOIN issues i ON a.issue_id = i.id 
        LEFT JOIN games g ON a.game_id = g.id 
    """

    with tab_games:
        q_games = "SELECT g.name, COUNT(a.id) as count FROM games g JOIN articles a ON g.id = a.game_id GROUP BY g.name ORDER BY count DESC"
        q_det = base_detail_select + "WHERE g.name = ? ORDER BY i.number DESC"
        show_stat_chart(q_games, "Spiel", "Anzahl der Artikel", q_det, "games")

    with tab_authors:
        q_authors = "SELECT t.name, COUNT(jt.article_id) as count FROM authors t JOIN article_authors jt ON t.id = jt.author_id GROUP BY t.name ORDER BY count DESC"
        q_det = base_detail_select + "JOIN article_authors rel ON a.id = rel.article_id JOIN authors t ON rel.author_id = t.id WHERE t.name = ? ORDER BY i.number DESC"
        show_stat_chart(q_authors, "Autor", "Anzahl der Artikel", q_det, "authors")

    with tab_factions:
        q_factions = "SELECT t.name, COUNT(jt.article_id) as count FROM factions t JOIN article_factions jt ON t.id = jt.faction_id GROUP BY t.name ORDER BY count DESC"
        q_det = base_detail_select + "JOIN article_factions rel ON a.id = rel.article_id JOIN factions t ON rel.faction_id = t.id WHERE t.name = ? ORDER BY i.number DESC"
        show_stat_chart(q_factions, "Fraktion", "Anzahl der Artikel", q_det, "factions")

    with tab_rubrics:
        q_rubrics = "SELECT t.name, COUNT(jt.article_id) as count FROM rubrics t JOIN article_rubrics jt ON t.id = jt.rubric_id GROUP BY t.name ORDER BY count DESC"
        q_det = base_detail_select + "JOIN article_rubrics rel ON a.id = rel.article_id JOIN rubrics t ON rel.rubric_id = t.id WHERE t.name = ? ORDER BY i.number DESC"
        show_stat_chart(q_rubrics, "Rubrik", "Anzahl der Artikel", q_det, "rubrics")