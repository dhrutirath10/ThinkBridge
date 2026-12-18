
import streamlit as st
import pandas as pd
import plotly.express as px

from database import (
    add_challenge,
    get_challenges,
    get_submissions
)


def coach_dashboard():

    coach_id = st.session_state["user"]["id"]

    st.header("Coach Workspace")
    st.caption(
        "Shape how learners think, "
        "without telling them what to think."
    )

    challenges = get_challenges(coach_id)
    submissions = get_submissions(coach_id)

    completed = [
        s for s in submissions
        if s["revised_score"] is not None
    ]

    avg_improvement = (
        sum(
            s["revised_score"] - s["initial_score"]
            for s in completed
        ) / len(completed)
        if completed else 0
    )

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Challenges", len(challenges))
    c2.metric("Attempts", len(submissions))
    c3.metric("Completed", len(completed))
    c4.metric(
        "Average Score Change",
        f"{avg_improvement:+.1f}"
    )

    if "published_code" in st.session_state:
        st.success("Challenge published successfully!")
        st.write("Invitation code:")
        st.code(
            st.session_state.pop("published_code"),
            language=None
        )

    tab1, tab2, tab3 = st.tabs([
        "Create Challenge",
        "My Challenges",
        "Learner Insights"
    ])

    with tab1:

        st.subheader("Design a thinking challenge")

        with st.form(
            "challenge_form",
            clear_on_submit=True
        ):

            title = st.text_input("Challenge Title")

            description = st.text_area(
                "Problem Statement"
            )

            objective = st.text_area(
                "Learning Objective"
            )

            criteria = st.multiselect(
                "Evaluation Criteria",
                [
                    "Clarity",
                    "Critical Thinking",
                    "Evidence-Based Reasoning",
                    "Alternative Perspectives",
                    "Problem Solving",
                    "Decision Making"
                ],
                default=[
                    "Critical Thinking",
                    "Evidence-Based Reasoning",
                    "Alternative Perspectives"
                ]
            )

            submitted = st.form_submit_button(
                "Publish Challenge",
                type="primary"
            )

            if submitted:

                if not all([
                    title.strip(),
                    description.strip(),
                    objective.strip(),
                    criteria
                ]):
                    st.error("Complete all fields.")

                else:
                    code = add_challenge(
                        title.strip(),
                        description.strip(),
                        objective.strip(),
                        ", ".join(criteria),
                        coach_id
                    )

                    st.session_state[
                        "published_code"
                    ] = code

                    st.rerun()

    with tab2:

        st.subheader("Your Published Challenges")

        if not challenges:
            st.info("Create your first challenge.")

        for challenge in challenges:

            with st.expander(challenge["title"]):

                st.markdown("**Invitation Code**")

                st.code(
                    challenge["invite_code"],
                    language=None
                )

                st.markdown("**Problem Statement**")
                st.write(challenge["description"])

                st.markdown("**Learning Objective**")
                st.write(challenge["objective"])

                st.markdown("**Evaluation Criteria**")
                st.write(challenge["criteria"])

    with tab3:

        st.subheader("Learner Insights")

        if not submissions:
            st.info(
                "Insights will appear when learners "
                "attempt your challenges."
            )

        if completed:

            records = []

            for s in completed:

                label = (
                    f"{s['learner_name']} - "
                    f"Attempt {s['id']}"
                )

                records.extend([
                    {
                        "Learner": label,
                        "Stage": "Initial",
                        "Score": s["initial_score"]
                    },
                    {
                        "Learner": label,
                        "Stage": "Revised",
                        "Score": s["revised_score"]
                    }
                ])

            df = pd.DataFrame(records)

            fig = px.bar(
                df,
                x="Learner",
                y="Score",
                color="Stage",
                barmode="group",
                range_y=[0, 100],
                color_discrete_map={
                    "Initial": "#94A3B8",
                    "Revised": "#0D9488"
                },
                title="Reasoning Progress"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        for s in submissions:

            with st.expander(
                f"{s['learner_name']} - {s['title']}"
            ):

                a, b = st.columns(2)

                a.metric(
                    "Initial Score",
                    s["initial_score"]
                )

                b.metric(
                    "Revised Score",
                    s["revised_score"]
                    if s["revised_score"] is not None
                    else "Pending"
                )

        st.caption(
            "Scores are AI-generated indicators "
            "of reasoning quality, not validated "
            "measurements of cognitive ability."
        )
