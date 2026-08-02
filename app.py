import streamlit as st
import services as srv

# Page Setup
st.set_page_config(
    page_title="Skinalyze",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize Session States
if 'current_page' not in st.session_state:
    st.session_state.current_page = 'HOME'

if 'assessment_data' not in st.session_state:
    st.session_state.assessment_data = None

if 'history' not in st.session_state:
    st.session_state.history = []

if 'show_validation_modal' not in st.session_state:
    st.session_state.show_validation_modal = False

if 'selected_export_ids' not in st.session_state:
    st.session_state.selected_export_ids = []


# ==========================================
# MODALS & DIALOGS
# ==========================================

@st.dialog("Validation Alert")
def show_validation_dialog():
    """Modal triggered when skin type or issue is missing."""
    st.warning("You need to fill in both the skin type and skin concern.")
    if st.button("OK", use_container_width=True):
        st.session_state.show_validation_modal = False
        st.rerun()

@st.dialog("Skin Type Guide")
def show_skin_type_info():
    """Helper guide for unknown skin types."""
    st.markdown("""
    * **Oily:** Excess sebum production, shiny appearance, prone to enlarged pores.
    * **Dry:** Tight feeling, flaking, dullness, needs deep hydration.
    * **Combination:** Oily T-zone (forehead, nose, chin) with dry/normal cheeks.
    * **Sensitive:** Redness, stinging, easily reactive to active ingredients.
    * **Normal:** Balanced moisture and oil, rarely experiences breakouts.
    """)

@st.dialog("Skin Concerns Guide")
def show_skin_issue_info():
    """Helper guide for unknown skin concerns."""
    st.markdown("""
    * **Acne / Breakouts:** Active blemishes, blackheads, whiteheads, clogged pores.
    * **Hyperpigmentation:** Dark spots, sun spots, post-acne scarring, uneven tone.
    * **Aging / Fine Lines:** Loss of elasticity, wrinkles, firmness concerns.
    * **Redness / Inflammation:** Irritation, rosacea symptoms, impaired skin barrier.
    * **Dehydration:** Temporary lack of surface water content regardless of skin type.
    """)


# ==========================================
# SIDEBAR NAVIGATION
# ==========================================
st.sidebar.title("Skinalyze ✨")

# Return Home button when inside sub-flows
if st.session_state.current_page in ['ASSESSMENT', 'RESULTS']:
    if st.sidebar.button("🏠 Return Home", use_container_width=True):
        st.session_state.current_page = 'HOME'
        st.rerun()
    st.sidebar.divider()

nav_options = ["HOME", "RECENT", "MORE"]
current_nav_default = st.session_state.current_page if st.session_state.current_page in nav_options else "HOME"

selected_tab = st.sidebar.radio(
    "Navigation",
    options=nav_options,
    index=nav_options.index(current_nav_default)
)

if selected_tab != current_nav_default:
    st.session_state.current_page = selected_tab
    st.rerun()


# ==========================================
# PAGE 1: HOME
# ==========================================
if st.session_state.current_page == 'HOME':
    st.title("Skinalyze")
    st.markdown("### **Recommendations with product-focused clarity.**")
    st.divider()

    with st.container(border=True):
        st.subheader("How to get a recommendation?")
        st.markdown(
            """
            1. **Select your skin type and main concern.**
            2. **See product suggestions grouped by routine category.**
            3. **Export only the items you want in a polished PDF.**
            """
        )

    st.write("")
    st.write("**Press the button below to start**")
    
    if st.button("Begin", type="primary", use_container_width=True):
        st.session_state.current_page = "ASSESSMENT"
        st.rerun()


# ==========================================
# PAGE 2 & 3: ASSESSMENT & VALIDATION
# ==========================================
elif st.session_state.current_page == 'ASSESSMENT':
    st.title("Quick assessment — tell us about your skin")
    st.write("Please fill in the blanks below.")

    if st.session_state.show_validation_modal:
        show_validation_dialog()

    try:
        skin_types_df = srv.fetch_data('SELECT * FROM skin_type ORDER BY skin_type_name')
        skin_issues_df = srv.fetch_data('SELECT * FROM skin_issue ORDER BY issue_name')
    except Exception as e:
        st.error("Error loading database options. Ensure skincare.db is present.")
        st.stop()

    with st.form("assessment_form", border=True):
        user_label = st.text_input("Label (optional):", placeholder="e.g. Morning Routine, Sample Profile")

        st.markdown("---")

        st.write("**Your skin type:**")
        type_options = {row['skin_type_id']: row['skin_type_name'] for _, row in skin_types_df.iterrows()}
        selected_type = st.selectbox(
            "Skin Type Select",
            options=[None] + list(type_options.keys()),
            format_func=lambda x: "-- Select Skin Type --" if x is None else type_options[x],
            label_visibility="collapsed"
        )
        
        type_help_btn = st.form_submit_button("If you do not know which skin type you are, click here.", type="secondary")

        st.markdown("---")

        st.write("**Primary skin issue:**")
        issue_options = {row['issue_id']: row['issue_name'] for _, row in skin_issues_df.iterrows()}
        selected_issue = st.selectbox(
            "Skin Concern Select",
            options=[None] + list(issue_options.keys()),
            format_func=lambda x: "-- Select Skin Concern --" if x is None else issue_options[x],
            label_visibility="collapsed"
        )

        issue_help_btn = st.form_submit_button("If you do not know which skin concern you have, click here.", type="secondary")

        st.markdown("---")
        st.write("Press the button below to get start process.")

        submit_btn = st.form_submit_button("Get Recommendation", type="primary", use_container_width=True)

        if type_help_btn:
            show_skin_type_info()
        elif issue_help_btn:
            show_skin_issue_info()
        elif submit_btn:
            if selected_type is None or selected_issue is None:
                st.session_state.show_validation_modal = True
                st.rerun()
            else:
                recommendations_df = srv.get_recommendations(selected_type, selected_issue)
                
                type_name = type_options[selected_type]
                issue_name = issue_options[selected_issue]
                final_label = user_label.strip() if user_label.strip() else f"{type_name}_{issue_name}"

                st.session_state.assessment_data = {
                    'label': final_label,
                    'skin_type_id': selected_type,
                    'skin_type_name': type_name,
                    'issue_id': selected_issue,
                    'skin_issue_name': issue_name,
                    'results': recommendations_df
                }

                st.session_state.selected_export_ids = recommendations_df['product_id'].tolist() if not recommendations_df.empty else []

                st.session_state.history.append({
                    'label': final_label,
                    'skin_type': type_name,
                    'skin_issue': issue_name,
                    'type_id': selected_type,
                    'issue_id': selected_issue
                })

                st.session_state.current_page = 'RESULTS'
                st.rerun()


# ==========================================
# PAGE 4 & 5: REVIEW RECOMMENDATIONS
# ==========================================
elif st.session_state.current_page == 'RESULTS':
    st.title("Review Recommendations")

    st.info(
        "DISCLAIMER: This website does not own or sponsor any of the brands shown. "
        "Product details were sourced from open public datasets and independent sources."
    )

    if st.button("Redo Assessment", type="secondary"):
        st.session_state.current_page = 'ASSESSMENT'
        st.rerun()

    st.divider()

    data = st.session_state.assessment_data
    if data is None or data['results'].empty:
        st.warning("No recommendations available. Please run the assessment first.")
    else:
        results_df = data['results']

        st.subheader("Choose which products to include in the export.")

        selected_ids = set(st.session_state.selected_export_ids)
        
        col_export_left, col_export_right = st.columns([3, 1])

        with col_export_left:
            for _, row in results_df.iterrows():
                pid = row['product_id']
                p_name = row['product_name']
                is_checked = st.checkbox(
                    p_name,
                    value=(pid in selected_ids),
                    key=f"export_check_{pid}"
                )
                if is_checked:
                    selected_ids.add(pid)
                else:
                    selected_ids.discard(pid)

        st.session_state.selected_export_ids = list(selected_ids)
        export_df = results_df[results_df['product_id'].isin(st.session_state.selected_export_ids)]

        with col_export_right:
            if not export_df.empty:
                pdf_bytes = srv.generate_pdf(
                    data['label'],
                    data['skin_type_name'],
                    data['skin_issue_name'],
                    export_df
                )
                st.download_button(
                    label="Export",
                    data=pdf_bytes,
                    file_name=f"Skinalyze_{data['label']}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True
                )
            else:
                st.button("Export", disabled=True, use_container_width=True)

        st.divider()

        categories = results_df['category_name'].unique()
        for cat in categories:
            st.header(cat)
            cat_products = results_df[results_df['category_name'] == cat]

            for _, p_row in cat_products.iterrows():
                with st.container(border=True):
                    st.subheader(p_row['product_name'])
                    
                    ingredients = p_row['active_ingredients'] if p_row['active_ingredients'] else "Not listed"
                    st.markdown(f"**main ingredient:** {ingredients}")
                    
                    if p_row['description']:
                        st.caption(p_row['description'])


# ==========================================
# PAGE 6: RECENT INPUTS
# ==========================================
elif st.session_state.current_page == 'RECENT':
    st.title("Recent Inputs")
    st.markdown("Your last 24 hours of recommendation activity.")

    if not st.session_state.history:
        st.info("No recent recommendation activity recorded yet.")
    else:
        col_hdr1, col_hdr2, col_hdr3 = st.columns([2, 3, 1])
        with col_hdr1:
            st.markdown("**Label**")
        with col_hdr2:
            st.markdown("**Input (Skin_type, Skin_issue)**")
        with col_hdr3:
            st.markdown("**Recommendation**")

        st.divider()

        for idx, entry in enumerate(reversed(st.session_state.history)):
            c1, c2, c3 = st.columns([2, 3, 1])
            with c1:
                st.write(entry['label'])
            with c2:
                st.write(f"{entry['skin_type']}, {entry['skin_issue']}")
            with c3:
                if st.button("GET", key=f"get_btn_{idx}", type="secondary"):
                    rec_df = srv.get_recommendations(entry['type_id'], entry['issue_id'])
                    st.session_state.assessment_data = {
                        'label': entry['label'],
                        'skin_type_id': entry['type_id'],
                        'skin_type_name': entry['skin_type'],
                        'issue_id': entry['issue_id'],
                        'skin_issue_name': entry['skin_issue'],
                        'results': rec_df
                    }
                    st.session_state.selected_export_ids = rec_df['product_id'].tolist() if not rec_df.empty else []
                    st.session_state.current_page = 'RESULTS'
                    st.rerun()


# ==========================================
# PAGE 7: MORE (Information Hub)
# ==========================================
elif st.session_state.current_page == 'MORE':
    st.title("Information Hub")
    st.markdown("Here is where more info on the application is located.")

    st.divider()

    with st.expander("Credit", expanded=True):
        st.write("Skinalyze is developed as an interactive skincare recommendation engine.")
        st.write("Data sources and UI specs are derived from open public datasets and product sheets.")

    with st.expander("Database"):
        try:
            counts = srv.get_system_counts()
            col_db1, col_db2, col_db3, col_db4 = st.columns(4)
            col_db1.metric("Products", counts['products'])
            col_db2.metric("Categories", counts['categories'])
            col_db3.metric("Skin Types", counts['types'])
            col_db4.metric("Skin Issues", counts['issues'])
        except Exception:
            st.error("Unable to load database metrics. Check database connection.")

    with st.expander("Skintype characteristics"):
        st.markdown("""
        * **Oily Skin:** Characterized by excess sebum production, enlarged pores, and persistent shine. Benefits from lightweight hydrators and non-comedogenic formulas.
        * **Dry Skin:** Lacks natural lipid production, prone to flaking, tightness, and dullness. Requires barrier-repair creams and rich emollients.
        * **Combination Skin:** Oily across the T-zone (forehead, nose, chin) while cheeks remain dry or normal.
        * **Sensitive Skin:** Reacts easily to fragrances and actives, showing redness or burning sensations.
        * **Normal Skin:** Balanced oil and moisture levels with minimal sensitivity.
        """)

    with st.expander("Skin Issues characteristics"):
        st.markdown("""
        * **Acne & Breakouts:** Caused by clogged pores, excess sebum, and bacterial growth. Responds well to Salicylic Acid and Niacinamide.
        * **Hyperpigmentation:** Dark spots and uneven skin tone from sun damage or post-acne inflammation. Treated with Vitamin C and Alpha Arbutin.
        * **Barrier Weakness / Sensitivity:** Weakened outer skin barrier causing irritation and redness. Responds well to Ceramides and Centella Asiatica.
        * **Dehydration:** Temporary water loss causing fine lines and tightness. Treated with Hyaluronic Acid and Glycerin.
        """)