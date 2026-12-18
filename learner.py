
import streamlit as st
import json
import pandas as pd
import plotly.express as px

from database import (
    join_challenge,
    get_learner_challenges,
    get_latest_submission,
    save_initial_submission,
    save_revised_submission
)

from ai_engine import evaluate_answer


def learner_dashboard():

    user = st.session_state["user"]

    learner_id = user["id"]
    learner_name = user["username"]

    st.header("Learner Workspace")
    st.caption(f"Welcome, {learner_name}")

    with st.expander(
        "Join a new challenge",
        expanded=True
    ):

        with st.form("join_form"):

            invite_code = st.text_input(
                "Invitation Code",
                placeholder="TB-XXXXXXXXXXXX"
            )

            if st.form_submit_button("Join Challenge"):

                success, message = join_challenge(
                    learner_id,
                    invite_code
                )

                if success:
                    st.session_state["joined"] = message
                    st.rerun()

                else:
                    st.error(message)

    if "joined" in st.session_state:
        st.success(st.session_state.pop("joined"))

    challenges = get_learner_challenges(learner_id)

    if not challenges:
        st.info(
            "Enter an invitation code to begin."
        )
        return

    challenge = st.selectbox(
        "Your Challenges",
        challenges,
        format_func=lambda x: x["title"]
    )

    challenge_id = challenge["id"]

    st.divider()
    st.subheader(challenge["title"])
    st.write(challenge["description"])

    st.info(
        f"Learning Objective: {challenge['objective']}"
    )

    st.caption(
        f"Evaluation Criteria: {challenge['criteria']}"
    )

    submission = get_latest_submission(
        learner_id,
        challenge_id
    )

    if submission is None:

        st.subheader("1. Your Initial Response")

        with st.form(f"initial_form_{challenge_id}"):

            answer = st.text_area(
                "How would you approach this problem?",
                height=180
            )

            if st.form_submit_button(
                "Get AI Coaching",
                type="primary"
            ):

                if len(answer.strip()) < 20:
                    st.warning(
                        "Provide a more detailed response."
                    )

                else:
                    with st.spinner(
                        "Analysing your reasoning..."
                    ):

                        try:
                            feedback = evaluate_answer(
                                challenge,
                                answer
                            )

                            save_initial_submission(
                                challenge_id,
                                learner_name,
                                answer,
                                json.dumps(feedback),
                                feedback["overall_score"],
                                learner_id
                            )

                            st.rerun()

                        except Exception:
                            st.error(
                                "Evaluation failed. "
                                "Please try again."
                            )

        return

    feedback = json.loads(
        submission["ai_feedback"]
    )

    st.subheader("1. Your Initial Response")
    st.write(submission["initial_answer"])

    st.divider()
    st.subheader("2. AI Coaching Feedback")

    st.metric(
        "Initial Reasoning Score",
        f"{feedback['overall_score']}/100"
    )

    st.markdown("**What you did well**")

    for strength in feedback["strengths"]:
        st.success(strength)

    st.markdown("**Areas to explore**")

    for item in feedback["improvements"]:
        st.info(item)

    st.markdown("**Guiding questions**")

    for i, question in enumerate(
        feedback["questions"], 1
    ):
        st.write(f"{i}. {question}")

    st.divider()
    st.subheader("3. Refine Your Thinking")

    if submission["revised_answer"] is None:

        with st.form(f"revise_form_{challenge_id}"):

            revised = st.text_area(
                "Rewrite your response",
                height=200
            )

            if st.form_submit_button(
                "Submit Revised Answer",
                type="primary"
            ):

                if len(revised.strip()) < 20:
                    st.warning(
                        "Provide a detailed response."
                    )

                elif revised.strip() == (
                    submission["initial_answer"].strip()
                ):
                    st.warning(
                        "Reflect on the feedback first."
                    )

                else:
                    with st.spinner(
                        "Evaluating your progress..."
                    ):

                        try:
                            result = evaluate_answer(
                                challenge,
                                revised,
                                guide=False
                            )

                            save_revised_submission(
                                submission["id"],
                                revised,
                                result["overall_score"],
                                learner_id,
                                json.dumps(result)
                            )

                            st.rerun()

                        except Exception as e:
                            st.error(f"Evaluation failed: {type(e).__name__}")
                            st.exception(e)

        return

    st.write(submission["revised_answer"])

    initial_score = submission["initial_score"]
    revised_score = submission["revised_score"]

    st.divider()
    st.subheader("4. Your Progress")

    a, b, c = st.columns(3)

    a.metric("Initial Score", initial_score)
    b.metric("Revised Score", revised_score)

    c.metric(
        "Score Change",
        f"{revised_score - initial_score:+.1f}"
    )

    if submission["revised_feedback"]:

        final = json.loads(
            submission["revised_feedback"]
        )

        records = []

        for skill, score in feedback["scores"].items():

            records.extend([
                {
                    "Skill": skill,
                    "Stage": "Initial",
                    "Score": score
                },
                {
                    "Skill": skill,
                    "Stage": "Revised",
                    "Score": final["scores"][skill]
                }
            ])

        fig = px.bar(
            pd.DataFrame(records),
            x="Skill",
            y="Score",
            color="Stage",
            barmode="group",
            range_y=[0, 10],
            color_discrete_map={
                "Initial": "#94A3B8",
                "Revised": "#0D9488"
            },
            title="Your Reasoning Skill Breakdown"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.markdown("**Final Feedback**")

        for strength in final["strengths"]:
            st.success(strength)

        for item in final["improvements"]:
            st.info(item)

    st.success("Coaching cycle completed!")

    st.caption(
        "Score changes reflect AI evaluation of "
        "these responses, not proven long-term "
        "improvement in thinking ability."
    )
