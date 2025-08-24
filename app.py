import os
import re
import sqlite3
from dotenv import load_dotenv
from flask import Flask, render_template, request
from langchain.prompts import PromptTemplate
from langchain.chat_models import ChatOpenAI
from openai import RateLimitError

# Load .env
load_dotenv()

# Flask app
app = Flask(__name__)

# ---- LLM setup ----
llm = ChatOpenAI(temperature=0.2, model="gpt-3.5-turbo")

# ---- Agents (Prompts) ----
# Agent 1: Intent Classifier
intent_prompt = PromptTemplate(
    input_variables=["query"],
    template=(
        "Classify the user's query into EXACTLY one of these categories:\n"
        "- Return Policy\n- Order Tracking\n- FAQ\n\n"
        "Query: {query}\nCategory:"
    )
)
intent_chain = intent_prompt | llm

# Agent 2: Retrieval (will call DB helpers below)
retriever_prompt = PromptTemplate(
    input_variables=["category", "query", "context"],
    template=(
        "You are a helpful support assistant.\n"
        "Category: {category}\n"
        "User Query: {query}\n\n"
        "Relevant information from the database:\n{context}\n\n"
        "Draft the best possible answer based only on the information above.\n"
        "Answer:"
    )
)
retriever_chain = retriever_prompt | llm

# Agent 3: Response Polisher
response_prompt = PromptTemplate(
    input_variables=["raw_answer"],
    template=(
        "Rewrite the following answer in a friendly, concise customer support tone:\n\n"
        "{raw_answer}\n\nFinal response:"
    )
)
response_chain = response_prompt | llm

# ---- DB helpers ----
DB_PATH = "support.db"

def db_query(sql, params=()):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return rows

def lookup_policy_or_faq(category: str, user_query: str) -> str:
    """
    For 'Return Policy' or 'FAQ' categories, fetch relevant rows using LIKE matching.
    """
    like = f"%{user_query}%"
    context_parts = []

    if category == "Return Policy":
        # Search policies by title/content
        rows = db_query(
            "SELECT title, content FROM policies "
            "WHERE category = ? AND (title LIKE ? OR content LIKE ?)",
            (category, like, like)
        )
        if not rows:
            # Fallback: return all policy snippets for that category
            rows = db_query(
                "SELECT title, content FROM policies WHERE category = ?",
                (category,)
            )
        for title, content in rows:
            context_parts.append(f"[Policy] {title}: {content}")

    elif category == "FAQ":
        rows = db_query(
            "SELECT question, answer FROM faq WHERE category = ? AND (question LIKE ? OR answer LIKE ?)",
            (category, like, like)
        )
        if not rows:
            rows = db_query("SELECT question, answer FROM faq WHERE category = ?", (category,))
        for q, a in rows:
            context_parts.append(f"[FAQ] {q} → {a}")

    else:
        # Not meant for this function
        pass

    return "\n".join(context_parts) if context_parts else "No matching entries found."

def extract_order_id(text: str) -> str | None:
    """
    Try common patterns like 5+ digits or codes like ORD-12345.
    """
    m = re.search(r"\b(ORD-\d{3,}|[A-Z]{2,}-\d{3,}|\d{5,})\b", text, flags=re.IGNORECASE)
    return m.group(1) if m else None

def lookup_order_status(order_id: str) -> str:
    rows = db_query(
        "SELECT order_id, status, expected_delivery, last_update FROM orders WHERE order_id = ?",
        (order_id,)
    )
    if not rows:
        return "No order found with that ID."
    oid, status, expected_delivery, last_update = rows[0]
    return (
        f"Order {oid}: {status}. Expected delivery: {expected_delivery}. "
        f"Last update: {last_update}."
    )

# ---- Orchestration ----
def run_assistant(user_query: str):
    try:
        # Agent 1: Intent
        category = intent_chain.invoke({"query": user_query}).content.strip()

        # Agent 2: Retrieval (DB-backed)
        if category == "Order Tracking":
            order_id = extract_order_id(user_query)
            if not order_id:
                context = (
                    "To track an order, provide an order ID like '12345' or 'ORD-98765'.\n"
                    "If you already have it, please include it in your message."
                )
            else:
                context = lookup_order_status(order_id)
        else:
            context = lookup_policy_or_faq(category, user_query)

        raw_answer = retriever_chain.invoke({
            "category": category,
            "query": user_query,
            "context": context
        }).content.strip()

        # Agent 3: Polish
        final_response = response_chain.invoke({"raw_answer": raw_answer}).content.strip()

        return category, final_response

    except RateLimitError:
        return None, "API error: Please try again later."

# ---- Flask routes ----
@app.route("/", methods=["GET", "POST"])
def index():
    answer = ""
    category = ""
    user_query = ""
    if request.method == "POST":
        user_query = request.form.get("query", "")
        category, answer = run_assistant(user_query)
    return render_template("index.html", query=user_query, category=category, answer=answer)

if __name__ == '__main__':
    app.run(debug=True)
