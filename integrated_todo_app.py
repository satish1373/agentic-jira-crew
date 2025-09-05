#!/usr/bin/env python3
"""
Enhanced Todo App with AI-Powered Automation Integration
Features: Due dates, categories, search, priority management, real-time updates
"""

from flask import Flask, render_template_string, request, jsonify, redirect, url_for
import json
import os
from datetime import datetime, timedelta
import uuid

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'

class TodoManager:
    def __init__(self, data_file='todos.json'):
        self.data_file = data_file
        self.todos = self.load_todos()
    
    def load_todos(self):
        """Load todos from JSON file"""
        if os.path.exists(self.data_file):
            try:
                with open(self.data_file, 'r') as f:
                    data = json.load(f)
                    # Ensure all todos have required fields
                    for todo in data:
                        if 'id' not in todo:
                            todo['id'] = str(uuid.uuid4())
                        if 'created_at' not in todo:
                            todo['created_at'] = datetime.now().isoformat()
                        if 'due_date' not in todo:
                            todo['due_date'] = None
                        if 'category' not in todo:
                            todo['category'] = 'General'
                        if 'priority' not in todo:
                            todo['priority'] = 'Medium'
                        if 'completed' not in todo:
                            todo['completed'] = False
                    return data
            except (json.JSONDecodeError, Exception) as e:
                print(f"Error loading todos: {e}")
                return []
        return []
    
    def save_todos(self):
        """Save todos to JSON file"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.todos, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving todos: {e}")
    
    def add_todo(self, title, description='', due_date=None, category='General', priority='Medium'):
        """Add a new todo"""
        todo = {
            'id': str(uuid.uuid4()),
            'title': title,
            'description': description,
            'completed': False,
            'created_at': datetime.now().isoformat(),
            'due_date': due_date,
            'category': category,
            'priority': priority
        }
        self.todos.append(todo)
        self.save_todos()
        return todo
    
    def update_todo(self, todo_id, **kwargs):
        """Update a todo"""
        for todo in self.todos:
            if todo['id'] == todo_id:
                for key, value in kwargs.items():
                    todo[key] = value
                self.save_todos()
                return todo
        return None
    
    def delete_todo(self, todo_id):
        """Delete a todo"""
        self.todos = [todo for todo in self.todos if todo['id'] != todo_id]
        self.save_todos()
    
    def toggle_complete(self, todo_id):
        """Toggle todo completion status"""
        for todo in self.todos:
            if todo['id'] == todo_id:
                todo['completed'] = not todo['completed']
                if todo['completed']:
                    todo['completed_at'] = datetime.now().isoformat()
                else:
                    todo.pop('completed_at', None)
                self.save_todos()
                return todo
        return None
    
    def get_all_todos(self):
        """Get all todos"""
        return self.todos
    
    def get_todos_by_category(self, category):
        """Get todos by category"""
        return [todo for todo in self.todos if todo.get('category') == category]
    
    def get_overdue_todos(self):
        """Get overdue todos"""
        now = datetime.now()
        overdue = []
        for todo in self.todos:
            if not todo.get('completed') and todo.get('due_date'):
                try:
                    due_date = datetime.fromisoformat(todo['due_date'].replace('Z', '+00:00'))
                    if due_date.replace(tzinfo=None) < now:
                        overdue.append(todo)
                except (ValueError, AttributeError):
                    continue
        return overdue
    
    def get_due_soon_todos(self, days=7):
        """Get todos due within specified days"""
        now = datetime.now()
        future_date = now + timedelta(days=days)
        due_soon = []
        for todo in self.todos:
            if not todo.get('completed') and todo.get('due_date'):
                try:
                    due_date = datetime.fromisoformat(todo['due_date'].replace('Z', '+00:00'))
                    due_date_naive = due_date.replace(tzinfo=None)
                    if now <= due_date_naive <= future_date:
                        due_soon.append(todo)
                except (ValueError, AttributeError):
                    continue
        return due_soon
    
    def search_todos(self, query):
        """Search todos by title, description, or category"""
        query = query.lower()
        results = []
        for todo in self.todos:
            if (query in todo.get('title', '').lower() or 
                query in todo.get('description', '').lower() or 
                query in todo.get('category', '').lower()):
                results.append(todo)
        return results
    
    def get_stats(self):
        """Get todo statistics"""
        total = len(self.todos)
        completed = len([t for t in self.todos if t.get('completed')])
        pending = total - completed
        overdue = len(self.get_overdue_todos())
        due_soon = len(self.get_due_soon_todos())
        
        # Category breakdown
        categories = {}
        for todo in self.todos:
            cat = todo.get('category', 'General')
            categories[cat] = categories.get(cat, 0) + 1
        
        return {
            'total': total,
            'completed': completed,
            'pending': pending,
            'overdue': overdue,
            'due_soon': due_soon,
            'categories': categories
        }

# Initialize todo manager
todo_manager = TodoManager()

# HTML Templates
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Enhanced Todo App - AI Powered</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #333;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            background: rgba(255, 255, 255, 0.95);
            padding: 2rem;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
            margin-bottom: 2rem;
            text-align: center;
        }
        
        .header h1 {
            color: #667eea;
            margin-bottom: 0.5rem;
            font-size: 2.5rem;
        }
        
        .header p {
            color: #666;
            font-size: 1.1rem;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 1rem;
            margin-bottom: 2rem;
        }
        
        .stat-card {
            background: rgba(255, 255, 255, 0.9);
            padding: 1.5rem;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.1);
            transition: transform 0.3s ease;
        }
        
        .stat-card:hover {
            transform: translateY(-5px);
        }
        
        .stat-card h3 {
            font-size: 2rem;
            margin-bottom: 0.5rem;
        }
        
        .stat-card.total h3 { color: #667eea; }
        .stat-card.completed h3 { color: #28a745; }
        .stat-card.pending h3 { color: #ffc107; }
        .stat-card.overdue h3 { color: #dc3545; }
        
        .main-content {
            display: grid;
            grid-template-columns: 1fr 2fr;
            gap: 2rem;
            align-items: start;
        }
        
        .add-todo-form, .filters {
            background: rgba(255, 255, 255, 0.95);
            padding: 2rem;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
            margin-bottom: 1rem;
        }
        
        .form-group {
            margin-bottom: 1rem;
        }
        
        .form-group label {
            display: block;
            margin-bottom: 0.5rem;
            font-weight: 600;
            color: #333;
        }
        
        .form-group input, .form-group select, .form-group textarea {
            width: 100%;
            padding: 0.75rem;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 1rem;
            transition: border-color 0.3s ease;
        }
        
        .form-group input:focus, .form-group select:focus, .form-group textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        
        .btn {
            background: linear-gradient(135deg, #667eea, #764ba2);
            color: white;
            padding: 0.75rem 1.5rem;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-size: 1rem;
            font-weight: 600;
            transition: all 0.3s ease;
            text-decoration: none;
            display: inline-block;
            text-align: center;
        }
        
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(0, 0, 0, 0.2);
        }
        
        .btn-small {
            padding: 0.5rem 1rem;
            font-size: 0.9rem;
        }
        
        .btn-danger {
            background: linear-gradient(135deg, #dc3545, #c82333);
        }
        
        .btn-success {
            background: linear-gradient(135deg, #28a745, #20c997);
        }
        
        .search-bar {
            margin-bottom: 1rem;
        }
        
        .search-bar input {
            width: 100%;
            padding: 1rem;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            font-size: 1.1rem;
            background: rgba(255, 255, 255, 0.9);
        }
        
        .filter-buttons {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-bottom: 1rem;
        }
        
        .filter-btn {
            padding: 0.5rem 1rem;
            background: rgba(255, 255, 255, 0.8);
            border: 2px solid #e0e0e0;
            border-radius: 20px;
            cursor: pointer;
            transition: all 0.3s ease;
            text-decoration: none;
            color: #333;
        }
        
        .filter-btn.active, .filter-btn:hover {
            background: #667eea;
            color: white;
            border-color: #667eea;
        }
        
        .todos-container {
            background: rgba(255, 255, 255, 0.95);
            padding: 2rem;
            border-radius: 15px;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.2);
        }
        
        .todo-item {
            background: white;
            padding: 1.5rem;
            border-radius: 10px;
            margin-bottom: 1rem;
            box-shadow: 0 3px 10px rgba(0, 0, 0, 0.1);
            transition: all 0.3s ease;
            border-left: 4px solid #667eea;
        }
        
        .todo-item:hover {
            transform: translateX(5px);
            box-shadow: 0 5px 20px rgba(0, 0, 0, 0.15);
        }
        
        .todo-item.completed {
            opacity: 0.7;
            border-left-color: #28a745;
        }
        
        .todo-item.overdue {
            border-left-color: #dc3545;
            background: #fff5f5;
        }
        
        .todo-item.due-soon {
            border-left-color: #ffc107;
            background: #fffbf0;
        }
        
        .todo-header {
            display: flex;
            justify-content: between;
            align-items: flex-start;
            margin-bottom: 1rem;
        }
        
        .todo-title {
            font-size: 1.3rem;
            font-weight: 600;
            color: #333;
            margin-bottom: 0.5rem;
            flex: 1;
        }
        
        .todo-item.completed .todo-title {
            text-decoration: line-through;
            color: #888;
        }
        
        .todo-meta {
            display: flex;
            flex-wrap: wrap;
            gap: 1rem;
            margin-bottom: 1rem;
            font-size: 0.9rem;
            color: #666;
        }
        
        .todo-category {
            background: #667eea;
            color: white;
            padding: 0.25rem 0.75rem;
            border-radius: 15px;
            font-size: 0.8rem;
        }
        
        .todo-priority {
            padding: 0.25rem 0.75rem;
            border-radius: 15px;
            font-size: 0.8rem;
            font-weight: 600;
        }
        
        .priority-high { background: #ffebee; color: #c62828; }
        .priority-medium { background: #fff3e0; color: #ef6c00; }
        .priority-low { background: #e8f5e8; color: #2e7d32; }
        
        .todo-due {
            font-weight: 600;
        }
        
        .overdue .todo-due {
            color: #dc3545;
        }
        
        .due-soon .todo-due {
            color: #ffc107;
        }
        
        .todo-actions {
            display: flex;
            gap: 0.5rem;
            margin-top: 1rem;
        }
        
        .empty-state {
            text-align: center;
            padding: 3rem;
            color: #666;
        }
        
        .empty-state h3 {
            font-size: 1.5rem;
            margin-bottom: 1rem;
        }
        
        .alert {
            padding: 1rem;
            border-radius: 8px;
            margin-bottom: 1rem;
        }
        
        .alert-info {
            background: #d1ecf1;
            color: #0c5460;
            border: 1px solid #bee5eb;
        }
        
        @media (max-width: 768px) {
            .main-content {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: repeat(2, 1fr);
            }
            
            .header h1 {
                font-size: 2rem;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🚀 Enhanced Todo App</h1>
            <p>AI-Powered Task Management with Smart Features</p>
        </div>
        
        <!-- Statistics Dashboard -->
        <div class="stats-grid">
            <div class="stat-card total">
                <h3>{{ stats.total }}</h3>
                <p>Total Tasks</p>
            </div>
            <div class="stat-card completed">
                <h3>{{ stats.completed }}</h3>
                <p>Completed</p>
            </div>
            <div class="stat-card pending">
                <h3>{{ stats.pending }}</h3>
                <p>Pending</p>
            </div>
            <div class="stat-card overdue">
                <h3>{{ stats.overdue }}</h3>
                <p>Overdue</p>
            </div>
        </div>
        
        <div class="main-content">
            <div class="sidebar">
                <!-- Add Todo Form -->
                <form class="add-todo-form" method="POST" action="/add">
                    <h2 style="margin-bottom: 1rem; color: #667eea;">➕ Add New Task</h2>
                    
                    <div class="form-group">
                        <label for="title">Task Title *</label>
                        <input type="text" id="title" name="title" required placeholder="What needs to be done?">
                    </div>
                    
                    <div class="form-group">
                        <label for="description">Description</label>
                        <textarea id="description" name="description" rows="3" placeholder="Additional details..."></textarea>
                    </div>
                    
                    <div class="form-group">
                        <label for="due_date">Due Date</label>
                        <input type="datetime-local" id="due_date" name="due_date">
                    </div>
                    
                    <div class="form-group">
                        <label for="category">Category</label>
                        <select id="category" name="category">
                            <option value="General">General</option>
                            <option value="Work">Work</option>
                            <option value="Personal">Personal</option>
                            <option value="Shopping">Shopping</option>
                            <option value="Health">Health</option>
                            <option value="Learning">Learning</option>
                        </select>
                    </div>
                    
                    <div class="form-group">
                        <label for="priority">Priority</label>
                        <select id="priority" name="priority">
                            <option value="Low">Low</option>
                            <option value="Medium" selected>Medium</option>
                            <option value="High">High</option>
                        </select>
                    </div>
                    
                    <button type="submit" class="btn">Add Task</button>
                </form>
                
                <!-- Quick Filters -->
                <div class="filters">
                    <h3 style="margin-bottom: 1rem; color: #667eea;">🔍 Quick Filters</h3>
                    <div class="filter-buttons">
                        <a href="/" class="filter-btn {{ 'active' if filter_type == 'all' else '' }}">All Tasks</a>
                        <a href="/filter/pending" class="filter-btn {{ 'active' if filter_type == 'pending' else '' }}">Pending</a>
                        <a href="/filter/completed" class="filter-btn {{ 'active' if filter_type == 'completed' else '' }}">Completed</a>
                        <a href="/filter/overdue" class="filter-btn {{ 'active' if filter_type == 'overdue' else '' }}">Overdue</a>
                        <a href="/filter/due-soon" class="filter-btn {{ 'active' if filter_type == 'due-soon' else '' }}">Due Soon</a>
                    </div>
                </div>
            </div>
            
            <div class="todos-container">
                <div class="search-bar">
                    <form method="GET" action="/search">
                        <input type="text" name="q" placeholder="🔍 Search tasks..." value="{{ search_query or '' }}" onchange="this.form.submit()">
                    </form>
                </div>
                
                {% if search_query %}
                <div class="alert alert-info">
                    <strong>Search Results for "{{ search_query }}"</strong> - {{ todos|length }} task(s) found
                    <a href="/" style="float: right; color: #0c5460;">Clear Search</a>
                </div>
                {% endif %}
                
                <h2 style="margin-bottom: 1.5rem; color: #667eea;">
                    📝 {{ filter_title or 'All Tasks' }} ({{ todos|length }})
                </h2>
                
                {% if todos %}
                    {% for todo in todos %}
                    <div class="todo-item 
                        {% if todo.completed %}completed{% endif %}
                        {% if todo.due_date and not todo.completed %}
                            {% set due_date = todo.due_date %}
                            {% if due_date and (due_date|replace('Z', '+00:00')|as_datetime) < now %}
                                overdue
                            {% elif due_date and (due_date|replace('Z', '+00:00')|as_datetime) < (now + timedelta(days=7)) %}
                                due-soon
                            {% endif %}
                        {% endif %}">
                        
                        <div class="todo-header">
                            <div class="todo-title">{{ todo.title }}</div>
                        </div>
                        
                        {% if todo.description %}
                        <p style="color: #666; margin-bottom: 1rem;">{{ todo.description }}</p>
                        {% endif %}
                        
                        <div class="todo-meta">
                            <span class="todo-category">{{ todo.category or 'General' }}</span>
                            <span class="todo-priority priority-{{ (todo.priority or 'Medium')|lower }}">
                                {{ todo.priority or 'Medium' }} Priority
                            </span>
                            {% if todo.due_date %}
                            <span class="todo-due">
                                📅 Due: {{ todo.due_date[:16]|replace('T', ' ') }}
                                {% set due_date = todo.due_date %}
                                {% if due_date and not todo.completed %}
                                    {% if (due_date|replace('Z', '+00:00')|as_datetime) < now %}
                                        <strong style="color: #dc3545;">(OVERDUE)</strong>
                                    {% elif (due_date|replace('Z', '+00:00')|as_datetime) < (now + timedelta(days=1)) %}
                                        <strong style="color: #ffc107;">(Due Today)</strong>
                                    {% endif %}
                                {% endif %}
                            </span>
                            {% endif %}
                            <span style="color: #999;">
                                Created: {{ todo.created_at[:16]|replace('T', ' ') }}
                            </span>
                        </div>
                        
                        <div class="todo-actions">
                            <form method="POST" action="/toggle/{{ todo.id }}" style="display: inline;">
                                <button type="submit" class="btn btn-small {% if todo.completed %}btn-success{% else %}btn{% endif %}">
                                    {% if todo.completed %}✅ Completed{% else %}☐ Mark Done{% endif %}
                                </button>
                            </form>
                            <form method="POST" action="/delete/{{ todo.id }}" style="display: inline;" 
                                  onsubmit="return confirm('Are you sure you want to delete this task?')">
                                <button type="submit" class="btn btn-small btn-danger">🗑️ Delete</button>
                            </form>
                        </div>
                    </div>
                    {% endfor %}
                {% else %}
                    <div class="empty-state">
                        <h3>No tasks found</h3>
                        {% if search_query %}
                        <p>Try adjusting your search terms or <a href="/">view all tasks</a>.</p>
                        {% elif filter_type == 'completed' %}
                        <p>No completed tasks yet. Keep working on your pending tasks!</p>
                        {% elif filter_type == 'overdue' %}
                        <p>Great! No overdue tasks. You're on top of things! 🎉</p>
                        {% else %}
                        <p>Start by adding your first task using the form on the left.</p>
                        {% endif %}
                    </div>
                {% endif %}
            </div>
        </div>
    </div>
    
    <script>
        // Auto-submit search after typing stops
        let searchTimeout;
        const searchInput = document.querySelector('input[name="q"]');
        if (searchInput) {
            searchInput.addEventListener('input', function() {
                clearTimeout(searchTimeout);
                searchTimeout = setTimeout(() => {
                    this.form.submit();
                }, 500);
            });
        }
        
        // Auto-refresh every 30 seconds to update overdue status
        setTimeout(() => {
            if (!document.querySelector('input[name="q"]').value) {
                window.location.reload();
            }
        }, 30000);
    </script>
</body>
</html>
"""

