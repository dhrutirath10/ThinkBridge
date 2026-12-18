
import streamlit as st
from database import add_challenge, get_challenges, get_submissions


def coach_dashboard():

    st.header("Coach Workspace")
    st.caption("Shape how learners think, without telling them what to think.")

    challenges = get_challenges()
    submissions = get_submissions()

    col1, col2, col3 = st.columns(3)

    col1.metric("Challenges Created", len(challenges))
    col2.metric("Learner Submissions", len(submissions))

    completed = sum(
        1 for s in submissions
        if s["revised_answer"]
    )

    col3.metric("Completed Coaching Cycles", completed)

    tab1, tab2, tab3 = st.tabs([
        "Create Challenge",
        "My Challenges",
        "Learner Progress"
    ])

    with tab1:

        st.subheader("Design a thinking challenge")

        with st.form("challenge_form", clear_on_submit=True):

            title = st.text_input(
                "Challenge Title",
                placeholder="Making evidence-based decisions"
            )

            description = st.text_area(
                "Problem Statement",
                placeholder="Describe a scenario for the learner..."
            )

            objective = st.text_area(
                "Learning Objective",
                placeholder="What thinking skill should the learner develop?"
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
                    "Evidence-Based Reasoning"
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
                    st.error("Please complete all fields.")

                else:
                    add_challenge(
                        title.strip(),
                        description.strip(),
                        objective.strip(),
                        ", ".join(criteria)
                    )

                    st.success("Challenge published successfully!")
                    st.rerun()

    with tab2:

        st.subheader("Published Challenges")

        if not challenges:
            st.info("No challenges created yet.")

        for challenge in challenges:

            with st.expander(challenge["title"]):

                st.markdown("**Problem Statement**")
                st.write(challenge["description"])

                st.markdown("**Learning Objective**")
                st.write(challenge["objective"])

                st.markdown("**Evaluation Criteria**")
                st.write(challenge["criteria"])

                st.caption(
                    f"Created: {challenge['created_at']}"
                )

    with tab3:

        st.subheader("Learner Progress")

        if not submissions:
            st.info("Learner progress will appear here once challenges are attempted.")

        for submission in submissions:

            with st.expander(
                f"{submission['learner_name']} - {submission['title']}"
            ):

                col1, col2 = st.columns(2)

                col1.metric(
                    "Initial Score",
                    submission["initial_score"]
                    if submission["initial_score"] is not None
                    else "Pending"
                )

                col2.metric(
                    "Revised Score",
                    submission["revised_score"]
                    if submission["revised_score"] is not None
                    else "Pending"
                )
