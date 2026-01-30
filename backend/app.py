from flask import Flask, jsonify, request
from flask_cors import CORS
import json
import os
from datetime import datetime
import random
import requests

app = Flask(__name__)
CORS(app)

# Configuration
HF_API_URL = "https://router.huggingface.co/v1/chat/completions"
HF_MODEL = "meta-llama/Meta-Llama-3-8B-Instruct"
HF_TOKEN = os.getenv('HF_TOKEN', '')  # Set your Hugging Face token in environment variable
HF_HEADERS = {
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json"
}

def call_llama(prompt: str) -> str:
    """Call Hugging Face LLaMA API for analysis"""
    body = {
        "model": HF_MODEL,
        "temperature": 0.3,
        "max_tokens": 800,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a senior CRM and sales intelligence analyst. "
                    "You assess business opportunities, explain lead scores clearly, "
                    "and write like an experienced sales manager. "
                    "Always return valid JSON when requested."
                )
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    try:
        response = requests.post(
            HF_API_URL,
            headers=HF_HEADERS,
            json=body,
            timeout=60
        )
        
        if not response.ok:
            return None
        
        return response.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        print(f"LLaMA API error: {e}")
        return None

# Load/Save JSON data
def load_json(filename):
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_json(filename, data):
    with open(filename, 'w') as f:
        json.dump(data, f, indent=2)

# ========== LOGIN ==========
@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    user_type = data.get('type', 'employee')
    
    valid_users = {
        'employee': {
            'admin@crm.com': {'password': 'admin123', 'name': 'Admin User', 'role': 'Administrator'},
            'john@crm.com': {'password': 'john123', 'name': 'John Doe', 'role': 'Sales Representative'},
            'jane@crm.com': {'password': 'jane123', 'name': 'Jane Smith', 'role': 'Account Manager'}
        },
        'client': {
            'client@company.com': {'password': 'client123', 'name': 'ABC Corporation', 'role': 'Client'}
        }
    }
    
    if user_type in valid_users and username in valid_users[user_type]:
        user_data = valid_users[user_type][username]
        if password == user_data['password']:
            return jsonify({
                'success': True,
                'user': {
                    'username': username,
                    'name': user_data['name'],
                    'role': user_data['role']
                },
                'token': 'demo-token-123'
            })
    
    return jsonify({'success': False, 'message': 'Invalid credentials'}), 401

# ========== DASHBOARD ==========
@app.route('/api/dashboard', methods=['GET'])
def get_dashboard():
    employees = load_json('employees.json')
    tasks = load_json('tasks.json')
    mails = load_json('mails.json')
    
    return jsonify({
        'totalEmployees': len(employees),
        'totalTasks': len(tasks),
        'totalEmails': len(mails),
        'activeTasks': len([t for t in tasks if t.get('status') != 'completed']),
        'completedTasks': len([t for t in tasks if t.get('status') == 'completed']),
        'pendingLeads': random.randint(5, 15),
        'qualifiedLeads': random.randint(10, 25)
    })

# ========== DATA SOURCE ==========
@app.route('/api/data-source', methods=['GET'])
def get_data_source():
    return jsonify({
        'source': 'gmail',
        'connected': True,
        'lastSync': datetime.now().isoformat(),
        'emailCount': len(load_json('mails.json'))
    })

# ========== EMPLOYEES ==========
@app.route('/api/employees', methods=['GET'])
def get_employees():
    employees = load_json('employees.json')
    return jsonify(employees)

@app.route('/api/department-distribution', methods=['GET'])
def get_department_distribution():
    employees = load_json('employees.json')
    dist = {}
    for emp in employees:
        dept = emp.get('allocated_department', 'Unassigned')
        dist[dept] = dist.get(dept, 0) + 1
    return jsonify(dist)

# ========== EMAILS & TIMELINE ==========
@app.route('/api/email-timeline', methods=['GET'])
def get_email_timeline():
    # Load from hi.json with customer and collaborator messages
    data = load_json('hi.json')
    
    if not data:
        return jsonify([])
    
    enhanced = []
    
    # Add customer messages
    customer_email = data.get('customer', {}).get('email', 'unknown@email.com')
    for msg in data.get('customer', {}).get('messages', []):
        enhanced.append({
            'role': 'customer',
            'email': customer_email,
            'body': msg.get('body', ''),
            'timestamp': msg.get('timestamp', ''),
            'sentiment': 'Positive',
            'action': 'Customer inquiry'
        })
    
    # Add collaborator messages
    for collab in data.get('collaborators', []):
        collab_email = collab.get('email', 'unknown@email.com')
        for msg in collab.get('messages', []):
            enhanced.append({
                'role': 'collaborator',
                'email': collab_email,
                'body': msg.get('body', ''),
                'timestamp': msg.get('timestamp', ''),
                'sentiment': 'Positive',
                'outcome': 'Team response'
            })
    
    # Sort by timestamp
    enhanced.sort(key=lambda x: x.get('timestamp', ''))
    
    return jsonify(enhanced)

@app.route('/api/mails', methods=['GET'])
def get_mails():
    mails = load_json('mails.json')
    return jsonify(mails)

