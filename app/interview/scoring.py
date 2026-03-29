from app.llm.groq_llm import llm

def score_interview(state: dict) -> dict:
    prompt = f"""
You are an academic evaluator.

Evaluate the student based on the following:

PROJECT CONTENT:
{state["extracted_content"]}

STUDENT EXPLANATION:
{state["transcript"]}

INTERVIEW QUESTIONS:
{state["questions"]}

STUDENT ANSWERS:
{state["answers"]}

Score the student from 0 to 10 on:
1. Technical depth
2. Clarity of explanation
3. Originality
4. Understanding of implementation

Then provide:
- Strengths (bullet points)
- Weaknesses (bullet points)
- Actionable improvement suggestions
- A short overall summary

Return ONLY valid JSON in this format:

{{
  "scores": {{
    "technical_depth": number,
    "clarity": number,
    "originality": number,
    "implementation_understanding": number
  }},
  "strengths": [string],
  "weaknesses": [string],
  "suggestions": [string],
  "overall_feedback": string
}}
"""

    response = llm.invoke(prompt)

    return response.content