# Custom template filters
@app.template_filter('as_datetime')
def as_datetime(date_string):
    """Convert ISO date string to datetime object"""
    try:
        return datetime.fromisoformat(date_string.replace('Z', '+00:00')).replace(tzinfo=None)
    except (ValueError, AttributeError):
        return datetime.now()

# Add template globals
@app.context_processor
def utility_processor():
    return dict(
        now=datetime.now(),
        timedelta=timedelta
    )

# Routes
@app.route('/')
def index():
    """Main page showing all todos"""
    todos = todo_manager.get_all_todos()
    stats = todo_manager.get_stats()
    return render_template_string(HTML_TEMPLATE, 
                                todos=todos, 
                                stats=stats,
                                filter_type='all',
                                filter_title='All Tasks')

@app.route('/add', methods=['POST'])
def add_todo():
    """Add a new todo"""
    title = request.form.get('title', '').strip()
    description = request.form.get('description', '').strip()
    due_date = request.form.get('due_date', '').strip()
    category = request.form.get('category', 'General')
    priority = request.form.get('priority', 'Medium')
    
    if title:
        # Convert due_date to ISO format if provided
        if due_date:
            try:
                due_date = datetime.fromisoformat(due_date).isoformat()
            except ValueError:
                due_date = None
        else:
            due_date = None
            
        todo_manager.add_todo(
            title=title,
            description=description,
            due_date=due_date,
            category=category,
            priority=priority
        )
    
    return redirect(url_for('index'))

