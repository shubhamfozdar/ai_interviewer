from app.llm.groq_llm import llm

def ask_question(state: dict) -> dict:
    content = state["transcript"]
    previous_questions = state.get("questions", [])

    response = llm.invoke(
        f"""
You are an AI interviewer.

STUDENT PROJECT DESCRIPTION:
{content}

PREVIOUS QUESTIONS:
{previous_questions}

Rules:
- Ask ONLY about the student's project which he/she talks about
- DO NOT ask generic programming questions
- DO NOT repeat previous questions
- Keep question short and relevant
- If content is not technical, return "NO_QUESTION"

Ask ONE question.
Only return the question text.
"""
    )

    question = response.content.strip()

    if question == "NO_QUESTION":
        return state

    if question in previous_questions:
        return state  # prevent repetition

    state["questions"].append(question)
    return state


def follow_up(state: dict) -> dict:
    if not state["answers"]:
        return state

    last_answer = state["answers"][-1]
    last_question = state["questions"][-1]

    response = llm.invoke(
        f"""
You are an AI interviewer.

QUESTION:
{last_question}

STUDENT ANSWER:
{last_answer}

Rules:
- Ask a follow-up ONLY related to the same topic or project which is mentioned by him/her.
- Do NOT switch topic
- Do NOT ask generic questions
- Keep it short

Ask ONE follow-up question.
"""
    )

    follow = response.content.strip()

    if follow not in state["questions"]:
        state["questions"].append(follow)

    return state
