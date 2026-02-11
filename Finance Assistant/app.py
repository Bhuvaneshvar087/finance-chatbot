# MODIFIED LINE: Add render_template
from flask import Flask, request, jsonify, render_template
import pandas as pd
import io
from flask_cors import CORS
import google.generativeai as genai

# --- CONFIGURATION ---
GOOGLE_API_KEY = "AIzaSyB2v6l3xEPTYWpGKk5MSJrDp4z5FsMXBKQ"
genai.configure(api_key=GOOGLE_API_KEY)

# MODIFIED LINE: This tells Flask to serve index.html from the templates folder
# Flask automatically handles the 'static' folder by default
app = Flask(__name__)
CORS(app)

# NEW ROUTE: This serves your main HTML page
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def handle_analysis():
    if 'expense_file' not in request.files:
        return jsonify({'status': 'error', 'message': 'No file part'}), 400
    file = request.files['expense_file']
    if file.filename == '':
        return jsonify({'status': 'error', 'message': 'No selected file'}), 400
    if file:
        analysis_results = analyze_expenses(file)
        if analysis_results['status'] == 'success':
            gemini_response = get_gemini_response(analysis_results)
            analysis_results['llm_response'] = gemini_response
            return jsonify(analysis_results)
        else:
            return jsonify(analysis_results)

# --- HELPER FUNCTIONS ---
def get_gemini_response(data):
    total = data['total_expenses']
    summary_items = [f"- {category}: ₹{amount}" for category, amount in data['summary'].items()]
    summary_str = "\n".join(summary_items)
    prompt = f"""
    You are a friendly and helpful personal finance assistant. A user has uploaded their monthly expense report. Here is the data:
    Total Monthly Expenses: ₹{total}
    Spending Breakdown by Category:
    {summary_str}
    Based on this data, please provide a short, encouraging summary of their spending (2-3 sentences), highlight their top 2-3 spending categories, and offer one clear, actionable saving tip based on their highest controllable spending category.
    """
    try:
        model = genai.GenerativeModel('gemini-1.5-flash')
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"An error occurred with the AI model: {str(e)}"

def categorize_expense(description):
    description = description.lower()
    if 'zomato' in description or 'swiggy' in description or 'dinner' in description: return 'Food & Dining'
    elif 'rent' in description: return 'Rent'
    elif 'groceries' in description or 'dmart' in description: return 'Groceries'
    elif 'bill' in description or 'recharge' in description: return 'Bills & Utilities'
    elif 'uber' in description: return 'Transport'
    elif 'netflix' in description or 'movie' in description: return 'Entertainment'
    elif 'myntra' in description or 'shopping' in description: return 'Shopping'
    else: return 'Other'

def analyze_expenses(file):
    try:
        df = pd.read_csv(file)
        df['Category'] = df['Description'].apply(categorize_expense)
        total_expenses = int(df['Amount'].sum())
        summary_raw = df.groupby('Category')['Amount'].sum().sort_values(ascending=False)
        summary_dict = {key: int(value) for key, value in summary_raw.to_dict().items()}
        # UNCOMMENTED: These lines are needed for the chart to work
        chart_labels = list(summary_raw.index)
        chart_data = [int(value) for value in summary_raw.values]
        return {
            'total_expenses': total_expenses,
            'summary': summary_dict,
            'chart_labels': chart_labels,
            'chart_data': chart_data,
            'status': 'success'
        }
    except Exception as e:
        return {'status': 'error', 'message': str(e)}

if __name__ == '__main__':
    app.run(debug=True)