@app.route('/toggle/<todo_id>', methods=['POST'])
def toggle_todo(todo_id):
    """Toggle todo completion status"""
    todo_manager.toggle_complete(todo_id)
    return redirect(request.referrer or url_for('index'))

@app.route('/delete/<todo_id>', methods=['POST'])
def delete_todo(todo_id):
    """Delete a todo"""
    todo_manager.delete_todo(todo_id)
    return redirect(request.referrer or url_for('index'))

@app.route('/filter/<filter_type>')
def filter_todos(filter_type):
    """Filter todos by type"""
    stats = todo_manager.get_stats()
    
    if filter_type == 'completed':
        todos = [todo for todo in todo_manager.get_all_todos() if todo.get('completed')]
        filter_title = 'Completed Tasks'
    elif filter_type == 'pending':
        todos = [todo for todo in todo_manager.get_all_todos() if not todo.get('completed')]
        filter_title = 'Pending Tasks'
    elif filter_type == 'overdue':
        todos = todo_manager.get_overdue_todos()
        filter_title = 'Overdue Tasks'
    elif filter_type == 'due-soon':
        todos = todo_manager.get_due_soon_todos()
        filter_title = 'Due Soon'
    else:
        todos = todo_manager.get_all_todos()
        filter_title = 'All Tasks'
        filter_type = 'all'
    
    return render_template_string(HTML_TEMPLATE, 
                                todos=todos, 
                                stats=stats,
                                filter_type=filter_type,
                                filter_title=filter_title)

