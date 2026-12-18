
import streamlit as st
import json

from database import (
    get_challenges,
    save_initial_submission,
    save_revised_submission
)

from ai_engine import evaluate_answer


def learner_dashboard():

    st.header("Learner Workspace")

    st.caption(
        "Explore challenges, question your assumptions "
        "and strengthen your reasoning."
    )

    learner_name = st.session_state["user"]["username"]
    st.caption(f"Learning as {learner_name}")

    challenges = get_challenges()

    if not challenges:
        st.info("No challenges are available yet.")
        return

    challenge = st.selectbox(
        "Choose a Challenge",
        challenges,
        format_func=lambda x: x["title"]
    )

    cycle_key = f"{learner_name.strip()}_{challenge['id']}"

    if st.session_state.get("cycle_key") != cycle_key:
        st.session_state["cycle_key"] = cycle_key

        for key in [
            "feedback",
            "submission_id",
            "initial_score",
            "final_result"
        ]:
            st.session_state.pop(key, None)

    st.divider()

    st.subheader(challenge["title"])

    st.write(challenge["description"])

    st.info(
        f"Learning Objective: {challenge['objective']}"
    )

    st.caption(
        f"Evaluation Criteria: {challenge['criteria']}"
    )

    st.subheader("1. Your Initial Response")

    initial_answer = st.text_area(
        "How would you approach this problem?",
        height=180,
        key=f"initial_{cycle_key}",
        disabled="feedback" in st.session_state
    )

    if st.button(
        "Get AI Coaching",
        type="primary",
        disabled="feedback" in st.session_state
    ):

        if not learner_name.strip():
            st.warning("Please enter your name.")

        elif len(initial_answer.strip()) < 20:
            st.warning(
                "Please provide a more detailed response."
            )

        else:
            with st.spinner("Analysing your reasoning..."):

                try:
                    feedback = evaluate_answer(
                        challenge,
                        initial_answer
                    )

                    submission_id = save_initial_submission(
                        challenge["id"],
                        learner_name.strip(),
                        initial_answer,
                        json.dumps(feedback),
                        feedback["overall_score"]
                    )

                    st.session_state["feedback"] = feedback

                    st.session_state["submission_id"] = (
                        submission_id
                    )

                    st.session_state["initial_score"] = (
                        feedback["overall_score"]
                    )

                    st.rerun()

                except Exception as e:
                    st.error(f"AI evaluation failed: {type(e).__name__}")
                    st.exception(e)
                    

    if "feedback" in st.session_state:

        feedback = st.session_state["feedback"]

        st.divider()

        st.subheader("2. AI Coaching Feedback")

        st.metric(
            "Initial Reasoning Score",
            f"{feedback['overall_score']}/100"
        )

        st.markdown("### What you did well")

        for strength in feedback["strengths"]:
            st.success(strength)

        st.markdown("### Areas to explore")

        for improvement in feedback["improvements"]:
            st.info(improvement)

        st.markdown("### Think a little deeper")

        for i, question in enumerate(
            feedback["questions"], 1
        ):
            st.write(f"{i}. {question}")

        st.divider()

        st.subheader("3. Refine Your Thinking")

        revised_answer = st.text_area(
            "Rewrite your answer using your reflections.",
            height=200,
            key=f"revised_{cycle_key}",
            disabled="final_result" in st.session_state
        )

        if st.button(
            "Submit Revised Answer",
            type="primary",
            disabled="final_result" in st.session_state
        ):

            if len(revised_answer.strip()) < 20:
                st.warning(
                    "Please provide a detailed revised answer."
                )

            elif revised_answer.strip() == initial_answer.strip():
                st.warning(
                    "Try reflecting on the feedback "
                    "before submitting again."
                )

            else:
                with st.spinner(
                    "Evaluating your revised reasoning..."
                ):

                    try:
                        result = evaluate_answer(
                            challenge,
                            revised_answer,
                            guide=False
                        )

                        save_revised_submission(
                            st.session_state["submission_id"],
                            revised_answer,
                            result["overall_score"]
                        )

                        st.session_state["final_result"] = result

                        st.rerun()

                    except Exception:
                        st.error(
                            "Evaluation failed. Please try again."
                        )

    if "final_result" in st.session_state:

        result = st.session_state["final_result"]

        initial = st.session_state["initial_score"]
        revised = result["overall_score"]

        improvement = round(revised - initial, 1)

        st.divider()

        st.subheader("4. Your Progress")

        col1, col2, col3 = st.columns(3)

        col1.metric("Initial Score", initial)

        col2.metric("Revised Score", revised)

        col3.metric(
            "Score Change",
            f"{improvement:+.1f} points"
        )

        st.markdown("### Final Feedback")

        for strength in result["strengths"]:
            st.success(strength)

        for item in result["improvements"]:
            st.info(item)

        st.caption(
            "AI-generated scores are indicative, "
            "not a definitive measure of ability."
        )

        st.success("Coaching cycle completed!")
