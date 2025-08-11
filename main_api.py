import sqlite3
import os
import requests
from flask import Flask, render_template, request, jsonify
import google.generativeai as genai
from googletrans import Translator

# Configure API key
api_key = os.getenv("API_KEY")
if not api_key:
    print("API Key is not set.")
genai.configure(api_key=api_key)

# AI Model Configuration
generation_config = genai.types.GenerationConfig(
    temperature=0.7,
    top_p=0.9,
    max_output_tokens=500
)
model = genai.GenerativeModel(
    model_name="gemini-2.0-flash",
    generation_config=generation_config
)

translator = Translator()
app = Flask(__name__)

# Function to connect to the database
def connect_to_database():
    return sqlite3.connect("college.db")

# Function to get answers from the database
def get_answer_from_db(user_input):
    conn = connect_to_database()
    cursor = conn.cursor()
    lower_input = user_input.lower()

    cursor.execute("SELECT answer FROM college_queries WHERE LOWER(question) = ?", (lower_input,))
    result = cursor.fetchone()
    if result:
        conn.close()
        return result[0]

    cursor.execute("SELECT id, name FROM courses")
    courses = cursor.fetchall()
    matched_course_id = None
    for course_id, course_name in courses:
        if course_name.lower() in lower_input:
            matched_course_id = course_id
            break

    keywords = ["fee", "fees", "structure", "cost", "charge", "tuition", "semester", "hostel"]
    
    if matched_course_id:
        for keyword in keywords:
            if keyword in lower_input:
                cursor.execute(
                    "SELECT answer FROM college_queries WHERE course_id = ? AND question LIKE ?",
                    (matched_course_id, f"%{keyword}%")
                )
                result = cursor.fetchone()
                if result:
                    conn.close()
                    return result[0]

    conn.close()
    return None

# Function to preprocess user input
def preprocess_input(user_input):
    return user_input.strip()

# Function to search the web if AI fails
def search_online(query):
    search_url = f"https://api.searchengine.com/search?q={query}"  # Replace with a valid search API
    response = requests.get(search_url)
    if response.status_code == 200:
        return response.json().get("results")[0]["snippet"]
    return None

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/chat", methods=["POST"])
def chat():
    user_input = request.json.get("query")
    language = request.json.get("language", "en")

    if user_input.lower() in ["exit", "quit"]:
        return jsonify({"response": "Thank You For Chatting With Me. Goodbye!"})

    user_input = preprocess_input(user_input)
    translated_input = translator.translate(user_input, src=language, dest="en").text

    db_response = get_answer_from_db(translated_input)

    if db_response:
        translated_response = translator.translate(db_response, src="en", dest=language).text
        return jsonify({"response": translated_response})

    # Call AI model when no response is found in the DB
    try:
        print("Calling AI model...")
        ai_response = model.generate_content(translated_input)
        translated_response = translator.translate(ai_response.text, src="en", dest=language).text
        return jsonify({"response": translated_response})
    except Exception as e:
        print(f"AI Model Error: {e}")

    # If AI fails, fetch from web search
    web_response = search_online(translated_input)
    if web_response:
        translated_response = translator.translate(web_response, src="en", dest=language).text
        return jsonify({"response": translated_response})

    return jsonify({"response": "Couldn't find an answer. Try rewording your question!"})

@app.route("/ui")
def ui():
    return render_template("ui.html")

@app.route("/future_enhancements")
def future_enhancements():
    return render_template("future_enhancements.html")

@app.route("/Support")
def support_capital():
    return render_template("Support.html")

@app.route("/support")
def support_lower():
    return render_template("Support.html")

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/services")
def services():
    return render_template("services.html")

if __name__ == "__main__":
    app.run(debug=True)