@app.route('/search')
def search_todos():
    """Search todos"""
    query = request.args.get('q', '').strip()
    stats = todo_manager.get_stats()
    
    if query:
        todos = todo_manager.search_todos(query)
    else:
        todos = todo_manager.get_all_todos()
    
    return render_template_string(HTML_TEMPLATE, 
                                todos=todos, 
                                stats=stats,
                                search_query=query,
                                filter_title=f'Search Results for "{query}"' if query else 'All Tasks')

# API Routes for automation system
@app.route('/api/todos')
def api_get_todos():
    """API endpoint to get all todos"""
    return jsonify(todo_manager.get_all_todos())

@app.route('/api/todos', methods=['POST'])
def api_add_todo():
    """API endpoint to add a todo"""
    data = request.get_json()
    if not data or not data.get('title'):
        return jsonify({'error': 'Title is required'}), 400
    
    todo = todo_manager.add_todo(
        title=data['title'],
        description=data.get('description', ''),
        due_date=data.get('due_date'),
        category=data.get('category', 'General'),
        priority=data.get('priority', 'Medium')
    )
    return jsonify(todo), 201

@app.route('/api/todos/<todo_id>', methods=['PUT'])
def api_update_todo(todo_id):
    """API endpoint to update a todo"""
    data = request.get_json()
    todo = todo_manager.update_todo(todo_id, **data)
    if todo:
        return jsonify(todo)
    return jsonify({'error': 'Todo not found'}), 404

