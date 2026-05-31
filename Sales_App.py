import streamlit as st
import pandas as pd
import sqlite3
import os
from groq import Groq
import matplotlib.pyplot as plt
import time
from datetime import datetime

# Groq Client
client = Groq(api_key=os.getenv("GROQ_API_KEY"))

# Database connection
def get_connection():
    return sqlite3.connect("sales.db")


# -------------------------
# Analytics Functions
# -------------------------

def get_total_sales():

    conn = get_connection()

    query = "SELECT SUM(sales_amount) as total_sales FROM sales_data"

    df = pd.read_sql(query, conn)

    conn.close()

    return df


def get_sales_by_product():

    conn = get_connection()

    query = """
    SELECT product_name, SUM(sales_amount) as total_sales
    FROM sales_data
    GROUP BY product_name
    ORDER BY total_sales DESC
    """

    df = pd.read_sql(query, conn)

    conn.close()

    return df


def get_sales_trend():

    conn = get_connection()

    query = """
    SELECT transaction_month, SUM(sales_amount) as total_sales
    FROM sales_data
    GROUP BY transaction_month
    ORDER BY transaction_month
    """

    df = pd.read_sql(query, conn)

    conn.close()

    return df


def promotion_impact():

    conn = get_connection()

    query = """
    SELECT promo_offer, SUM(sales_amount) as total_sales
    FROM sales_data
    GROUP BY promo_offer
    """

    df = pd.read_sql(query, conn)

    conn.close()

    return df

# -------------------------
# Analytics Functions
# -------------------------

def get_total_sales():
    conn = get_connection()
    query = "SELECT SUM(sales_amount) as total_sales FROM sales_data"
    df = pd.read_sql(query, conn)
    conn.close()
    return df


def get_sales_by_product():
    conn = get_connection()
    query = """
    SELECT product_name, SUM(sales_amount) as total_sales
    FROM sales_data
    GROUP BY product_name
    ORDER BY total_sales DESC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    return df


# ⭐ ADD THIS FUNCTION HERE
def get_kpis():

    conn = get_connection()

    query = """
    SELECT
        SUM(sales_amount) as total_sales,
        COUNT(DISTINCT product_name) as total_products,
        COUNT(DISTINCT customer_number) as total_customers
    FROM sales_data
    """

    df = pd.read_sql(query, conn)

    conn.close()

    return df


# -------------------------
# Intent Detection
# -------------------------

def detect_intent(question):

    prompt = f"""
    Classify this question into one of these categories:

    total_sales
    product_performance
    sales_trend
    promotion_impact

    Question: {question}

    Return only the category name.
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content.strip()


# -------------------------
# AI Insight
# -------------------------

def explain_results(question, data):

    prompt = f"""
    The user asked: {question}

    Here is the data:

    {data}

    Explain the key business insight clearly.
    """

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}]
    )

    return response.choices[0].message.content


# -------------------------
# Streamlit UI
# -------------------------

st.set_page_config(page_title="Retail AI Chatbot", layout="wide")

st.title("🛒 AI Retail Sales Chatbot")

st.write("Ask questions about retail sales data.")

# ⭐ KPI DASHBOARD
kpi = get_kpis()

col1, col2, col3 = st.columns(3)

col1.metric("💰 Total Sales", f"${kpi['total_sales'][0]:,.0f}")
col2.metric("📦 Products", kpi["total_products"][0])
col3.metric("👥 Customers", kpi["total_customers"][0])

# Chat history
if "history" not in st.session_state:
    st.session_state.history = []

# Sidebar
st.sidebar.header("💡 Suggested Questions")

suggestions = [
    "What are the total sales?",
    "Which products perform best?",
    "Show sales trend",
    "How do promotions impact sales?"
]

for q in suggestions:
    if st.sidebar.button(q):
        st.session_state.user_question = q

if st.sidebar.button("Clear Chat"):
    st.session_state.history = []


# User input
question = st.text_input("Ask your question:", key="user_question")

if question:

    start = time.time()

    intent = detect_intent(question)

    if intent == "total_sales":
        data = get_total_sales()

    elif intent == "product_performance":
        data = get_sales_by_product().head(10)

        fig, ax = plt.subplots()
        ax.barh(data["product_name"], data["total_sales"])
        st.pyplot(fig)

    elif intent == "sales_trend":
        data = get_sales_trend()

        fig, ax = plt.subplots()
        ax.plot(data["transaction_month"], data["total_sales"])
        plt.xticks(rotation=45)
        st.pyplot(fig)

    elif intent == "promotion_impact":
        data = promotion_impact()

        fig, ax = plt.subplots()
        ax.bar(data["promo_offer"], data["total_sales"])
        st.pyplot(fig)

    else:
        st.write("Sorry, I couldn't understand the request.")
        st.stop()

    st.subheader("📊 Data Result")
    st.write(data)

    insight = explain_results(question, data)

    st.subheader("🤖 AI Insight")
    st.write(insight)

    end = time.time()

    response_time = round(end - start, 2)

    st.caption(f"Response time: {response_time} seconds")

    # Save chat history
    st.session_state.history.append({
        "time": datetime.now(),
        "question": question,
        "insight": insight
    })


# -------------------------
# Download Report
# -------------------------

if st.session_state.history:

    report = pd.DataFrame(st.session_state.history)

    st.download_button(
        label="📥 Download Chat Report",
        data=report.to_csv(index=False),
        file_name="sales_chat_report.csv",
        mime="text/csv"
    )