@app.route('/api/fetch-gmail', methods=['POST'])
def fetch_gmail():
    try:
        from fetch import fetch_gmail_messages
        messages = fetch_gmail_messages(max_results=50)
        save_json('mails.json', messages)
        return jsonify({
            'success': True,
            'count': len(messages),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ========== LEADS ==========
@app.route('/api/lead-report', methods=['GET'])
def get_lead_report():
    data = load_json('hi.json')
    
    if not data:
        return jsonify({
            'timestamp': datetime.now().isoformat(),
            'totalLeads': 0,
            'qualified': 0,
            'contacted': 0,
            'converted': 0,
            'leadSources': {},
            'report': 'No data available'
        })
    
    lead_context = data.get('lead_context', {})
    customer = data.get('customer', {})
    customer_msgs = [m['body'] for m in customer.get('messages', [])]
    
    collab_msgs = []
    for c in data.get('collaborators', []):
        collab_msgs.extend([m['body'] for m in c.get('messages', [])])
    
    # Build prompt for LLaMA
    prompt = f"""
Analyze this business opportunity and generate a comprehensive lead report in JSON format.

Lead Context:
- Project Name: {lead_context.get('project_name')}
- Industry: {lead_context.get('industry')}
- Initial Interest: {lead_context.get('initial_interest')}
- Estimated Deal Value: ${lead_context.get('estimated_value_usd')}

Customer Email: {customer.get('email')}
Customer Messages: {len(customer_msgs)}
Team Messages: {len(collab_msgs)}

Latest Customer Message:
{customer_msgs[-1] if customer_msgs else 'No messages'}

Latest Team Response:
{collab_msgs[-1] if collab_msgs else 'No responses'}

Return ONLY a JSON object with this structure:
{{
  "leadScore": <number 0-100>,
  "stage": "<Inquiry|Evaluation|Negotiation|Closing>",
  "urgency": "<Low|Medium|High>",
  "scoreExplanation": "<2-3 sentence explanation of the score>",
  "nextAction": "<recommended next step>",
  "riskFactors": ["<risk1>", "<risk2>"],
  "summary": "<brief 2-3 sentence summary of the opportunity>"
}}
"""
    
    # Call LLaMA API
    llm_response = call_llama(prompt)
    
    # Parse LLaMA response
    analysis = {
        'leadScore': 70,
        'stage': 'Evaluation',
        'urgency': 'High',
        'scoreExplanation': 'Strong engagement with multiple touchpoints and clear project scope.',
        'nextAction': 'Schedule technical demo and prepare proposal',
        'riskFactors': ['Budget approval pending', 'Timeline constraints'],
        'summary': 'Promising enterprise CRM migration opportunity with engaged stakeholder.'
    }
    
    if llm_response:
        try:
            # Extract JSON from response
            start = llm_response.find('{')
            end = llm_response.rfind('}') + 1
            if start != -1 and end > start:
                json_str = llm_response[start:end]
                llm_analysis = json.loads(json_str)
                analysis.update(llm_analysis)
        except Exception as e:
            print(f"Error parsing LLM response: {e}")
    
    customer_msg_count = len(customer_msgs)
    team_msg_count = len(collab_msgs)
    
    return jsonify({
        'timestamp': datetime.now().isoformat(),
        'projectName': lead_context.get('project_name', 'Unknown Project'),
        'industry': lead_context.get('industry', 'Unknown'),
        'estimatedValue': lead_context.get('estimated_value_usd', 0),
        'totalLeads': 1,
        'qualified': 1,
        'contacted': 1,
        'converted': 0,
        'customerMessages': customer_msg_count,
        'teamMessages': team_msg_count,
        'leadScore': analysis.get('leadScore', 70),
        'urgency': analysis.get('urgency', 'High'),
        'stage': analysis.get('stage', 'Evaluation'),
        'scoreExplanation': analysis.get('scoreExplanation', ''),
        'nextAction': analysis.get('nextAction', ''),
        'riskFactors': analysis.get('riskFactors', []),
        'summary': analysis.get('summary', ''),
        'leadSources': {
            'Email': 1,
            'Direct': 0
        }
    })

@app.route('/api/lead-info', methods=['GET'])
def get_lead_info():
    data = load_json('hi.json')
    
    if not data:
        return jsonify({
            'leads': [],
            'leadContext': {},
            'messageCount': {'customer': 0, 'team': 0}
        })
    
    lead_context = data.get('lead_context', {})
    customer = data.get('customer', {})
    customer_msgs = len(customer.get('messages', []))
    team_msgs = sum(len(c.get('messages', [])) for c in data.get('collaborators', []))
    
    leads = [{
        'id': 1,
        'name': customer.get('email', '').split('@')[0].title(),
        'email': customer.get('email', ''),
        'subject': lead_context.get('project_name', 'CRM Project'),
        'status': 'qualified',
        'value': lead_context.get('estimated_value_usd', 0),
        'date': customer.get('messages', [{}])[0].get('timestamp', '') if customer.get('messages') else '',
        'industry': lead_context.get('industry', 'Unknown'),
        'description': lead_context.get('initial_interest', '')
    }]
    
    return jsonify({
        'leads': leads,
        'leadContext': lead_context,
        'messageCount': {
            'customer': customer_msgs,
            'team': team_msgs
        }
    })

# ========== TASKS ==========
@app.route('/api/tasks', methods=['GET'])
def get_tasks():
    tasks = load_json('tasks.json')
    return jsonify(tasks)

@app.route('/api/allocate-tasks', methods=['POST'])
def allocate_tasks():
    try:
        from api import allocate_tasks_to_employees
        result = allocate_tasks_to_employees()
        return jsonify({
            'success': True,
            'allocated': len(result)
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

# ========== HEALTH CHECK ==========
@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

if __name__ == '__main__':
    app.run(debug=True, port=5000, host='0.0.0.0')