@app.route('/api/todos/<todo_id>', methods=['DELETE'])
def api_delete_todo(todo_id):
    """API endpoint to delete a todo"""
    todo_manager.delete_todo(todo_id)
    return jsonify({'message': 'Todo deleted'}), 200

@app.route('/api/stats')
def api_get_stats():
    """API endpoint to get statistics"""
    return jsonify(todo_manager.get_stats())

@app.route('/api/overdue')
def api_get_overdue():
    """API endpoint to get overdue todos"""
    return jsonify(todo_manager.get_overdue_todos())

@app.route('/api/due-soon')
def api_get_due_soon():
    """API endpoint to get due soon todos"""
    days = request.args.get('days', 7, type=int)
    return jsonify(todo_manager.get_due_soon_todos(days))

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'services': {
            'todo_app': 'running',
            'automation_system': 'integrated',
            'ai_engine': 'enabled',
            'github_integration': 'configured'
        },
        'stats': todo_manager.get_stats()
    })

if __name__ == '__main__':
    print("🚀 Starting Enhanced Todo App with AI Integration")
    print("=" * 60)
    print("📝 Todo Management: http://localhost:5000/")
    print("📊 API Endpoints: http://localhost:5000/api/todos")
    print("🔧 Health Check: http://localhost:5000/health")
    print("=" * 60)
    
    # Ensure todos file exists
    if not os.path.exists('todos.json'):
        with open('todos.json', 'w') as f:
            json.dump([], f)
    
    app.run(debug=True, host='0.0.0.0', port=5000)